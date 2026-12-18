"""Quality Gate (extended C-5). Deterministic, no model. Verdict: PASS, REVIEW or BLOCK.

Run directory layout:  plan.json  and  updates/<update_id>.json  (adp-update-record/v2 or v1).
Severity per check comes from config (`quality.json` of the package) within the limits of LOCKED_BLOCK.
The Gate never says an update is true. It says the mechanical conditions for opening a PR hold.
"""
import json
import os
import re
import tempfile

from . import analysis as AN
from . import plan as P
from . import quality as Q
from . import record as Rec
from . import registry as R
from . import urlcheck as U
from .util import branch_name, read_json

GATE_VERSION = "adp-gate/2"
BLOCK, REVIEW = "BLOCK", "REVIEW"

DEFAULT_SEVERITY = {
    "schema.plan": BLOCK, "schema.record": BLOCK, "path.symlink": BLOCK, "path.layout": BLOCK,
    "completeness.failed": BLOCK, "completeness.partial": REVIEW, "completeness.claimed": BLOCK,
    "coverage.plan": BLOCK, "coverage.hash": BLOCK, "content_update.supersedes": BLOCK,
    "evidence.fact": BLOCK, "evidence.usage_guidance": BLOCK, "evidence.inference_basis": REVIEW,
    "permission.source": BLOCK, "permission.collect": BLOCK, "permission.process": BLOCK, "permission.publish": BLOCK,
    "raw_text.html": BLOCK, "raw_text.path": BLOCK, "raw_text.secret": BLOCK, "raw_text.long_string": BLOCK,
    "quote.limit": BLOCK, "parity.missing": BLOCK, "parity.untranslated": REVIEW, "parity.ja_script": REVIEW,
    "dedupe.published": BLOCK, "dedupe.in_run": BLOCK, "dedupe.open_pr": BLOCK, "dedupe.claim_id": BLOCK,
    "dedupe.claim_key": REVIEW, "stability.hash": BLOCK, "review.flagged_claims": REVIEW,
    "review.unknown_status": REVIEW, "review.unknowns": REVIEW,
    "policy.release_status": BLOCK, "analysis.agentic": BLOCK,
    # Prompt v3 records (mechanical checks only; they do not show that an analysis is right, see quality.py)
    "evidence.pinning": BLOCK, "evidence.https_url": BLOCK, "analysis.unknown_reason": BLOCK, "analysis.aws_impact": BLOCK,
    "quality.change_coverage": REVIEW, "quality.conditions": REVIEW, "quality.certainty_parity": REVIEW,
}
# Content review rules (adp.quality.CONTENT_RULES). BLOCK only for mechanically certain items; semantic candidates are REVIEW;
# style items are WARNING and never change the verdict. CONDITION_MISSING_CANDIDATE is reported as quality.conditions above.
WARNING = "WARNING"
DEFAULT_SEVERITY.update({Q.gate_check_id(code): sev for code, (sev, _cat) in Q.CONTENT_RULES.items() if code != "CONDITION_MISSING_CANDIDATE"})
# Safety checks that configuration may not weaken.
LOCKED_BLOCK = {k for k in DEFAULT_SEVERITY if k.split(".")[0] in ("schema", "raw_text", "permission", "path", "quote")} | {
    "completeness.failed", "completeness.claimed", "coverage.plan", "coverage.hash", "evidence.fact",
    "evidence.usage_guidance", "dedupe.published", "dedupe.in_run", "content_update.supersedes", "stability.hash",
    "policy.release_status", "analysis.agentic", "evidence.https_url", "evidence.pinning", "analysis.unknown_reason", "analysis.aws_impact"} | {
    Q.gate_check_id(code) for code, (sev, _cat) in Q.CONTENT_RULES.items() if sev == BLOCK}
