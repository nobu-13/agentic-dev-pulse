#!/usr/bin/env python3
"""Phase 1.1 Crew handoff generator (crew readiness WP4): one entry point that regenerates every generated handoff output.

Inputs
  repo data      data/site-data/updates (approved), docs/ops/phase-1.1-revision-candidates, docs/ops/phase-1.1-semantic
  private inputs the pinned audit bundle (nobu-13/agentic-dev-pulse-private @ 970d2a3...), read from --audit-root and never copied into the
                 repository. Its sha256 values are checked first. Only derived values (sizes, hashes, finding IDs) are written.
Outputs (all under the repository, all byte-reproducible)
  docs/handoff/phase-1.1-crew/claim-work-packages/*.json, index.json, open-findings.json, audit-line-digests.json (salted digests only)
  docs/handoff/phase-1.1-crew/deterministic-classification.json, japanese-register-targets.json, semantic-regeneration-targets.json
  docs/ops/phase-1.1-wp0-input-manifest.json
  docs/handoff/phase-1.1-crew/provenance.json   inputs, input hashes, method, script hashes, output hashes, finding and claim ID maps, rationale
Method
  1. Independent claim packages (the 392 claims adp.reanalysis_triage sends to NEEDS_INDEPENDENT) and the first index, open-findings and
     targets files are rebuilt from the candidates, revisions, approved records and finding-status.json.
  2. scripts/phase1_1_crew_reclassify.py (adp.crew_classification) reclassifies the 194 deterministic fixes and writes the final files.
  3. The WP0 input manifest is derived from the private inputs (scripts/phase1_1_wp0_manifest.py).
Not generated (hand-authored, only hash-pinned in provenance.json): the Markdown plans and source-coverage-manifest.json.
Usage
  python3 scripts/phase1_1_crew_handoff.py --check [--audit-root DIR]   regenerate into a temp tree, compare byte for byte, verify provenance
  python3 scripts/phase1_1_crew_handoff.py --write [--audit-root DIR]   rewrite the outputs and provenance.json
  python3 scripts/phase1_1_crew_handoff.py --verify-committed           no private inputs: committed outputs against provenance.json
"""
import argparse
import contextlib
import glob
import hashlib
import io
import json
import os
import re
import shutil
import sys
import tempfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]
import phase1_1_crew_reclassify as RC  # noqa: E402
import phase1_1_wp0_manifest as WP0  # noqa: E402
from adp import crew_classification as CC  # noqa: E402
from adp import reanalysis_triage as TR  # noqa: E402

DEFAULT_AUDIT_ROOT = WP0.DEFAULT_INPUTS
DEFAULT_AUDIT_ROOT_NOTE = "sibling directory audit-input of the repository checkout (not committed)"
DIGEST_REL = "docs/handoff/phase-1.1-crew/audit-line-digests.json"
DIGEST_SALT = "adp-phase1.1-audit-line-digest-v1"
DIGEST_MIN_LEN = 80
PRIVATE_REPO = WP0.PRIVATE_REPO
PRIVATE_COMMIT = WP0.PRIVATE_COMMIT
PINNED_INPUTS = {
    "audits/phase-1.1/FINAL_REPORT_JA.md": "32e5b3bd29ff4967faad9c98e2cee0e6db26dfc36f4f6bb767d79802d748b01b",
    "audits/phase-1.1/adp-en-audit-2026-12-12.md": "97c017d8ce7eb31899f222ad1e5e1437640e5c801ffe47c7067e23d25834167d",
}
HAND_REL = "docs/handoff/phase-1.1-crew"
MANIFEST_REL = "docs/ops/phase-1.1-wp0-input-manifest.json"
PROVENANCE_REL = HAND_REL + "/provenance.json"
GENERATED = ("claim-work-packages/*.json", "audit-line-digests.json", "deterministic-classification.json", "japanese-register-targets.json", "semantic-regeneration-targets.json")
AUTHORED = ("analytics-verification-plan.md", "browser-acceptance-plan.md", "crew-execution-prompt.md", "human-decision-package.md",
            "independent-review-plan.md", "phase2-integration-handoff.md", "revision-generation-contract.md", "source-coverage-manifest.json")
REPO_INPUT_GLOBS = ("data/site-data/updates/*.json", "docs/ops/phase-1.1-revision-candidates/*/record.candidate.json",
                    "docs/ops/phase-1.1-revision-candidates/*/revision.json", "docs/ops/phase-1.1-semantic/claim-structures.json",
                    "docs/ops/phase-1.1-semantic/finding-status.json")
