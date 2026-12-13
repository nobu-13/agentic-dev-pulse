"""Candidate Gate: the Quality Gate plus the Phase 1.1 rules (publication-contract/2) at candidate generation time.

adp.gate.run_gate is the Quality Gate as pinned by the generator contract registry (adp.generator_contracts.quality_gate_ruleset_sha256) and by
reproductions of historical gate runs (scripts/backfill_gate_rerun.py, scripts/integrated_wp7_verify.py). It is left byte identical. Every path
that turns source data into a delivery candidate calls `run_candidate_gate` instead:

  - adp.pipeline.run_package           (collect, build records, Gate, delivery dry run)
  - adp.agentic.ingest                  (validated agent outputs to records, Gate, delivery dry run)
  - adp.delivery_run.run_delivery      (the Draft PR step: gate again over the stored run directory before adp.delivery.deliver)

adp.delivery.deliver refuses any gate result whose verdict is not PASS or REVIEW (REFUSED_GATE), so a BLOCK finding here stops the Draft PR.

Rules: `candidate.prompt_version` (BLOCK) refuses an agent-analyzed candidate whose prompt version is not the current one (no bypass of the
strict checks through an older prompt version). Every rule of adp.quality.PHASE11_RULES that is decidable from the record and the source registry becomes a check id
`phase11.<code lowercased>` with the severity of PHASE11_RULES. EVIDENCE_MUTATED needs the approved base record: the Draft PR step
(adp.delivery_run.run_delivery) reads the base of every correction candidate (supersedes_content_sha256) from main and BLOCKs when it cannot;
the earlier steps have no remote base and do not run it (a NEW candidate has no base and cannot fail it).

No legacy exemption exists here. The closed legacy list (adp.generator_contracts.load_legacy_revisions, publication-contract/1) is honored only by
the Publication Gate for an already approved revision; a candidate is by definition not approved, so it is always judged by contract 2. No
configuration switch turns these checks off, and the Quality Gate `content_review` switch does not reach them. The result can only get stricter
than the Quality Gate result: a PASS may become REVIEW or BLOCK, a BLOCK never becomes anything else.
"""
from . import gate as G
from . import quality as Q

CANDIDATE_GATE_VERSION = "adp-candidate-gate/1"
CHECK_PREFIX = "phase11."
# EVIDENCE_MUTATED is base-record dependent (see the module docstring); all other PHASE11_RULES are tree checks.
TREE_CODES = tuple(c for c in Q.PHASE11_RULES if c != "EVIDENCE_MUTATED")


def check_id(code):
    return CHECK_PREFIX + code.lower()


def approved_source_ids(reg):
    """Same definition as the Publication Gate (adp.publish_check._approved_source_ids): ELIGIBLE and publication permission GRANTED."""
    return {s["source_id"] for s in reg.doc["sources"]
            if s.get("eligibility_status") == "ELIGIBLE" and (s.get("publication_permission") or {}).get("state") == "GRANTED"}


def _verdict(checks):
    failed = [c for c in checks if c["result"] == "FAILED" and c["severity"] != G.WARNING]
    if any(c["severity"] == G.BLOCK for c in failed):
        return "BLOCK"
    return "REVIEW" if failed else "PASS"


PROMPT_CHECK = "candidate.prompt_version"


def prompt_version_problem(rec):
    """BLOCK reason when an agent-analyzed candidate was not produced under the current prompt contract, else None. The Quality Gate runs its
    strict checks only for records whose rules_prompt_version is the current one (adp.quality.is_strict_record) and skips the others, which is
    correct for historical reproductions but would let a new candidate escape them by naming an older prompt version. Template records
    (DETERMINISTIC_TEMPLATE) carry no prompt version and are judged by analysis.agentic in the Quality Gate."""
    a = ((rec.get("source_metadata") or {}).get("analysis") or {})
    if a.get("origin") != "AGENT_INFERENCE" and not rec.get("model_claim") and "rules_prompt_version" not in a and "prompt_version" not in a:
        return None
    got = {a.get("rules_prompt_version"), a.get("prompt_version")}
    if got != {Q.STRICT_PROMPT}:
        return "candidate prompt version %s is not the current %s" % (", ".join(sorted(str(x) for x in got)), Q.STRICT_PROMPT)
    return None


def scope_findings(rec, reg):
    """SOURCE_SCOPE_VIOLATION from the registry alone: an evidence path that is not a safe repository path, or that lies outside the exact
    use scope (final_eligibility.use_scope_paths) of its source. Package path prefixes are enforced when the file is fetched
    (adp.pinning.allowed_path raises PinError); this check makes the registry scope hold again on the stored record."""
    from . import pinning as PIN
    out = []
    for e in rec.get("evidence_references") or []:
        path, sid = e.get("path"), e.get("source_id")
        if not path:
            continue
        try:
            PIN.safe_path(path)
        except PIN.PinError as x:
            out.append(Q._p11("SOURCE_SCOPE_VIOLATION", e.get("ref_id", "?"), str(x)))
            continue
        if sid and reg.has(sid):
            scope = PIN.source_path_scope(reg.get(sid))
            if scope is not None and path not in scope:
                out.append(Q._p11("SOURCE_SCOPE_VIOLATION", e.get("ref_id", "?"), "path %s is outside the use scope of source %s" % (path, sid)))
    return out