# content_review: run the content rules of adp.quality.content_findings (default on). Only a reproduction of a gate run made before
# these rules existed (scripts/backfill_gate_rerun.py) turns it off; it does not touch any other check.
DEFAULT_CONFIG = {"severity": {}, "quote_limit_chars": 200, "max_string_chars": 1500, "prerelease_policy": "UNDECIDED", "content_review": True}

HTML_RE = re.compile(r"<!doctype\s+html|<\s*(html|head|body|script|style|div|iframe|table)\b", re.I)
PATH_RES = [re.compile(p) for p in (r"/tmp/", r"/var/folders/", r"/home/[A-Za-z0-9_.-]+", r"/Users/[A-Za-z0-9_.-]+",
                                      r"[A-Za-z]:\\Users\\", r"adp-private-", r"/root/")]
SECRET_RES = [re.compile(p, re.I) for p in (r"authorization\s*[:=]", r"bearer\s+[A-Za-z0-9._~+/-]{8,}",
                                              r"\bgh[pousr]_[A-Za-z0-9]{20,}", r"github_pat_[A-Za-z0-9_]{20,}",
                                              r"\bAKIA[0-9A-Z]{16}\b", r"-----BEGIN [A-Z ]*PRIVATE KEY")]
CJK_RE = re.compile(r"[\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff]")


class ConfigError(ValueError):
    pass


def resolve_severity(config):
    sev = dict(DEFAULT_SEVERITY)
    for k, v in (config.get("severity") or {}).items():
        if k not in DEFAULT_SEVERITY:
            raise ConfigError("unknown check id: %s" % k)
        if v not in (BLOCK, REVIEW):
            raise ConfigError("severity must be BLOCK or REVIEW: %s" % k)
        if k in LOCKED_BLOCK and v != BLOCK:
            raise ConfigError("check %s cannot be downgraded" % k)
        sev[k] = v
    return sev


class _Result:
    def __init__(self, sev):
        self.sev, self.checks = sev, []

    def fail(self, cid, detail, uid=None):
        self.checks.append({"id": cid, "severity": self.sev[cid], "result": "FAILED", "update_id": uid,
                            "detail": str(detail)[:200]})

    def ok(self, cid, uid=None):
        self.checks.append({"id": cid, "severity": self.sev[cid], "result": "PASSED", "update_id": uid, "detail": ""})

    def verdict(self):
        failed = [c for c in self.checks if c["result"] == "FAILED" and c["severity"] != WARNING]  # WARNING never changes the verdict
        if any(c["severity"] == BLOCK for c in failed):
            return "BLOCK"
        return "REVIEW" if failed else "PASS"

    def as_dict(self):
        failed = [c for c in self.checks if c["result"] == "FAILED"]
        return {"schema": "adp-gate-result/v2", "gate_version": GATE_VERSION, "verdict": self.verdict(),
                "checks": self.checks, "reason_codes": sorted({c["id"] for c in failed if c["severity"] != WARNING})}


def _strings(obj, path="$"):
    if isinstance(obj, str):
        yield path, obj
    elif isinstance(obj, dict):
        for k, v in obj.items():
            yield from _strings(v, "%s.%s" % (path, k))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from _strings(v, "%s[%d]" % (path, i))


def _load(path):
    try:
        return read_json(path), None
    except (OSError, ValueError) as e:
        return None, type(e).__name__


def _evidence_publishable(run_dir, plan, config):
    """Update ids whose update_review is publishable under EVIDENCE_BASED, from the division report the run wrote next to its gate directory
    (bound to the plan like the scoped gate does). Empty set (every record blocks) when the report is absent, malformed or not for this run."""
    from . import division as DV
    try:
        report = DV.bound_run_report(run_dir, plan)
        if report is None:
            return set()
        return {u for u, v in DV.update_review(report, plan, config).items() if v["publishable"]}
    except (KeyError, TypeError, AttributeError, ValueError):
        return set()