SCRIPTS = ("scripts/phase1_1_crew_handoff.py", "scripts/phase1_1_crew_reclassify.py", "scripts/phase1_1_wp0_manifest.py",
           "scripts/phase1_1_audit_parse.py", "src/adp/crew_classification.py", "src/adp/reanalysis_triage.py")
BASELINE_TREE_COMMIT = "b45371c9d67fc2846416d7d0fa87b7e9135f8fc4"
OPEN = ("NEEDS_INDEPENDENT", "HANDED_OFF_KIRO_CREW", "DEFERRED")
FULL_CODES = ("NEW_CLAIM", "KIND_CHANGED", "SCOPE_CHANGED", "OFFICIAL_SOURCE_NOT_CONFIRMABLE")

PROBLEM_TEXT = {
    "NEW_CLAIM": "Claim does not exist in the approved record; derive it from the pinned source or reject it.",
    "KIND_CHANGED": "The claim kind (FACT, INFERENCE, UNKNOWN) differs from the approved record; decide the kind from the evidence.",
    "SCOPE_CHANGED": "The claim scope differs from the approved record.",
    "EVIDENCE_REFS_CHANGED": "Evidence references differ from the approved record; check that they still support the claim.",
    "OFFICIAL_SOURCE_NOT_CONFIRMABLE": "The statement could not be matched to an enabled source line in the earlier pass.",
    "EN_TEXT_EDITED": "English text of the claim differs from the approved record; check whether the edited statement is supported by the pinned source lines.",
    "EN_TEXT_APPENDED": "Text was added to the approved English claim; check each added statement against the pinned source lines.",
}
SCOPE_TEXT = {
    "FULL_REANALYSIS": "Independent analysis of the whole claim from the pinned source.",
    "FOCUSED_RECHECK": "Independent check of only the edited or appended statements against the pinned lines; reanalyze the whole claim only if the check fails.",
    "EVIDENCE_RECHECK": "Independent check that each evidence reference supports its claim; no text reanalysis unless a reference fails.",
}
ACCEPTANCE = [
    "Every FACT sentence has an evidence reference that supports it at the pinned commit (line and quote hash reproducible).",
    "INFERENCE claims state their basis in both languages; UNKNOWN claims state why it cannot be determined from enabled sources.",
    "Japanese and English carry the same meaning including negation and conditions; Japanese uses the polite form (desu/masu), written by hand per claim.",
    "Condition words, scope and certainty are not stronger than the source.",
    "The Quality Gate and Quality rules pass unchanged for the regenerated record.",
]
PROHIBITIONS = [
    "Do not treat the current candidate text, the triage reasons or any earlier note as true; they are the subject of review.",
    "Do not use or copy any audit original text; use derived IDs and your own wording.",
    "Use only enabled sources (CHANGELOG at the pinned commit). Release notes, README, implementation files, official docs and Issue/PR are not enabled; if the claim needs one, report SOURCE_DECISION_NEEDED.",
    "No bulk replace or mechanical conversion of Japanese register or sentences.",
    "Do not edit approved records, hash-pinned directories, sources.json, the Quality Gate or tests.",
    "Do not set approval state; every output stays CANDIDATE_UNAPPROVED.",
]
USABLE = ["aidlc-git-files: CHANGELOG.md at the pinned commit (ELIGIBLE)", "tag/commit metadata for date and status"]
OPEN_FINDINGS_NOTE = ("Findings listed with claim_id appear in claim packages too. A-019 is DEFERRED to the site rendering work and is not a Crew item. "
                      "Problem statements are the project own wording; no audit text.")
