#!/usr/bin/env python3
"""Technical evidence audit of the AI-DLC analyses v2.11.5 and v2.11.4 (Phase 1, WP3 to WP7).

Reads the past Evidence under docs/evidence/phase-1/final-refinement/aidlc-final/ (read only, never written), re-reads the
pinned upstream files, audits every claim and reference, builds a candidate revision with corrections, and writes:
  docs/evidence/phase-1/technical-evidence-audit/  (claim-audit.json, evidence-audit.json, quality-metrics.json,
                                                      aidlc-candidate/..., candidate-hashes.json)
  docs/design/phase-1/technical-evidence-audit/    (wp3 .. wp7 documents)
Network: only GET of raw.githubusercontent.com for the pinned commits (the files the records already cite). With --offline
or when a file cannot be read, the affected references are NOT_EXECUTED, never VERIFIED.

Usage: python3 scripts/phase1_technical_audit.py --cache <dir outside the repository> [--offline]
AI cross-checking is not human verification. Two articles do not measure product-wide accuracy. Nothing here sets HUMAN_APPROVED.
"""
import argparse
import copy
import difflib
import hashlib
import json
import os
import re
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from adp import analysis as AN  # noqa: E402
from adp import pinning as PIN  # noqa: E402
from adp import publish_check as PC  # noqa: E402
from adp import quality as Q  # noqa: E402
from adp import record as Rec  # noqa: E402
from adp import urlcheck as U  # noqa: E402
from adp.registry import Registry  # noqa: E402

REPO = "awslabs/aidlc-workflows"
VERSIONS = ("11.5", "11.4")  # newest first
BASE = os.path.join(ROOT, "docs", "evidence", "phase-1", "final-refinement", "aidlc-final")
OUT_EV = os.path.join(ROOT, "docs", "evidence", "phase-1", "technical-evidence-audit")
OUT_DOC = os.path.join(ROOT, "docs", "design", "phase-1", "technical-evidence-audit")
CAND = os.path.join(OUT_EV, "aidlc-candidate")
PERMITTED_SOURCES = ("aidlc-git-files", "aidlc-tags", "aidlc-release-meta")
QUOTE_LIMIT = 200
CLASSES = ("SUPPORTED", "PARTIALLY_SUPPORTED", "UNSUPPORTED", "CONTRADICTED", "INFERENCE", "UNKNOWN")
SECTION_KEY = {"specific-changes": "specific_changes", "aws-developer-impact": "aws_developer_impact", "use-cases": "use_cases",
               "how-to-use": "how_to_use", "applicability": "applicability", "constraints": "constraints",
               "compatibility": "compatibility", "security-considerations": "security_considerations", "unknowns": "unknowns"}

# Claims whose cited lines the auditing agent opened and compared with the claim text (long cited lines were shown cut at a few
# hundred characters; the rest is covered by the token check). All other FACT claims: AI_TOKEN_CHECK (mechanical grounding of
# code spans, versions and numbers, plus a skim of the claim text). Neither tier is a human check.
AI_READ = {
    "11.5": {"specific-changes-%d" % i for i in range(1, 20)} | {"compatibility-1", "compatibility-2", "compatibility-3",
             "how-to-use-1", "how-to-use-5", "constraints-2", "security-considerations-1", "applicability-14"},
    "11.4": {"specific-changes-%d" % i for i in range(1, 11)} | {"specific-changes-18", "compatibility-1", "compatibility-2",
             "compatibility-3", "constraints-1", "aws-developer-impact-1", "applicability-15", "security-considerations-1",
             "security-considerations-2", "how-to-use-1", "how-to-use-2", "how-to-use-5", "how-to-use-8"},
}