def run_gate(run_dir, reg, config=None, published=None, open_prs=None, now=None):
    """published: {update_id: {content_sha256, canonical_key}}; open_prs: set of branch names."""
    config = {**DEFAULT_CONFIG, **(config or {})}
    res = _Result(resolve_severity(config))
    published, open_prs = published or {}, set(open_prs or ())
    run_dir = os.path.abspath(run_dir)

    # layout and symlinks
    for root, dirs, files in os.walk(run_dir):
        for n in dirs + files:
            full = os.path.join(root, n)
            if os.path.islink(full):
                res.fail("path.symlink", "symlink: %s" % os.path.relpath(full, run_dir))
            if n.lower().endswith((".html", ".htm")) or (n == "raw" and os.path.isdir(full)):
                res.fail("raw_text.html", "raw-text style file or directory: %s" % os.path.relpath(full, run_dir))
    plan, err = _load(os.path.join(run_dir, "plan.json"))
    if plan is None:
        res.fail("schema.plan", "plan.json unreadable (%s)" % err)
        return res.as_dict()
    perrs = P.verify_plan(plan)
    if perrs:
        for code, d in perrs:
            res.fail("schema.plan", "%s: %s" % (code, d))
        return res.as_dict()
    res.ok("schema.plan")

    # completeness (recomputed from the plan, never from a self-reported flag)
    state = plan["package_state"]
    # EVIDENCE_BASED packages (per_update_publishability, Kiro only): COLLECTION_PARTIAL stays reported (completeness.partial, REVIEW) but does
    # not by itself block a record; each record must belong to an update that division.update_review calls publishable. Default: no change.
    ev_ok = _evidence_publishable(run_dir, plan, config) if state == "COLLECTION_PARTIAL" and config.get("per_update_publishability") == "EVIDENCE_BASED" else None
    if state == "COLLECTION_FAILED":
        res.fail("completeness.failed", "required sources failed")
    elif state != "COMPLETE":
        res.fail("completeness.partial", "package_state=%s" % state)
    else:
        res.ok("completeness.partial")

    upd_dir = os.path.join(run_dir, "updates")
    files = sorted(os.listdir(upd_dir)) if os.path.isdir(upd_dir) else []
    records = {}
    for fn in files:
        if not fn.endswith(".json") or os.path.islink(os.path.join(upd_dir, fn)):
            res.fail("path.layout", "unexpected entry in updates/: %s" % fn[:60])
            continue
        rec, err = _load(os.path.join(upd_dir, fn))
        uid = fn[:-5]
        if rec is None:
            res.fail("schema.record", "unreadable JSON (%s)" % err, uid)
            continue
        errs = Rec.validate_record(rec)
        if errs:
            res.fail("schema.record", "; ".join(errs[:3]), uid)
            continue
        if rec["update_id"] != uid:
            res.fail("path.layout", "file name differs from update_id", uid)
            continue
        records[uid] = rec
        res.ok("schema.record", uid)

    # coverage vs plan
    cands = {d["update_id"]: d for d in plan["candidates"]}
    todo = {u for u, d in cands.items() if d["decision"] in ("NEW", "CONTENT_UPDATE")}
    stems = {f[:-5] for f in files if f.endswith(".json")}
    if stems != todo or len(files) != plan["counts"]["to_process"]:
        res.fail("coverage.plan", "records=%d to_process=%d missing=%d extra=%d" % (
            len(files), plan["counts"]["to_process"], len(todo - stems), len(stems - todo)))
    else:
        res.ok("coverage.plan")
    for uid in cands:
        d = cands[uid]
        if d["decision"] == "EXCLUDED" and d.get("reason_code") == "UNSTABLE_CONTENT_HASH":
            res.fail("stability.hash", "same update_id with different hashes in one session", uid)
    if ev_ok is not None and state == "COLLECTION_PARTIAL":
        for uid in sorted(records):
            if uid not in ev_ok:
                res.fail("completeness.failed", "update is not publishable by its own evidence although package_state=%s" % state, uid)
    elif state != "COMPLETE" and files:
        # A partial collection may report, but it never opens a PR with records (runbook: partial is treated as failed).
        res.fail("completeness.failed", "records present although package_state=%s" % state)

    seen_keys = {}
    limit = config["quote_limit_chars"]
    for uid, rec in records.items():
        d = cands.get(uid)
        v2 = rec["schema_version"] == "adp-update-record/v2"
        if d is not None:
            if rec["content_sha256"] != d["content_sha256"]:
                res.fail("coverage.hash", "record hash differs from plan", uid)
            if d["decision"] == "CONTENT_UPDATE" and rec.get("supersedes_content_sha256") != d.get("previous_content_sha256"):
                res.fail("content_update.supersedes", "supersedes_content_sha256 missing or not the published hash", uid)
            if d["decision"] == "NEW" and rec.get("supersedes_content_sha256"):
                res.fail("content_update.supersedes", "NEW record claims to supersede", uid)
        pub = published.get(uid)
        if pub and pub["content_sha256"] == rec["content_sha256"]:
            res.fail("dedupe.published", "same update_id and hash already published", uid)
        if branch_name(uid, rec["content_sha256"]) in open_prs:
            res.fail("dedupe.open_pr", "an open PR already uses this branch", uid)
        ck = rec["canonical_key"] if v2 else rec.get("source_metadata", {}).get("canonical_url") or rec["source_url"]
        if ck in seen_keys:
            res.fail("dedupe.in_run", "canonical_key shared with %s" % seen_keys[ck], uid)
        seen_keys[ck] = uid
        if not v2:
            res.fail("schema.record", "adp-update-record/v1 is not accepted by the Gate (v2 required)", uid)
            continue
        # release status policy: drafts never ship; prereleases are excluded when the package policy says so
        rs = rec["release_status"]
        if rs == "draft" or (rs == "prerelease" and config["prerelease_policy"] == "EXCLUDE_MVP"):
            res.fail("policy.release_status", "%s record not allowed (prerelease_policy=%s)" % (rs, config["prerelease_policy"]), uid)
        # collection claim
        col = rec["collection"]
        if col["status"] == "COMPLETE" and (state != "COMPLETE" or col["failures"]):
            res.fail("completeness.claimed", "record says COMPLETE but plan/failures disagree", uid)
        # evidence
        refs = {e["ref_id"]: e for e in rec["evidence_references"]}
        for e in rec["evidence_references"]:
            if e["update_id"] != uid:
                res.fail("evidence.fact", "evidence_reference points at another update", uid)
        claim_ids, keys = set(), set()
        bad_fact = bad_basis = False
        for c in rec["claims"]:
            if c["claim_id"] in claim_ids:
                res.fail("dedupe.claim_id", "duplicate claim_id %s" % c["claim_id"][:40], uid)
            claim_ids.add(c["claim_id"])
            if c.get("dedupe_key"):
                if c["dedupe_key"] in keys:
                    res.fail("dedupe.claim_key", "same dedupe_key twice", uid)
                keys.add(c["dedupe_key"])
            er = c.get("evidence_refs") or []
            if c["kind"] == "FACT" and (not er or any(r not in refs for r in er)):
                bad_fact = True
            if c["kind"] == "INFERENCE" and not (c.get("basis") or "").strip():
                bad_basis = True
        if bad_fact:
            res.fail("evidence.fact", "FACT claim without resolvable evidence_refs", uid)
        else:
            res.ok("evidence.fact", uid)
        if bad_basis:
            res.fail("evidence.inference_basis", "INFERENCE claim without basis", uid)
        for g in rec.get("usage_guidance", []):
            if not g["evidence_refs"] or any(r not in refs for r in g["evidence_refs"]):
                res.fail("evidence.usage_guidance", "usage_guidance %s lacks resolvable evidence_refs" % g["id"][:40], uid)
        # permissions per stage and per source_id
        srcs = rec["source_references"]
        pol_limit = limit
        for sr in srcs:
            sid = sr["source_id"]
            if not reg.has(sid):
                res.fail("permission.source", "unknown source_id %s" % sid[:40], uid)
                continue
            s = reg.get(sid)
            pol_limit = min(pol_limit, s["project_policy"]["quote_limit_chars"])
            if sr["origin"] == "MANUAL":
                ok, why = R.check_manual(s)
            else:
                ok, why = R.check_stage(s, "collect", now)
            if not ok:
                res.fail("permission.collect", "%s: %s" % (sid, why), uid)
            for stage in ("process", "publish"):
                ok, why = R.check_stage(s, stage, now)
                if not ok:
                    res.fail("permission.%s" % stage, "%s: %s" % (sid, why), uid)
        for e in rec["evidence_references"]:
            if len(e.get("excerpt", "")) > pol_limit:
                res.fail("quote.limit", "excerpt %s exceeds %d chars" % (e["ref_id"][:40], pol_limit), uid)
        url_probs = U.external_url_problems(rec)
        if url_probs:
            res.fail("evidence.https_url", "; ".join(url_probs[:3]) + (" (+%d)" % (len(url_probs) - 3) if len(url_probs) > 3 else ""), uid)
        else:
            res.ok("evidence.https_url", uid)
        _analysis_origin(res, rec, uid)
        _strict_quality(res, rec, uid, config.get("content_review", True))
        # ja/en parity
        _parity(res, rec, uid)
        if rec["flagged_claims"]:
            res.fail("review.flagged_claims", "%d flagged claim(s)" % len(rec["flagged_claims"]), uid)
        if rec["release_status"] == "unknown":
            res.fail("review.unknown_status", "release_status unknown", uid)
        if any(c["kind"] == "UNKNOWN" for c in rec["claims"]):
            res.fail("review.unknowns", "UNKNOWN claims listed", uid)

    # raw text, paths, secrets over every file (not only validated ones)
    tmp = os.path.realpath(tempfile.gettempdir())
    for root, _, fnames in os.walk(run_dir):
        for fn in fnames:
            full = os.path.join(root, fn)
            if os.path.islink(full):
                continue
            rel = os.path.relpath(full, run_dir)
            try:
                with open(full, encoding="utf-8") as f:
                    text = f.read()
            except (UnicodeDecodeError, OSError):
                res.fail("raw_text.html", "binary or unreadable file: %s" % rel)
                continue
            if HTML_RE.search(text):
                res.fail("raw_text.html", "HTML markup in %s" % rel)
            if any(r.search(text) for r in PATH_RES) or tmp + os.sep in text:
                res.fail("raw_text.path", "local or temp path in %s" % rel)
            if any(r.search(text) for r in SECRET_RES):
                res.fail("raw_text.secret", "secret-like string in %s" % rel)
            if fn.endswith(".json"):
                try:
                    data = json.loads(text)
                except ValueError:
                    continue
                longest = max((len(s) for _, s in _strings(data)), default=0)
                if longest > config["max_string_chars"]:
                    res.fail("raw_text.long_string", "string of %d chars in %s" % (longest, rel))
    return res.as_dict()