# Free-text scope of the findings that have no single claim (project wording, from the WP11 handoff).
FINDING_SCOPE = {
    "A-016": "Claims in v2.7.0, v2.8.0, v2.8.1 whose text spans lines outside the declared CHANGELOG range.",
    "A-017": "Safety-weakening changes in v2.11.5, v2.11.0 and v1.0.0 that no claim states yet.",
    "B-004": "v0.1.8 summary wording is in scope; README and release note caveats need a source decision.",
    "A-013": "Japanese register across all 27 candidates; count of plain-form sentences is in finding-status.json metrics.",
    "A-014": "Broken sentences in aidlc-tag-v2.1.7 and aidlc-tag-v2.6.18.",
    "A-015": "Glossary definitions for v2.1.2, v2.2.0, v2.11.3 must come from the pinned tree.",
    "A-018": "Headline and summary conditions in v2.11.4, aidlc-tag-v2.1.1 and v0.1.7.",
    "A-020": "AWS impact class against body text in v0.1.7, v0.1.8, v2.9.0, v2.11.5.",
    "A-021": "INFERENCE claims without a Japanese basis (8 listed in finding-status.json metrics).",
    "B-005": "Quick summary bullets of v2.11.2.",
    "B-006": "Scope sentences of v2.8.0 security-considerations-1 and v2.7.0 unknowns-3.",
    "B-007": "Repeated attribution phrase in v2.11.3 and on the site.",
    "B-008": "Claims in v2.12.0 where advice may be labelled FACT.",
    "B-009": "Glossary additions: recorded human decision, no Crew action beyond listing.",
}


