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
    """ELIGIBLE and either publication permission GRANTED or an enabled collection-first source that the PUBLISH gate allows
    (COLLECTABLE_PERMISSION_UNCONFIRMED, never recorded as GRANTED). New processing needs the source enabled; the Publication Gate
    (adp.publish_check._approved_source_ids) applies the same rule to already published records without the enabled requirement."""
    from . import permission_gate as PG
    return {s["source_id"] for s in reg.sources()
            if s.get("eligibility_status") == "ELIGIBLE"
            and ((s.get("publication_permission") or {}).get("state") == "GRANTED"
                 or (isinstance(s.get("classification"), dict) and bool(PG.evaluate(s, PG.STAGE_PUBLISH))))}


def _verdict(checks):
    failed = [c for c in checks if c["result"] == "FAILED" and c["severity"] != G.WARNING]
    if any(c["severity"] == G.BLOCK for c in failed):
        return "BLOCK"
    return "REVIEW" if failed else "PASS"


PROMPT_CHECK = "candidate.prompt_version"
CONTRACT_CHECK = "candidate.prompt_contract"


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


def prompt_contract_problem(rec, strict=False):
    """BLOCK reason when an agent-analyzed candidate does not carry the generation stamp of the CURRENT prompt contract, else None.
    The stamp (source_metadata.analysis.prompt_contract: generation, instructions_sha256, run_prompt_sha256, output_schema_sha256) is written
    by adp.agentic.ingest and by adp.revision_contract. It is compared with adp.generator_contracts.current_prompt_contract(), which itself
    hashes the instruction text, the run prompt and the output schema on disk. A record stamped with LEGACY v3-s or v3-t is compatible when only the run prompt hash differs; one stamped with another older
    generation (for example prompt-contract-v3), a stamp with edited hashes, or no stamp is refused, so an output produced under another instruction text cannot
    pass as current. The wire identifier is checked separately by candidate.prompt_version."""
    a = ((rec.get("source_metadata") or {}).get("analysis") or {})
    if a.get("origin") != "AGENT_INFERENCE" and not rec.get("model_claim") and "rules_prompt_version" not in a and "prompt_version" not in a:
        return None
    from . import generator_contracts as GC  # lazy: generator_contracts imports agentic, which imports this module
    try:
        cur = GC.current_prompt_contract() if strict else GC.verification_entry()
    except GC.ContractError as e:
        return "the current prompt contract cannot be established (%s)" % e.code
    return GC.stamp_problem(a.get("prompt_contract"), cur, accept_legacy=not strict)


def scope_findings(rec, reg):
    """SOURCE_SCOPE_VIOLATION from the registry alone: an evidence path that is not a safe repository path, or that lies outside the exact
    use scope (final_eligibility.use_scope_paths) of its source. Package path prefixes are enforced when the file is fetched
    (adp.pinning.allowed_path raises PinError); this check makes the registry scope hold again on the stored record."""
    from . import pinning as PIN
    out = []
    for e in rec.get("evidence_references") or []:
        path, sid = e.get("path"), e.get("source_id")
        if (path or e.get("source_commit_sha")) and not (sid and reg.has(sid)):
            # TDC CR-5: a repository reference must name a registered source, or no registry scope would apply to it
            out.append(Q._p11("SOURCE_SCOPE_VIOLATION", e.get("ref_id", "?"), "repository reference without a registered source_id"))
            continue
        if sid and reg.has(sid) and PIN.source_pins(reg.get(sid)) is not None and not path:
            out.append(Q._p11("SOURCE_SCOPE_VIOLATION", e.get("ref_id", "?"), "reference to the pinned source %s has no path" % sid))
            continue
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
                continue
            pins = PIN.source_pins(reg.get(sid))
            if pins is not None:  # a pinned source: the exact (path, commit, blob) of the reference must be a pin
                pin = pins.get((path, e.get("source_commit_sha")))
                if pin is None or pin["blob_sha"] != e.get("blob_sha") or e.get("source_content_sha256") != pin["content_sha256"]:
                    out.append(Q._p11("SOURCE_SCOPE_VIOLATION", e.get("ref_id", "?"),
                                      "%s at %s is not a pinned file of source %s" % (path, str(e.get("source_commit_sha"))[:8], sid)))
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
        why = prompt_contract_problem(rec)
        out.append({"id": CONTRACT_CHECK, "severity": G.BLOCK, "result": "FAILED" if why else "PASSED", "update_id": uid, "detail": why or ""})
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


def run_candidate_gate(run_dir, reg, config=None, published=None, open_prs=None, now=None, base_records=None, quality_gate=None):
    """adp.gate.run_gate over run_dir, then the Phase 1.1 checks over the same stored records.
    quality_gate: None (adp.gate.run_gate) or a function with the same signature that runs run_gate first and may only add the scoped waivers
    of an approved scope declaration. Only a package entry point passes one (through adp.cli, lazily); no shared module chooses it."""
    from . import delivery as D
    gate_res = (quality_gate or G.run_gate)(run_dir, reg, config, published, open_prs, now)
    records = _run_records(run_dir)
    # The result is bound to the records it judged (adp.delivery.bind_gate_result); adp.delivery.deliver refuses an unbound result.
    return D.bind_gate_result(apply_phase11(gate_res, records, reg, base_records), records)