def _analysis_origin(res, rec, uid):
    """ai_generated true is allowed only for a validated Kiro agent output whose text still matches the validated digest.
    Template records must say ai_generated false. A record without an analysis block is not judged here."""
    a = (rec.get("source_metadata") or {}).get("analysis")
    if a is None:
        return
    origin, ai = a.get("origin"), a.get("ai_generated")
    why = None
    if origin == "DETERMINISTIC_TEMPLATE":
        why = None if ai is False else "template origin must have ai_generated false"
    elif origin == "AGENT_INFERENCE":
        m = a.get("model") or {}
        if ai is not True or a.get("validated") is not True:
            why = "AGENT_INFERENCE needs ai_generated true and validated true"
        elif m.get("produced_by") != "kiro-agent" or not m.get("name"):
            why = "model block lacks produced_by kiro-agent or name"
        elif a.get("fact_accuracy") != "UNCONFIRMED_PENDING_HUMAN_REVIEW" or a.get("accuracy") != "NOT_MEASURED":
            why = "accuracy must stay unconfirmed until a human reviews it"
        elif a.get("output_sha256") != AN.analysis_digest(rec):
            why = "record text differs from the validated output (digest mismatch)"
    elif ai is True:
        why = "ai_generated true without a validated output"
    if why:
        res.fail("analysis.agentic", why, uid)
    else:
        res.ok("analysis.agentic", uid)