BASE_UNAVAILABLE = object()  # value in base_records: a correction candidate whose approved base cannot be read (fails closed)


def base_records_from_main(remote, records):
    """{update_id: approved base record} for every correction candidate (a record with supersedes_content_sha256), read from main through the
    delivery remote (data/updates/<id>/<hash8>/data.json). A base that cannot be read, is not JSON or has another content hash is
    BASE_UNAVAILABLE, so the candidate BLOCKs instead of skipping EVIDENCE_MUTATED."""
    import json
    out = {}
    for rec in records:
        prev = rec.get("supersedes_content_sha256")
        if not prev:
            continue
        uid = rec.get("update_id")
        try:
            raw = remote.read_main_file("data/updates/%s/%s/data.json" % (uid, str(prev)[:8]))
            base = json.loads(raw.decode("utf-8")) if raw is not None else None
        except (ValueError, UnicodeDecodeError, AttributeError):
            base = None
        out[uid] = base if isinstance(base, dict) and base.get("content_sha256") == prev else BASE_UNAVAILABLE
    return out


def phase11_checks(records, reg, base_records=None):
    """Check entries (adp-gate-result/v2 check form) for the records of a run. base_records: {update_id: approved base record} for correction
    candidates (enables EVIDENCE_MUTATED)."""
    approved = approved_source_ids(reg)
    base_records = base_records or {}
    out = []
    for rec in records:
        uid = rec.get("update_id")
        base = base_records.get(uid)
        unavailable = base is BASE_UNAVAILABLE
        by = {}
        if unavailable:
            base = None
            by["EVIDENCE_MUTATED"] = [Q._p11("EVIDENCE_MUTATED", "record", "the approved base record of this correction candidate cannot be read "
                                             "(data/updates/%s/%s/data.json on main)" % (uid, str(rec.get("supersedes_content_sha256"))[:8]))]
        for f in Q.phase11_findings(rec, approved_source_ids=approved, base_rec=base) + scope_findings(rec, reg):
            by.setdefault(f["code"], []).append(f)
        why = prompt_version_problem(rec)
        out.append({"id": PROMPT_CHECK, "severity": G.BLOCK, "result": "FAILED" if why else "PASSED", "update_id": uid, "detail": why or ""})
        codes = TREE_CODES + (("EVIDENCE_MUTATED",) if base is not None or unavailable else ())
        for code in codes:
            fs = by.get(code)
            sev = Q.PHASE11_RULES[code]
            if fs:
                detail = "; ".join("%s: %s" % (f["where"], f["detail"]) for f in fs[:2]) + (" (+%d)" % (len(fs) - 2) if len(fs) > 2 else "")
                out.append({"id": check_id(code), "severity": sev, "result": "FAILED", "update_id": uid, "detail": detail[:200]})
            else:
                out.append({"id": check_id(code), "severity": sev, "result": "PASSED", "update_id": uid, "detail": ""})
    return out


def apply_phase11(gate_res, records, reg, base_records=None):
    """Returns a new gate result: the Quality Gate checks plus the Phase 1.1 checks, verdict and reason codes recomputed. Raises
    adp.generator_contracts.ContractError when PHASE11_RULES differs from the pinned rule set (a weakened rule fails closed)."""
    from . import generator_contracts as GC  # lazy: generator_contracts imports agentic, which imports this module
    ruleset = GC.require_phase11_rules_unweakened()
    checks = list(gate_res["checks"]) + phase11_checks(records, reg, base_records)
    res = dict(gate_res)
    res["checks"] = checks
    verdict = _verdict(checks)
    # Never less strict than the Quality Gate (defensive: the added checks cannot remove a failure).
    order = {"PASS": 0, "REVIEW": 1, "BLOCK": 2}
    res["verdict"] = verdict if order[verdict] >= order.get(gate_res["verdict"], 2) else gate_res["verdict"]
    res["reason_codes"] = sorted({c["id"] for c in checks if c["result"] == "FAILED" and c["severity"] != G.WARNING})
    res["candidate_gate"] = {"version": CANDIDATE_GATE_VERSION, "publication_contract": GC.PUBLICATION_CONTRACT_CURRENT,
                             "phase11_ruleset_sha256": ruleset, "legacy_exemption": False,
                             "quality_gate_verdict": gate_res["verdict"]}
    return res


def _run_records(run_dir):
    import os
    from .util import read_json
    d = os.path.join(run_dir, "updates")
    out = []
    if not os.path.isdir(d):
        return out
    for fn in sorted(os.listdir(d)):
        p = os.path.join(d, fn)
        if fn.endswith(".json") and os.path.isfile(p) and not os.path.islink(p):
            try:
                rec = read_json(p)
            except (OSError, ValueError):
                continue  # the Quality Gate already reports an unreadable record as BLOCK (schema.record)
            if isinstance(rec, dict):
                out.append(rec)
    return out


def run_candidate_gate(run_dir, reg, config=None, published=None, open_prs=None, now=None, base_records=None):
    """adp.gate.run_gate over run_dir, then the Phase 1.1 checks over the same stored records."""
    gate_res = G.run_gate(run_dir, reg, config, published, open_prs, now)
    return apply_phase11(gate_res, _run_records(run_dir), reg, base_records)