# (version, claim_id) -> (classification, issue). Everything else without an override follows the default rule.
OVERRIDES = {
    ("11.5", "specific-changes-2"): ("PARTIALLY_SUPPORTED",
        "CHANGELOG line 72 names four cases that get one line with their own step: a copied install, a pinned project, a package "
        "manager's install and an unattended run. The claim says 'other installs and unattended runs', which drops the pinned project."),
    ("11.5", "compatibility-2"): ("PARTIALLY_SUPPORTED",
        "aidlc-doctor.ts L584-597: emitDoctorUsage prints JSON only when --json is set; otherwise it prints the message as plain text "
        "(exit 2 either way). The claim says the usage errors print JSON, which also covers '--export with --quiet' and '--output "
        "without --export' without --json, where no JSON is printed."),
    ("11.5", "applicability-1"): ("PARTIALLY_SUPPORTED",
        "CHANGELOG line 71 (r1): the question is asked 'at a terminal on a native install'. The claim drops the terminal condition; "
        "line 72 says an unattended run only gets one line."),
    ("11.5", "aws-developer-impact-2"): ("INFERENCE",
        "WEAK_AWS_LINK: the item states itself that no source mentions AWS and that an AWS pipeline running these commands is an "
        "assumption. The impact is generic CI/CD, not AWS-specific. Removed in the candidate."),
    ("11.4", "specific-changes-10"): ("PARTIALLY_SUPPORTED",
        "CITATION_GAP: the claim lists `skeleton: on`; in core/scopes/aidlc-infra.md it is at line 9, but the cited ranges are L10 and "
        "L10-L15. The value is true at the pinned commit; the evidence does not cover it. Removed from the candidate claim."),
    ("11.4", "how-to-use-2"): ("PARTIALLY_SUPPORTED",
        "OVERGENERAL_ADVICE: the claim tells every script that refreshes a Kiro CLI (V2) project to pass --harness kiro-v2. CHANGELOG "
        "line 8 says a refresh keeps the project's harness, so only scripts that pass `--harness kiro` need to change."),
    ("11.4", "security-considerations-2"): ("PARTIALLY_SUPPORTED",
        "LOOSE_PARAPHRASE: CHANGELOG line 144 says such an install 'is held in unattended runs'. The claim says an unattended job 'no "
        "longer installs' it, drops the condition 'which no approved plan names', and replaces it with 'nobody asked for'."),
}

# Candidate corrections: (version, claim_id, [(lang, old, new)], extra refs to add)
EDITS = [
    ("11.5", "specific-changes-2", [
        ("en", "Other installs and unattended runs get one line with their own step.",
         "A copied install, a pinned project, a package manager's install and an unattended run get one line with their own step."),
        ("ja", "それ以外のインストールと無人実行には、それぞれの手順を示す1行が出ます。",
         "コピーしたインストール、ピン留めしたプロジェクト、パッケージマネージャーのインストール、無人実行には、それぞれの手順を示す1行が出ます。")], []),
    ("11.5", "compatibility-2", [
        ("en", "Usage errors (`--output` without `--export`, or `--export` with `--json` or `--quiet`) print JSON with `code: 2`, `status: usage` and `ok: false`.",
         "Usage errors (`--output` without `--export`, or `--export` with `--json` or `--quiet`) exit 2. With `--json` they print JSON with `code: 2`, `status: usage` and `ok: false`; without `--json` they print the message as plain text."),
        ("ja", "使い方の誤り(`--export` なしの `--output`、`--json` や `--quiet` と `--export` の併用)は、`code: 2`、`status: usage`、`ok: false` の JSON を出力します。",
         "使い方の誤り(`--export` なしの `--output`、`--json` や `--quiet` と `--export` の併用)は終了コード 2 になります。`--json` を付けた場合は `code: 2`、`status: usage`、`ok: false` の JSON を出力し、付けない場合はメッセージをプレーンテキストで出力します。")], []),
    ("11.5", "applicability-1", [
        ("en", "Only a native install asks about the update.", "Only a native install at a terminal asks about the update."),
        ("ja", "更新について尋ねるのはネイティブのインストールだけです。", "更新について尋ねるのは、端末でのネイティブのインストールだけです。")], []),
    ("11.4", "specific-changes-10", [
        ("en", "`summary_confirmation: on`, `skeleton: on`, `sensors: on`", "`summary_confirmation: on`, `sensors: on`"),
        ("ja", "`summary_confirmation: on`、`skeleton: on`、`sensors: on`", "`summary_confirmation: on`、`sensors: on`")], []),
    ("11.4", "how-to-use-2", [
        ("en", "In scripts that refresh a Kiro CLI (V2) project, pass `--harness kiro-v2`, for example `aidlc config --harness kiro-v2 --yes`.",
         "A script that passes `--harness kiro` to refresh a Kiro CLI (V2) project must pass `--harness kiro-v2` instead, for example `aidlc config --harness kiro-v2 --yes`. A refresh without `--harness` keeps the project's harness."),
        ("ja", "Kiro CLI (V2) のプロジェクトを更新するスクリプトでは、`--harness kiro-v2` を渡します。たとえば `aidlc config --harness kiro-v2 --yes` です。",
         "Kiro CLI (V2) のプロジェクトを更新するために `--harness kiro` を渡しているスクリプトは、代わりに `--harness kiro-v2` を渡します。たとえば `aidlc config --harness kiro-v2 --yes` です。`--harness` なしの更新は、プロジェクトのハーネスをそのまま保ちます。")], ["r1"]),
    ("11.4", "security-considerations-2", [
        ("en", "An unattended job no longer installs a system package nobody asked for on finished or archived work.",
         "A system package install the agent starts on finished or archived work, which no approved plan names, is held in unattended runs too."),
        ("ja", "無人のジョブは、終了済みまたはアーカイブ済みの作業で、誰も求めていないシステムパッケージをインストールしなくなりました。",
         "終了済みまたはアーカイブ済みの作業でエージェントが開始する、承認したどのプランにも挙がっていないシステムパッケージのインストールは、無人実行でも保留されます。")], []),
]