def _strict_quality(res, rec, uid, content_review=True):
    """Mechanical checks of records analyzed under prompt v3 (rules_prompt_version stamped by the merge). Older records are not
    judged here. REVIEW checks only report; none of these checks says the analysis is correct or complete."""
    if not Q.is_strict_record(rec):
        return
    for cid, probs in (("evidence.pinning", Q.pin_problems(rec)), ("analysis.unknown_reason", Q.unknown_record_problems(rec)),
                       ("analysis.aws_impact", Q.aws_record_problems(rec)), ("quality.change_coverage", Q.coverage_record_problems(rec)),
                       ("quality.conditions", Q.condition_record_flags(rec)),
                       ("quality.certainty_parity", Q.parity_record_flags(rec))):
        if probs:
            res.fail(cid, "; ".join(probs[:3]) + (" (+%d)" % (len(probs) - 3) if len(probs) > 3 else ""), uid)
        else:
            res.ok(cid, uid)
    if content_review:
        _content_review(res, rec, uid)


def _content_review(res, rec, uid):
    """Content rules of adp.quality.content_findings. Each rule is its own check id so a dangerous recommendation is never
    buried among ordinary warnings: safety-critical findings start with DANGER and have their own ids. These checks do not
    show that an analysis is correct; findings of semantic rules are candidates for the independent semantic review."""
    by = {}
    for f in Q.content_findings(rec, include_conditions=False):
        by.setdefault(f["code"], []).append(f)
    for code in Q.CONTENT_RULES:
        if code == "CONDITION_MISSING_CANDIDATE":
            continue
        cid, fs = Q.gate_check_id(code), by.get(code)
        if fs:
            head = "DANGER " if code in Q.SAFETY_CRITICAL else ""
            res.fail(cid, head + "; ".join("%s: %s" % (f["where"], f["detail"]) for f in fs[:2]) + (" (+%d)" % (len(fs) - 2) if len(fs) > 2 else ""), uid)
        else:
            res.ok(cid, uid)