def sha256_file(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def lines_digest(paths):
    """One digest over 'relative path, sha256' lines, so a set of input files is pinned by a single value."""
    h = hashlib.sha256()
    for p in sorted(paths):
        h.update(("%s %s\n" % (Path(p).relative_to(ROOT).as_posix(), sha256_file(p))).encode("utf-8"))
    return h.hexdigest()


def write_json(path, doc, sort=True):
    RC.dump(path, doc, sort=sort)


# ---- stage 1: independent packages and the first index, open findings and targets files -----------------------------------------------------
def build_independent(uid, cid, reasons, cand, version, findings):
    claim = next(c for c in cand["claims"] if c["claim_id"] == cid)
    refs_by_id = {r["ref_id"]: r for r in cand["evidence_references"]}
    mine = [f for f in findings if f["update_id"] == uid and f["claim_id"] == cid]
    open_rows = [f for f in mine if f["status"] in OPEN]
    problem = [{"code": r, "description": PROBLEM_TEXT[r]} for r in reasons]
    problem += [{"code": "OPEN_FINDING", "description": "Finding %s (severity %s) is open on this claim; see finding-status.json for its status." % (f["finding_id"], f["severity"])}
                for f in open_rows]
    if open_rows or any(r in FULL_CODES for r in reasons):
        scope = "FULL_REANALYSIS"
    elif reasons == ["EVIDENCE_REFS_CHANGED"]:
        scope = "EVIDENCE_RECHECK"
    else:
        scope = "FOCUSED_RECHECK"
    commits = sorted({r["source_commit_sha"] for r in cand["evidence_references"] if r.get("source_commit_sha")})
    return {"claim_id": cid, "update_id": uid, "version": version, "finding_ids": sorted(f["finding_id"] for f in open_rows), "problem": problem,
            "reanalysis_scope": scope, "reanalysis_scope_description": SCOPE_TEXT[scope], "acceptance_conditions": ACCEPTANCE, "prohibitions": PROHIBITIONS,
            "usable_sources": USABLE, "source_commit": {"pinned": commits, "tag_commit": commits},
            "evidence_refs": [{k: refs_by_id[r][k] for k in RC.REF_KEYS if k in refs_by_id[r]} for r in claim["evidence_refs"] if r in refs_by_id],
            "current_candidate": {"claim_sha256": hashlib.sha256(json.dumps(claim, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest(),
                                  "kind": claim["kind"], "path": "docs/ops/phase-1.1-revision-candidates/%s/record.candidate.json" % uid,
                                  "status": "UNDER_REVIEW_NOT_TRUTH", "text": claim["text"]}}


def stage1(hand):
    pkg_dir = hand / "claim-work-packages"
    pkg_dir.mkdir(parents=True, exist_ok=True)
    checks = RC.semantic_checks()
    status_doc, frows = RC.finding_rows()
    files, per_update, scope_total, pkg_keys = [], {}, Counter(), set()
    for f in sorted(glob.glob(str(RC.CAND / "*" / "revision.json"))):
        rev = RC.load(f)
        uid = rev["update_id"]
        cand = RC.load(Path(f).parent / "record.candidate.json")
        tri = TR.triage_revision(rev, checks.get(uid))
        pk = [build_independent(uid, cid, reasons, cand, cand["version"], frows) for cid, reasons in sorted(tri["independent"].items())]
        write_json(pkg_dir / ("%s.json" % uid), {"schema": "adp-crew-claim-work-packages/1", "update_id": uid, "version": cand["version"], "packages": pk})
        sc = Counter(p["reanalysis_scope"] for p in pk)
        scope_total.update(sc)
        per_update[uid] = {"version": cand["version"], "pinned": pk[0]["source_commit"]["pinned"], "n": len(pk), "det": len(tri["deterministic"]), "scope": sc}
        pkg_keys.update((uid, p["claim_id"]) for p in pk)
        files.append({"update_id": uid, "version": cand["version"], "file": "claim-work-packages/%s.json" % uid, "packages": len(pk),
                      "approved_record_sha256": sha256_file(ROOT / "data" / "site-data" / "updates" / ("%s.json" % uid)),
                      "candidate_sha256": sha256_file(RC.CAND / uid / "record.candidate.json")})
    scopes = {k: scope_total.get(k, 0) for k in ("FULL_REANALYSIS", "FOCUSED_RECHECK", "EVIDENCE_RECHECK")}
    write_json(pkg_dir / "index.json", {"schema": "adp-crew-claim-work-packages-index/1", "total_claim_packages": sum(scopes.values()), "scope_counts": scopes,
                                        "files": files, "deterministic_not_packaged": {}, "narrowing_rule": ""}, sort=False)
    rows = [{"finding_id": f["finding_id"], "severity": f["severity"], "status": f["status"], "update_id": f.get("update_id"), "claim_id": f.get("claim_id"),
             "needs_source_decision": f["status"] == "HANDED_OFF_KIRO_CREW", "also_listed_as_claim_package": (f.get("update_id"), f.get("claim_id")) in pkg_keys,
             "scope": FINDING_SCOPE.get(f["finding_id"])} for f in frows if f["status"] in OPEN]
    write_json(pkg_dir / "open-findings.json", {"schema": "adp-crew-finding-work-packages/1", "severity_rule": status_doc["severity_rule"], "findings": rows,
                                                "note": OPEN_FINDINGS_NOTE}, sort=False)
    det = sum(v["det"] for v in per_update.values())
    write_json(hand / "semantic-regeneration-targets.json", {
        "schema": "adp-crew-semantic-regeneration-targets/1", "baseline_tree_commit": BASELINE_TREE_COMMIT, "candidate_state": "CANDIDATE_UNAPPROVED",
        "candidates_origin": "hand-edited (r6/r7 limited edits and D-001 fixes); not output of an Agent run",
        "totals": {"updates": len(files), "claims_needing_independent_analysis": sum(scopes.values()), "claims_deterministic": det, "scope": scopes},
        "targets": [{"update_id": u, "version": v["version"], "source_commit_pinned": v["pinned"], "independent_claims": v["n"], "deterministic_claims": v["det"],
                     "by_scope": dict(v["scope"])} for u, v in per_update.items()],
        "open_findings_file": "claim-work-packages/open-findings.json"}, sort=False)


# ---- stage 2: reclassification (scripts/phase1_1_crew_reclassify.py) and the WP0 manifest -------------------------------------------------
def generate(out_root, audit_root):
    """Writes every generated output below out_root (same relative layout as the repository). Returns nothing."""
    hand = out_root / HAND_REL
    stage1(hand)
    saved = (RC.HAND, RC.PKG)
    RC.HAND, RC.PKG = hand, hand / "claim-work-packages"
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            if RC.main([]) != 0:
                raise SystemExit("reclassification failed")
    finally:
        RC.HAND, RC.PKG = saved
    manifest = WP0.build(audit_root)
    if not all(a["ids_complete"] for a in manifest["audits"].values()):
        raise SystemExit("incomplete audit ID range")
    write_json(hand / "audit-line-digests.json", audit_line_digests(audit_root))
    mp = out_root / MANIFEST_REL
    mp.parent.mkdir(parents=True, exist_ok=True)
    mp.write_text(json.dumps(manifest, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


# TDC WP8: the salted digests above use a public, fixed salt, so anyone holding a candidate line can test whether it was in a private audit.
# No new public digest is written: --write refuses a digest file that differs from the committed (frozen) one, and new digests go to a private
# location as HMAC-SHA256 with a secret key (--private-digests). See docs/ops/phase-1.1-tdc/audit-digest-management.md.
HMAC_KEY_ENV = "ADP_AUDIT_DIGEST_KEY"
FROZEN_DIGEST_SHA256 = "663c7714b375f8ce7157b947ff9fb64ea36689497fe93e2320a70a63b5078255"  # sha256 of the committed (frozen) public digest file; tests and --write compare with it
HMAC_MIN_KEY_BYTES = 32


def hmac_line_digest(line, key):
    import hmac
    return hmac.new(key, line.strip().encode("utf-8"), hashlib.sha256).hexdigest()


def private_hmac_digests(audit_root, key, key_id):
    """HMAC-SHA256 digests of the pinned audit lines. Never written into the repository; the key never leaves the private environment."""
    if not isinstance(key, bytes) or len(key) < HMAC_MIN_KEY_BYTES:
        raise SystemExit("an HMAC key of at least %d bytes is required (environment %s)" % (HMAC_MIN_KEY_BYTES, HMAC_KEY_ENV))
    out = {}
    for rel in PINNED_INPUTS:
        lines = [x.strip() for x in (Path(audit_root) / rel).read_text(encoding="utf-8").splitlines() if len(x.strip()) >= DIGEST_MIN_LEN]
        out[rel] = sorted({hmac_line_digest(x, key) for x in lines})
    return {"schema": "adp-audit-line-hmac/1", "algorithm": "HMAC-SHA256", "key_id": key_id, "min_line_chars": DIGEST_MIN_LEN, "files": out,
            "audit_inputs_sha256": {rel: hashlib.sha256((Path(audit_root) / rel).read_bytes()).hexdigest() for rel in PINNED_INPUTS}}


def frozen_digest_problem(generated_root):
    """None when the generated public digest file equals the committed one (frozen); else why it may not be written."""
    new, old = generated_root / DIGEST_REL, ROOT / DIGEST_REL
    if not old.is_file():
        return "no committed %s: new public digests are not published (use --private-digests)" % DIGEST_REL
    if hashlib.sha256(old.read_bytes()).hexdigest() != FROZEN_DIGEST_SHA256:
        return "the committed %s differs from the frozen sha256: it was edited (no new public digests)" % DIGEST_REL
    if not new.is_file() or new.read_bytes() != old.read_bytes():
        return "%s would change: new public digests are not published (use --private-digests)" % DIGEST_REL
    return None


def line_digest(line):
    return hashlib.sha256((DIGEST_SALT + "\n" + line.strip()).encode("utf-8")).hexdigest()


def audit_line_digests(audit_root):
    """Salted sha256 of every audit line of DIGEST_MIN_LEN characters or more. Digests only: the line text cannot be recovered, so CI can scan
    the repository for copied audit lines without the private bundle."""
    out = {}
    for rel in PINNED_INPUTS:
        lines = [x.strip() for x in (Path(audit_root) / rel).read_text(encoding="utf-8").splitlines() if len(x.strip()) >= DIGEST_MIN_LEN]
        out[rel] = sorted({line_digest(x) for x in lines})
    return {"schema": "adp-audit-line-digests/1", "salt": DIGEST_SALT, "min_line_chars": DIGEST_MIN_LEN,
            "scope": "Salted sha256 of audit lines (digests only, no audit text). Used by tests to detect copied audit lines without private access.",
            "files": out}


def check_inputs(audit_root):
    """Returns a list of problems (empty when both pinned audit files are present and match their sha256)."""
    bad = []
    for rel, want in PINNED_INPUTS.items():
        p = Path(audit_root) / rel
        if not p.is_file():
            bad.append("missing %s" % rel)
        elif sha256_file(p) != want:
            bad.append("sha256 mismatch %s" % rel)
    return bad


def generated_files(root):
    out = [Path(p) for g in GENERATED for p in glob.glob(str(root / HAND_REL / g))]
    out.append(root / MANIFEST_REL)
    return sorted(out)


# ---- provenance -----------------------------------------------------------------------------------------------------------------------------
def build_provenance(root, audit_root):
    hand = root / HAND_REL
    manifest = RC.load(root / MANIFEST_REL)
    outputs = {p.relative_to(root).as_posix(): sha256_file(p) for p in generated_files(root)}
    authored = {"%s/%s" % (HAND_REL, n): sha256_file(ROOT / HAND_REL / n) for n in AUTHORED}
    ids = {"JA": set(manifest["audits"]["JA"]["ids"]), "EN": set(manifest["audits"]["EN"]["ids"])}
    for k, v in manifest["session_finding_ids"].items():
        ids["session-" + k] = set(v["ids"])
    report = (Path(audit_root) / "final-acceptance" / "session-a" / "FINAL_ACCEPTANCE_JA.md").read_text(encoding="utf-8")
    ids["session-A-report"] = set(re.findall(r"(?<![A-Za-z0-9])A-\d{3}(?!\d)", report))
    status_doc, frows = RC.finding_rows()
    pk = {}
    for e in RC.load(hand / "claim-work-packages" / "index.json")["files"]:
        for p in RC.load(hand / e["file"].replace("claim-work-packages/", "claim-work-packages/"))["packages"]:
            pk[(p["update_id"], p["claim_id"])] = (e["file"], p["reanalysis_scope"])
    fmap = {}
    for f in sorted(frows, key=lambda r: r["finding_id"]):
        groups = sorted(g for g, s in ids.items() if f["finding_id"] in s)
        loc = pk.get((f.get("update_id"), f.get("claim_id")))
        fmap[f["finding_id"]] = {"severity": f["severity"], "status": f["status"], "update_id": f.get("update_id"), "claim_id": f.get("claim_id"),
                                 "found_in_private_inputs": groups, "claim_package": None if loc is None else {"file": hand_rel(loc[0]), "scope": loc[1]}}
    cmap = {}
    det = RC.load(hand / "deterministic-classification.json")
    for (u, c), (_f, scope) in sorted(pk.items()):
        cmap.setdefault(u, {})[c] = scope
    for it in det["items"]:
        if it["class"] == CC.STYLE_SAMPLE:
            cmap.setdefault(it["update_id"], {})[it["claim_id"]] = "STYLE_SAMPLE_20PCT" + (" (sampled)" if it["sampled"] else "")
    cmap = {u: dict(sorted(v.items())) for u, v in sorted(cmap.items())}
    inputs = {}
    for g in REPO_INPUT_GLOBS:
        fs = glob.glob(str(ROOT / g))
        inputs[g] = {"files": len(fs), "digest_sha256": lines_digest(fs)}
    return {
        "schema": "adp-crew-handoff-provenance/1",
        "scope": "Reproducibility record for the generated Crew handoff files. Derived values only: hashes, IDs and counts. No audit text.",
        "private_inputs": {"repo": PRIVATE_REPO, "commit": PRIVATE_COMMIT, "default_location": DEFAULT_AUDIT_ROOT_NOTE,
                           "refetch": "gh api -H 'Accept: application/vnd.github.raw' 'repos/%s/contents/<path>?ref=%s' (REST raw contents)" % (PRIVATE_REPO, PRIVATE_COMMIT),
                           "pinned_files": [{"path": p, "sha256": h, "size_bytes": manifest["audits"][l]["size_bytes"]} for (p, h), l in zip(PINNED_INPUTS.items(), ("JA", "EN"))],
                           "full_input_manifest": {"path": MANIFEST_REL, "sha256": outputs[MANIFEST_REL],
                                                   "covers": "both audits plus %d final-acceptance files (size, sha256, git blob sha)" % manifest["final_acceptance"]["file_count"]},
                           "audit_originals_in_repository": False},
        "repository_inputs": inputs,
        "generation_method": [
            "scripts/phase1_1_crew_handoff.py --write: verifies the pinned input sha256 values, then regenerates every file listed under outputs.",
            "Stage 1: triage (adp.reanalysis_triage) of each revision selects the independent claims; packages are built from the candidate record, revision.json, "
            "the approved record digest and finding-status.json (scope rule in index.json narrowing_rule).",
            "Stage 2: scripts/phase1_1_crew_reclassify.py (adp.crew_classification) reclassifies the 194 deterministic fixes and writes the final package, index, "
            "open-findings, classification, register and target files.",
            "Stage 3: scripts/phase1_1_wp0_manifest.py derives the input manifest from the private inputs.",
            "Verification: --check regenerates into a temporary tree and compares bytes; --verify-committed needs no private input."],
        "scripts": {p: sha256_file(ROOT / p) for p in SCRIPTS},
        "outputs": outputs,
        "authored_not_generated": authored,
        "classification_rationale": {
            "triage": "adp.reanalysis_triage: a claim is independent when the change list shows a new claim, a changed kind, scope or evidence, an edited English text, "
                      "or a semantic item whose official check is not confirmable. Otherwise it is deterministic.",
            "scope_rule": RC.load(hand / "claim-work-packages" / "index.json")["narrowing_rule"],
            "deterministic_rule": det["rule"], "deterministic_rule_summary": det["rule_summary"], "sample": det["sample"], "counts": det["counts"]},
        "finding_id_map": fmap,
        "claim_id_map": cmap}


def hand_rel(f):
    return "%s/%s" % (HAND_REL, f)


def provenance_problems(root):
    """Compare committed outputs, scripts and authored files with provenance.json. No private input needed."""
    prov = RC.load(root / PROVENANCE_REL)
    bad = []
    for section in ("outputs", "authored_not_generated", "scripts"):
        for rel, want in prov[section].items():
            p = root / rel
            if not p.is_file():
                bad.append("missing %s" % rel)
            elif sha256_file(p) != want:
                bad.append("hash differs %s" % rel)
    listed = set(prov["outputs"])
    for p in generated_files(root):
        if p.relative_to(root).as_posix() not in listed:
            bad.append("not in provenance %s" % p.relative_to(root).as_posix())
    for g, want in prov["repository_inputs"].items():
        if lines_digest(glob.glob(str(root / g))) != want["digest_sha256"]:
            bad.append("repository input changed %s" % g)
    return bad


def main(argv=None):
    ap = argparse.ArgumentParser()
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--verify-committed", action="store_true")
    mode.add_argument("--private-digests", metavar="FILE", help="write HMAC digests of the audit lines to FILE outside the repository (key in %s)" % HMAC_KEY_ENV)
    ap.add_argument("--audit-root", default=DEFAULT_AUDIT_ROOT)
    ap.add_argument("--key-id", default="unnamed", help="label of the HMAC key (not the key) recorded in the private digest file")
    a = ap.parse_args(argv)
    if a.private_digests:
        dst = Path(a.private_digests).resolve()
        if dst == ROOT or ROOT in dst.parents:
            print("refused: --private-digests must be outside the repository", file=sys.stderr)
            return 2
        bad = check_inputs(a.audit_root)
        if bad:
            print("private inputs not usable: " + "; ".join(bad), file=sys.stderr)
            return 2
        key = os.environ.get(HMAC_KEY_ENV, "").encode("utf-8")
        doc = private_hmac_digests(a.audit_root, key, a.key_id)
        dst.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(str(dst), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)  # owner only
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(json.dumps(doc, indent=1, sort_keys=True) + "\n")
        os.chmod(str(dst), 0o600)
        print("wrote private HMAC digests to %s" % dst)
        return 0
    if a.verify_committed:
        bad = provenance_problems(ROOT)
        print("\n".join(bad) if bad else "committed outputs match provenance.json")
        return 1 if bad else 0
    bad = check_inputs(a.audit_root)
    if bad:
        print("private inputs not usable: " + "; ".join(bad), file=sys.stderr)
        return 2
    tmp = Path(tempfile.mkdtemp(prefix="adp-handoff-"))
    try:
        generate(tmp, a.audit_root)
        if a.write:
            why = frozen_digest_problem(tmp)
            if why:
                print("refused: " + why, file=sys.stderr)
                return 3
            for p in generated_files(tmp):
                dst = ROOT / p.relative_to(tmp)
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(p, dst)
            write_json(ROOT / PROVENANCE_REL, build_provenance(ROOT, a.audit_root))
            print("wrote %d generated files and %s" % (len(generated_files(tmp)), PROVENANCE_REL))
            return 0
        diffs = []
        for p in generated_files(tmp):
            c = ROOT / p.relative_to(tmp)
            if not c.is_file() or c.read_bytes() != p.read_bytes():
                diffs.append(p.relative_to(tmp).as_posix())
        extra = {x.relative_to(ROOT).as_posix() for x in generated_files(ROOT)} - {x.relative_to(tmp).as_posix() for x in generated_files(tmp)}
        diffs += ["not generated: %s" % e for e in sorted(extra)]
        if not diffs:
            # provenance must also be what a write would produce from the regenerated tree
            fresh = json.dumps(build_provenance(tmp, a.audit_root), indent=1, sort_keys=True, ensure_ascii=False) + "\n"
            if fresh != (ROOT / PROVENANCE_REL).read_text(encoding="utf-8"):
                diffs.append(PROVENANCE_REL)
        print("byte-identical regeneration of %d files" % len(generated_files(tmp)) if not diffs else "DIFFERENCES:\n" + "\n".join(diffs))
        return 1 if diffs else 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