V5_AWS_QS = {
    "kind": "UNKNOWN", "claim_ids": ["aws-developer-impact-1"], "action_needed": "NONE",
    "text": {"en": "AWS relevance: not shown. No change names an AWS service, so no AWS-specific impact is claimed. The script-facing changes above apply to any CI/CD job that runs those commands, whether or not it belongs to an AWS project.",
             "ja": "AWS との関連: 示されていません。AWS のサービスを名指しする変更はないため、AWS 固有の影響は主張しません。上記のスクリプトに影響する変更は、AWS のプロジェクトかどうかにかかわらず、それらのコマンドを実行するすべての CI/CD のジョブに当てはまります。"}}


# ------------------------------------------------------------------------------------------------------------- helpers
def jload(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def jwrite(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2, sort_keys=True)
        f.write("\n")


def twrite(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text.rstrip("\n") + "\n")


def uid(v):
    return "aidlc-release-v2.%s" % v


def walk_strings(o, path=""):
    if isinstance(o, dict):
        for k, v in o.items():
            yield from walk_strings(v, path + "/" + k)
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from walk_strings(v, path + "/%d" % i)
    elif isinstance(o, str):
        yield path, o


class Reader:
    def __init__(self, cache, offline):
        self.cache, self.offline, self.fetched = cache, offline, []

    def read(self, commit, path):
        PIN.safe_path(path)
        local = os.path.join(self.cache, commit, path)
        if not os.path.isfile(local):
            if self.offline:
                raise OSError("not cached and offline: %s@%s" % (path, commit[:7]))
            url = "https://raw.githubusercontent.com/%s/%s/%s" % (REPO, commit, path)
            os.makedirs(os.path.dirname(local), exist_ok=True)
            with urllib.request.urlopen(url, timeout=30) as r:
                data = r.read()
            with open(local, "wb") as f:
                f.write(data)
            self.fetched.append("%s@%s" % (path, commit[:7]))
        with open(local, "rb") as f:
            raw = f.read()
        return PIN.raw_lines(raw), PIN.git_blob_sha(raw)


def ref_text(ref, reader):
    lines, _ = reader.read(ref["source_commit_sha"], ref["path"])
    a, b = (ref["line_start"], ref["line_end"]) if ref["reference_type"] == "LINK" else (ref["file_line"], ref["file_line"])
    return "\n".join(lines[a - 1:b])


def tokens(text):
    toks = set(re.findall(r"`([^`]+)`", text))
    toks |= set(re.findall(r"(?<![\w.-])v?\d+(?:\.\d+)+(?![\w])", text))
    return toks


def longest_run(a, b):
    m = difflib.SequenceMatcher(None, a, b, autojunk=False).find_longest_match(0, len(a), 0, len(b))
    return m.size


def topics(version, claim, section, ref_blob):
    t = claim["text"]["en"]
    out = []
    if re.search(r"\bexit(s|ed)?\b|exit code", t, re.I):
        out.append("EXIT_CODE")
    if section == "compatibility" or "Breaking for scripts" in ref_blob or "breaking for scripts" in t.lower():
        out.append("BREAKING_CHANGE")
    if re.search(r"`aidlc [^`]*`|--[a-z]", t):
        out.append("CLI_BEHAVIOR")
    if section == "compatibility" or re.search(r"\b2\.\d+\.\d+|older|newer|or later|or earlier", t):
        out.append("VERSION_COMPAT")
    if "Kiro" in t:
        out.append("KIRO_RELATION")
    if section == "aws_developer_impact":
        out.append("AWS_IMPACT")
    if section in ("applicability", "constraints"):
        out.append("APPLICABILITY_CONSTRAINT")
    return out


def section_of(claim_id):
    for pre, key in SECTION_KEY.items():
        if claim_id.startswith(pre + "-"):
            return key
    raise KeyError(claim_id)


# ------------------------------------------------------------------------------------------------------------- audit
def audit_refs(v, rec, reader, reg, cfg):
    results = PIN.verify_detail({"record": rec}, lambda u, r: None, reader.read, REPO)
    by_id = {r["ref_id"]: r for r in results}
    prefixes, exact = cfg.get("supplement_path_prefixes", []), cfg.get("supplement_paths", [])
    out = []
    for ref in rec["evidence_references"]:
        res = by_id.get(ref["ref_id"], {"status": "NOT_EXECUTED", "detail": "not verified"})
        pl = PIN.parse_permalink(ref.get("url"))
        want_end = ref.get("line_end") or ref.get("file_line")
        want_start = ref.get("line_start") or ref.get("file_line")
        pinned_ok = bool(pl) and pl[0] == REPO and pl[1] == ref["source_commit_sha"] and pl[2] == ref["path"] and pl[3] == want_start
        path_ok = ref["path"] == cfg.get("changelog_file", "CHANGELOG.md") or ref["path"] in exact or any(ref["path"].startswith(p) for p in prefixes)
        sid = ref.get("source_id")
        src_ok = sid in PERMITTED_SOURCES and reg.has(sid) and reg.get(sid)["eligibility_status"] == "ELIGIBLE"
        q = ref.get("excerpt")
        row = {"ref_id": ref["ref_id"], "reference_type": ref["reference_type"], "path": ref["path"], "commit": ref["source_commit_sha"],
               "lines": [want_start, want_end], "verification": res["status"], "verification_detail": res.get("detail"),
               "blob_sha_matches": res.get("blob_sha") == ref.get("blob_sha") if res.get("blob_sha") else None,
               "permalink_pinned_and_consistent": pinned_ok, "permalink_https": U.https_url_problem(ref.get("url")) is None,
               "path_in_allowlist": path_ok, "source_id": sid, "source_permitted_and_eligible": src_ok,
               "quote_chars": len(q) if q is not None else None,
               "quote_within_limit": (len(q) <= QUOTE_LIMIT) if q is not None else None, "url": ref.get("url")}
        out.append(row)
    return out


def audit_claims(v, rec, ref_rows, reader):
    refs = {r["ref_id"]: r for r in rec["evidence_references"]}
    rows_by_ref = {r["ref_id"]: r for r in ref_rows}
    sections = {cid: s for s, ids in rec["source_metadata"]["analysis"]["sections"].items() for cid in ids}
    rows = []
    for c in rec["claims"]:
        cid, kind = c["claim_id"], c["kind"]
        section = sections.get(cid) or section_of(cid)
        rids = c.get("evidence_refs", [])
        try:
            blob = "\n".join(ref_text(refs[x], reader) for x in rids if x in refs)
            executed = True
        except (OSError, ValueError):
            blob, executed = "", False
        miss = sorted(t for t in tokens(c["text"]["en"]) if t not in blob) if kind == "FACT" and executed else []
        all_match = bool(rids) and all(x in rows_by_ref and rows_by_ref[x]["verification"] == "MATCH" for x in rids)
        run = longest_run(c["text"]["en"], blob) if blob else 0
        if (v, cid) in OVERRIDES:
            cls, issue = OVERRIDES[(v, cid)]
        elif kind == "UNKNOWN":
            cls, issue = "UNKNOWN", None
        elif kind == "INFERENCE":
            cls, issue = "INFERENCE", None
        elif not executed:
            cls, issue = "UNKNOWN", "NOT_EXECUTED: pinned file could not be read"
        elif not all_match:
            cls, issue = "UNSUPPORTED", "a cited reference does not verify at the pinned commit"
        else:
            cls, issue = "SUPPORTED", None
        depth = "NOT_APPLICABLE" if kind != "FACT" else ("AI_READ" if cid in AI_READ[v] else "AI_TOKEN_CHECK")
        evidence_state = ("NO_EVIDENCE_BY_DESIGN" if kind == "UNKNOWN" else
                          "EVIDENCE_EXISTS_SUPPORTS" if cls == "SUPPORTED" else
                          "EVIDENCE_EXISTS_PARTIAL" if cls == "PARTIALLY_SUPPORTED" else
                          "BASIS_ONLY_NOT_SUPPORT" if cls == "INFERENCE" else "EVIDENCE_INSUFFICIENT")
        first_link = next((refs[x]["url"] for x in rids if x in refs), None)
        rows.append({"claim_id": cid, "kind": kind, "scope": c.get("scope"), "section": section, "classification": cls,
                     "evidence_state": evidence_state, "verification_depth": depth,
                     "behavior_execution": "NOT_EXECUTED" if kind == "FACT" else "NOT_APPLICABLE",
                     "evidence_refs": rids, "all_refs_verify": all_match, "ungrounded_tokens": miss,
                     "longest_verbatim_run_chars": run, "topics": topics(v, c, section, blob),
                     "issue": issue, "first_permalink": first_link,
                     "candidate_action": "REMOVED" if (v, cid) == ("11.5", "aws-developer-impact-2") else ("TEXT_CORRECTED" if any(e[0] == v and e[1] == cid for e in EDITS) else "UNCHANGED")})
    return rows


# ------------------------------------------------------------------------------------------------------------- candidate
def replace_once(text, old, new, where):
    if text.count(old) != 1:
        raise SystemExit("candidate edit: %r found %d times in %s" % (old[:50], text.count(old), where))
    return text.replace(old, new)


def build_candidate(v, base_detail, base_out):
    detail, out = copy.deepcopy(base_detail), copy.deepcopy(base_out)
    rec = detail["record"]
    claims = {c["claim_id"]: c for c in rec["claims"]}
    changes = []
    for ver, cid, subs, add_refs in EDITS:
        if ver != v:
            continue
        sec = section_of(cid)
        item = out["fields"][sec][int(cid.rsplit("-", 1)[1]) - 1]
        assert item["text"] == claims[cid]["text"], "analysis item and record claim differ for %s" % cid
        before = copy.deepcopy(claims[cid]["text"])
        for lang, old, new in subs:
            claims[cid]["text"][lang] = replace_once(claims[cid]["text"][lang], old, new, cid)
            item["text"][lang] = replace_once(item["text"][lang], old, new, cid)
        for r in add_refs:
            for tgt in (claims[cid], item):
                if r not in tgt["evidence_refs"]:
                    tgt["evidence_refs"].append(r)
        changes.append({"claim_id": cid, "change": "TEXT_CORRECTED", "before": before, "after": copy.deepcopy(claims[cid]["text"]),
                        "evidence_refs_added": add_refs})
    if v == "11.5":  # WP5: remove the weakly AWS-linked inference
        cid = "aws-developer-impact-2"
        gone = claims[cid]
        idx = out["fields"]["aws_developer_impact"]
        assert idx[1]["text"] == gone["text"]
        changes.append({"claim_id": cid, "change": "REMOVED", "before": copy.deepcopy(gone["text"]), "after": None,
                        "reason": "The AWS link is an assumption of the analysis itself; no source mentions AWS."})
        idx.pop(1)
        rec["claims"] = [c for c in rec["claims"] if c["claim_id"] != cid]
        rec["source_metadata"]["analysis"]["sections"]["aws_developer_impact"].remove(cid)
        qs_new = copy.deepcopy(V5_AWS_QS)
        for qs in (rec["source_metadata"]["analysis"]["quick_summary"], out["quick_summary"]):
            pos = next(i for i, q in enumerate(qs) if q["claim_ids"] == [cid])
            if qs is out["quick_summary"]:
                changes.append({"claim_id": "quick_summary[%d]" % pos, "change": "REPLACED", "before": copy.deepcopy(qs[pos]["text"]),
                                "after": qs_new["text"], "reason": "quick summary pointed at the removed inference"})
            qs[pos] = copy.deepcopy(qs_new)
    an = rec["source_metadata"]["analysis"]
    an["output_sha256"] = AN.analysis_digest(rec)
    an["candidate_revision"] = {"revision": "adp-technical-evidence-audit/r1", "base": "docs/evidence/phase-1/final-refinement/aidlc-final",
                                "ai_cross_check_only": True, "human_review": "NOT_DONE", "changed_claims": [c["claim_id"] for c in changes]}
    detail["labels"]["analysis"] = copy.deepcopy(an)
    detail["labels"]["candidate_not_published"] = True
    assert rec["review_status"] != "HUMAN_APPROVED" and "human_review" not in detail
    return detail, out, changes


def validate_candidate(detail):
    rec = detail["record"]
    problems = []
    problems += ["record: " + e for e in Rec.validate_record(rec)]
    problems += ["https: " + e for e in U.external_url_problems(rec)]
    if (rec["source_metadata"]["analysis"].get("output_sha256")) != AN.analysis_digest(rec):
        problems.append("analysis digest mismatch")
    for name, fn in (("evidence.pinning", Q.pin_problems), ("analysis.unknown_reason", Q.unknown_record_problems),
                     ("analysis.aws_impact", Q.aws_record_problems), ("quality.change_coverage", Q.coverage_record_problems)):
        problems += ["%s: %s" % (name, p) for p in fn(rec)]
    flags = list(Q.condition_record_flags(rec)) + list(Q.parity_record_flags(rec))
    pairs = [(c["claim_id"], c["text"]) for c in rec["claims"]] + [("summary", rec["summary"]), ("title", rec["title"])]
    for n, t in pairs:
        if not (t.get("ja", "").strip() and t.get("en", "").strip()):
            problems.append("parity.missing: " + n)
    return problems, flags


# ------------------------------------------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", required=True, help="directory outside the repository for pinned upstream files")
    ap.add_argument("--offline", action="store_true")
    a = ap.parse_args()
    reader = Reader(a.cache, a.offline)
    reg = Registry.load()
    cfg = jload(os.path.join(ROOT, "packages", "aidlc", "package.json"))

    base_detail = {v: jload(os.path.join(BASE, "site-data", "updates", uid(v) + ".json")) for v in VERSIONS}
    base_out = {v: jload(os.path.join(BASE, "analysis-output", uid(v) + ".json")) for v in VERSIONS}
    base_index = jload(os.path.join(BASE, "site-data", "index.json"))

    ref_audit, claim_audit = {}, {}
    for v in VERSIONS:
        rec = base_detail[v]["record"]
        ref_audit[v] = audit_refs(v, rec, reader, reg, cfg)
        claim_audit[v] = audit_claims(v, rec, ref_audit[v], reader)

    cand_detail, cand_out, changes = {}, {}, {}
    for v in VERSIONS:
        cand_detail[v], cand_out[v], changes[v] = build_candidate(v, base_detail[v], base_out[v])
    problems = {v: validate_candidate(cand_detail[v]) for v in VERSIONS}
    for v in VERSIONS:
        if problems[v][0]:
            raise SystemExit("candidate %s invalid: %s" % (v, problems[v][0][:5]))

    # candidate files and hashes
    hashes = {"schema_version": "adp-candidate-hashes/v1", "status": "CANDIDATE_NOT_PUBLISHED", "human_review": "NOT_DONE",
              "canonicalization": "sha256 over adp.util.canonical_json(record), the same function as adp.publish_check.review_digest "
                                  "(json.dumps with sorted keys, separators (',', ':'), ensure_ascii False, UTF-8). "
                                  "`file_sha256` is the sha256 of the bytes of the written file.",
              "records": []}
    for v in VERSIONS:
        jp = os.path.join(CAND, "candidate-site-data", "updates", uid(v) + ".json")
        jwrite(jp, cand_detail[v])
        jwrite(os.path.join(CAND, "analysis-output", uid(v) + ".json"), cand_out[v])
        with open(jp, "rb") as f:
            fb = f.read()
        base_rec = base_detail[v]["record"]
        hashes["records"].append({
            "update_id": uid(v), "version": base_rec["version"], "record_sha256": PC.review_digest(cand_detail[v]["record"]),
            "base_record_sha256": PC.review_digest(base_rec), "file": "aidlc-candidate/candidate-site-data/updates/%s.json" % uid(v),
            "file_sha256": hashlib.sha256(fb).hexdigest(),
            "review_status": cand_detail[v]["record"]["review_status"], "changed_claims": [c["claim_id"] for c in changes[v]]})
    idx = copy.deepcopy(base_index)
    idx["candidate_not_published"] = True
    idx["preview_not_published"] = True
    jwrite(os.path.join(CAND, "candidate-site-data", "index.json"), idx)
    hashes["index_file_sha256"] = hashlib.sha256(open(os.path.join(CAND, "candidate-site-data", "index.json"), "rb").read()).hexdigest()
    jwrite(os.path.join(OUT_EV, "candidate-hashes.json"), hashes)

    diffs = {v: changes[v] for v in VERSIONS}
    jwrite(os.path.join(CAND, "before-after-diff.json"), {"schema_version": "adp-candidate-diff/v1", "original_unchanged": True, "changes": diffs})

    # metrics
    metrics = measure(base_detail, claim_audit, ref_audit, cand_detail)
    jwrite(os.path.join(OUT_EV, "quality-metrics.json"), metrics)

    audit = {"schema_version": "adp-evidence-audit/v1", "audited_at_commit_note": "see README; pinned upstream commits below",
             "ai_cross_check_only": True, "human_verification": "NOT_DONE",
             "pinned": {v: base_detail[v]["record"]["evidence_references"][0]["source_commit_sha"] for v in VERSIONS},
             "fetched_this_run": reader.fetched, "quote_limit_chars": QUOTE_LIMIT, "references": ref_audit,
             "candidate_checks": {v: {"problems": problems[v][0], "mechanical_flags": problems[v][1]} for v in VERSIONS}}
    jwrite(os.path.join(OUT_EV, "evidence-audit.json"), audit)
    jwrite(os.path.join(OUT_EV, "claim-audit.json"), {"schema_version": "adp-claim-audit/v1", "ai_cross_check_only": True,
                                                       "classes": list(CLASSES), "claims": claim_audit})

    import audit_docs  # generated documents live in a second module to keep this file readable
    audit_docs.write_all(OUT_DOC, claim_audit, ref_audit, metrics, base_detail, cand_detail, changes, hashes, problems)
    print("audit written; fetched this run: %d files" % len(reader.fetched))


def measure(base_detail, claim_audit, ref_audit, cand_detail):
    facts = [(v, c) for v in VERSIONS for c in claim_audit[v] if c["kind"] == "FACT"]
    with_ref = [x for x in facts if x[1]["evidence_refs"]]
    refs_by = {(v, r["ref_id"]): r for v in VERSIONS for r in ref_audit[v]}
    with_quote = [x for x in facts if any(refs_by[(x[0], r)]["reference_type"] == "QUOTE" for r in x[1]["evidence_refs"] if (x[0], r) in refs_by)]
    quotes = [r for v in VERSIONS for r in ref_audit[v] if r["reference_type"] == "QUOTE"]
    ai_ok = [x for x in facts if x[1]["classification"] == "SUPPORTED"]
    ai_part = [x for x in facts if x[1]["classification"] == "PARTIALLY_SUPPORTED"]
    ai_read = [x for x in facts if x[1]["verification_depth"] == "AI_READ"]
    ai_read_ok = [x for x in ai_read if x[1]["classification"] == "SUPPORTED"]
    ids = [(d["record"]["update_id"], d["record"]["canonical_key"], d["record"]["content_sha256"]) for d in cand_detail.values()]
    dup = len(ids) - len({i[0] for i in ids}) + len(ids) - len({i[1] for i in ids})
    N = "NOT_MEASURED"
    return {"schema_version": "adp-quality-metrics-initial/v1", "scope": "AI-DLC v2.11.5 and v2.11.4 only (2 articles, 1 package)",
            "generalization": "NONE. Two articles do not measure product-wide accuracy.", "synthetic": False,
            "definition_source": ["docs/evidence/phase-0/poc-07e/operational-design.md section 21",
                                  "docs/design/phase-1/m1/quality-metrics.md"],
            "metrics": [
                {"id": 1, "name": "information collection coverage", "status": N, "reason_code": "NO_INDEPENDENT_INVENTORY",
                 "numerator": None, "denominator": None, "value": None,
                 "note": "Two releases were selected by hand. No independent enumeration of official updates for a period exists."},
                {"id": 2, "name": "fact accuracy", "status": N, "reason_code": "NOT_YET_RUN", "numerator": None, "denominator": None, "value": None,
                 "definition_requires": "human verification against official information",
                 "ai_cross_check_indicative": {"name": "ai_cross_check_agreement", "not_a_substitute": True, "fact_claims": len(facts),
                    "supported": len(ai_ok), "partially_supported": len(ai_part), "unsupported_or_contradicted": len([x for x in facts if x[1]["classification"] in ("UNSUPPORTED", "CONTRADICTED")]),
                    "ai_read_depth_claims": len(ai_read), "ai_read_depth_supported": len(ai_read_ok),
                    "method": "AI agent compared claim text with cited pinned lines; mechanical token grounding for the rest",
                    "limit": "Same family of agent as the author of the analysis. Not independent. Not human."}},
                {"id": 3, "name": "evidence attachment rate", "status": "MEASURED", "reason_code": None, "synthetic": False,
                 "numerator": len(with_ref), "denominator": len(facts), "value": round(len(with_ref) / len(facts), 4),
                 "method": "deterministic: FACT claims with at least one evidence_refs entry that exists in the record / FACT claims",
                 "strict_variant": {"definition": "FACT claims with at least one QUOTE reference", "numerator": len(with_quote), "denominator": len(facts),
                                    "value": round(len(with_quote) / len(facts), 4)},
                 "auxiliary_quote_in_source": {"numerator": len([q for q in quotes if q["verification"] == "MATCH"]), "denominator": len(quotes),
                                               "method": "QUOTE references that verify (line, hash, verbatim quote) at the pinned commit"},
                 "constraint": "Formal metric. It does not show that the evidence supports the claim (see claim-audit.json)."},
                {"id": 4, "name": "duplicate publication rate", "status": N, "reason_code": "NO_DATA",
                 "numerator": None, "denominator": 0, "value": None,
                 "note": "Nothing is published, so the denominator is 0 and no rate is stated.",
                 "candidate_set_check": {"duplicate_update_id_or_canonical_key_pairs": dup, "records": len(ids), "not_a_publication_metric": True}},
                {"id": 5, "name": "time from official announcement to publication", "status": N, "reason_code": "NOT_YET_RUN", "value": None,
                 "note": "No PR was merged and nothing was published."},
                {"id": 6, "name": "human review effort", "status": N, "reason_code": "NOT_OBSERVABLE", "value": None,
                 "note": "No human review has been recorded."},
                {"id": 7, "name": "credit consumption", "status": N, "reason_code": "NOT_OBSERVABLE", "value": None,
                 "note": "Credit values are read from the Kiro screen by a person; none was recorded."}]}


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    main()