def _parity(res, rec, uid):
    pairs = [("title", rec["title"]), ("summary", rec["summary"])]
    pairs += [("claim:" + c["claim_id"], c["text"]) for c in rec["claims"] + rec["flagged_claims"]]
    for g in rec.get("usage_guidance", []):
        pairs += [("guidance:" + g["id"], g["text"]), ("constraints:" + g["id"], g["constraints"])]
    for k, v in (rec.get("localized") or {}).items():
        if isinstance(v, dict) and set(v) & {"ja", "en"}:
            pairs.append(("localized:" + k, v))
    missing = [n for n, t in pairs if not (t.get("ja", "").strip() and t.get("en", "").strip())]
    if missing:
        res.fail("parity.missing", "empty ja or en: %s" % ",".join(m[:30] for m in missing[:3]), uid)
        return
    same = [n for n, t in pairs if t["ja"].strip() == t["en"].strip() and re.search(r"[A-Za-z]{3}", t["en"])]
    if same:
        res.fail("parity.untranslated", "ja equals en: %s" % ",".join(m[:30] for m in same[:3]), uid)
    noja = [n for n, t in pairs if len(t["ja"]) >= 10 and not CJK_RE.search(t["ja"])]
    if noja:
        res.fail("parity.ja_script", "ja text without Japanese characters: %s" % ",".join(m[:30] for m in noja[:3]), uid)
