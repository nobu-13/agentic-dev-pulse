#!/usr/bin/env python3
"""AI-DLC publication candidate, revision r2 (Phase 1, technical evidence audit follow-up).

Reads the r1 candidate under docs/evidence/phase-1/technical-evidence-audit/aidlc-candidate/ (read only, never written) and the pinned
upstream files, applies the text edits in scripts/candidate_r2_data.py, and writes NEW files only:
  docs/evidence/phase-1/technical-evidence-audit-r2/   (candidate, semantic verification, verbatim check, hashes, validation, gate run)
Deterministic: the same inputs give the same bytes. The optional --gate-run step calls the existing analyze-prepare / analyze-ingest
mechanism (GitHub REST GET through `gh api`) and writes run artifacts that carry a timestamp; it is therefore a separate step.

Usage: python3 scripts/phase1_candidate_r2.py --cache <dir outside the repository> [--offline] [--gate-run <work dir outside the repository>]
AI verification is not human fact checking. Nothing here sets HUMAN_APPROVED, creates data/site-data/ or publishes anything.
"""
import argparse
import copy
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import phase1_technical_audit as P1  # noqa: E402  (also puts src/ on sys.path)
import audit_docs as AD  # noqa: E402
import candidate_r2_data as D  # noqa: E402
from adp import analysis as AN  # noqa: E402
from adp import publish_check as PC  # noqa: E402
from adp import quality as Q  # noqa: E402
from adp.registry import Registry  # noqa: E402

ROOT = P1.ROOT
R1_EV = P1.OUT_EV
R1_CAND = P1.CAND
OUT_EV = os.path.join(ROOT, "docs", "evidence", "phase-1", "technical-evidence-audit-r2")
OUT_DOC = os.path.join(ROOT, "docs", "design", "phase-1", "technical-evidence-audit-r2")
CAND = os.path.join(OUT_EV, "aidlc-candidate-r2")
REV = "adp-technical-evidence-audit/r2"
VERSIONS = P1.VERSIONS
uid = P1.uid


def run_length_in(a, b):
    """Length of the longest substring of a that also occurs in b (exact, case sensitive)."""
    best = 0
    for i in range(len(a)):
        while i + best + 1 <= len(a) and a[i:i + best + 1] in b:
            best += 1
    return best


def apply_edits(v, detail, out):
    rec = detail["record"]
    claims = {c["claim_id"]: c for c in rec["claims"]}
    changes = []
    for (ver, cid), e in sorted(D.EDITS.items()):
        if ver != v:
            continue
        c = claims[cid]
        before = copy.deepcopy(c["text"])
        if e["mode"] == "full":
            new = {"en": e["en"], "ja": e["ja"]}
        else:
            new = copy.deepcopy(before)
            for lang, old, rep in e["subs"]:
                if new[lang].count(old) != 1:
                    raise SystemExit("r2 edit: %r found %d times in %s/%s" % (old[:40], new[lang].count(old), cid, lang))
                new[lang] = new[lang].replace(old, rep)
        sec = P1.section_of(cid)
        items = [it for it in out["fields"][sec] if it["text"] == before]
        if len(items) != 1:
            raise SystemExit("r2 edit: analysis item for %s not found exactly once" % cid)
        c["text"] = copy.deepcopy(new)
        items[0]["text"] = copy.deepcopy(new)
        changes.append({"claim_id": cid, "group": e["group"], "change": "TEXT_REWRITTEN" if e["group"] == "VERB" else "TEXT_CORRECTED",
                        "before": before, "after": copy.deepcopy(new)})
    an = rec["source_metadata"]["analysis"]
    an["output_sha256"] = AN.analysis_digest(rec)
    prev = an.get("candidate_revision", {})
    an["candidate_revision"] = {"revision": REV, "base": "docs/evidence/phase-1/technical-evidence-audit/aidlc-candidate (r1)",
                                "original_base": prev.get("base"), "ai_cross_check_only": True, "human_review": "NOT_DONE",
                                "changed_claims_r1": prev.get("changed_claims", []), "changed_claims": [c["claim_id"] for c in changes]}
    detail["labels"]["analysis"] = copy.deepcopy(an)
    detail["labels"]["candidate_not_published"] = True
    assert rec["review_status"] != "HUMAN_APPROVED" and "human_review" not in detail
    return changes


def reviewed_set(r1_audit):
    depth = {(v, r["claim_id"]): r["verification_depth"] for v in VERSIONS for r in r1_audit["claims"][v]}
    token = {k for k, d in depth.items() if d == "AI_TOKEN_CHECK"}
    return token, set(D.RECHECK)


def semantic_report(r1_audit, r1_detail, r2_detail, reader, changes):
    token, recheck = reviewed_set(r1_audit)
    rows = []
    for v in VERSIONS:
        refs2 = {r["ref_id"]: r for r in r2_detail[v]["record"]["evidence_references"]}
        cl2 = {c["claim_id"]: c for c in r2_detail[v]["record"]["claims"]}
        cl1 = {c["claim_id"]: c for c in r1_detail[v]["record"]["claims"]}
        for cid in sorted(k[1] for k in token | recheck if k[0] == v):
            key = (v, cid)
            cls, issue = D.SEM_NOT_SUPPORTED.get(key, ("SUPPORTED", None))
            edited = key in D.EDITS
            blob = "\n".join(P1.ref_text(refs2[x], reader) for x in cl2[cid].get("evidence_refs", []))
            miss = sorted(t for t in P1.tokens(cl2[cid]["text"]["en"]) if t not in blob)
            rows.append({"version": v, "claim_id": cid, "kind": cl1[cid]["kind"],
                         "reviewed_as": sorted(([] if key not in token else ["AI_TOKEN_CHECK_TIER"]) + ([] if key not in recheck else ["R1_FIX_RECHECK"])),
                         "classification_checked_text": cls, "issue": issue, "note": D.SEM_NOTES.get(key),
                         "evidence_refs": cl1[cid].get("evidence_refs", []),
                         "r2_action": ("TEXT_CORRECTED" if edited else "UNCHANGED"),
                         "after_fix_ai_recheck": ("SUPPORTED" if edited else None),
                         "ungrounded_code_or_number_tokens_in_r2_text": miss})
    counts = {k: sum(1 for r in rows if r["classification_checked_text"] == k) for k in P1.CLASSES}
    tier = [r for r in rows if "AI_TOKEN_CHECK_TIER" in r["reviewed_as"]]
    return {"schema_version": "adp-semantic-verification/v1", "verification_kind": "AI_VERIFICATION", "human_fact_check": "NOT_DONE",
            "same_agent_family_as_author": True, "behavior_execution": "NOT_EXECUTED",
            "sources_used": list(P1.PERMITTED_SOURCES), "release_notes_body_used": False,
            "method": "An AI agent read each claim and every cited line at the pinned commit and compared meaning, applicability conditions, "
                      "negations, exceptions, compatibility statements and exit codes. Code spans, versions and numbers of the r2 text were also "
                      "checked mechanically against the cited lines.",
            "reviewed_claims": len(rows), "token_tier_claims": len(tier), "r1_recheck_claims": len(D.RECHECK),
            "overlap_token_tier_and_recheck": len(token & recheck),
            "counts_checked_text": counts, "counts_token_tier": {k: sum(1 for r in tier if r["classification_checked_text"] == k) for k in P1.CLASSES},
            "claims_edited_for_semantic_reasons": sorted("%s/%s" % k for k, e in D.EDITS.items() if e["group"] == "SEM"),
            "claims": rows}


def verbatim_report(r1_detail, r2_detail, reader):
    out = {"schema_version": "adp-verbatim-check/v1", "guideline_chars": 200,
           "note": "200 characters is a self-imposed guideline, not a legal safe harbor. Run = longest substring of the English claim text that also "
                   "occurs in the cited lines (cited) or in the whole CHANGELOG.md at the pinned commit (whole_file).", "versions": {}}
    for v in VERSIONS:
        refs1 = {r["ref_id"]: r for r in r1_detail[v]["record"]["evidence_references"]}
        commit = r1_detail[v]["record"]["evidence_references"][0]["source_commit_sha"]
        lines, _ = reader.read(commit, "CHANGELOG.md")
        whole = "\n".join(lines)
        rows = []
        c1 = {c["claim_id"]: c for c in r1_detail[v]["record"]["claims"]}
        for c in r2_detail[v]["record"]["claims"]:
            if c["kind"] != "FACT":
                continue
            blob = "\n".join(P1.ref_text(refs1[x], reader) for x in c.get("evidence_refs", []) if x in refs1)
            before = c1[c["claim_id"]]["text"]["en"]
            after = c["text"]["en"]
            rows.append({"claim_id": c["claim_id"], "en_chars_before": len(before), "en_chars_after": len(after),
                         "run_cited_before": run_length_in(before, blob), "run_cited_after": run_length_in(after, blob),
                         "run_whole_file_before": run_length_in(before, whole), "run_whole_file_after": run_length_in(after, whole)})
        out["versions"][v] = {"max_run_cited_after": max(r["run_cited_after"] for r in rows),
                              "max_run_whole_file_after": max(r["run_whole_file_after"] for r in rows),
                              "claims_at_or_over_200_before": sorted(r["claim_id"] for r in rows if max(r["run_cited_before"], r["run_whole_file_before"]) >= 200),
                              "claims_at_or_over_200_after": sorted(r["claim_id"] for r in rows if max(r["run_cited_after"], r["run_whole_file_after"]) >= 200),
                              "claims": rows}
    return out


PAST_EVIDENCE_COMMIT = "6ea297476d3b7aad5c40212da124b3d25450ed58"  # HEAD when r2 started: every file under docs/evidence at this commit is "past"


def write_past_evidence_manifest():
    """Blob SHA of every file under docs/evidence at PAST_EVIDENCE_COMMIT. Lets the immutability test run without git history
    (a shallow clone has no such commit). Skipped when the commit is not available, so a rerun in a shallow clone keeps the file."""
    import subprocess
    r = subprocess.run(["git", "-C", ROOT, "ls-tree", "-r", PAST_EVIDENCE_COMMIT, "--", "docs/evidence"], capture_output=True, text=True)
    if r.returncode != 0 or not r.stdout.strip():
        print("past-evidence manifest: commit %s not available, file kept as is" % PAST_EVIDENCE_COMMIT[:7])
        return
    files = {}
    for line in r.stdout.splitlines():
        meta, path = line.split("\t", 1)
        files[path] = meta.split()[2]
    P1.jwrite(os.path.join(OUT_EV, "past-evidence-manifest.json"), {
        "schema_version": "adp-past-evidence-manifest/v1", "baseline_commit": PAST_EVIDENCE_COMMIT, "file_count": len(files),
        "purpose": "git blob SHA-1 of every file under docs/evidence at the baseline commit. tests/adp/test_adp_technical_evidence_audit.py "
                   "compares the working tree with it, and with `git ls-tree` when the commit exists locally.", "files": files})


def size_report(out_files):
    res = {}
    for v in VERSIONS:
        base = P1.jload(os.path.join(P1.BASE, "size-report-v2.%s.json" % v))
        rep = Q.analysis_size(out_files[v], base["changelog_chars"])
        res[v] = {"changelog_chars": base["changelog_chars"], "guideline": rep["guideline"],
                  "en": {"body_chars": rep["languages"]["en"]["body_chars"], "ratio": rep["languages"]["en"]["ratio"],
                         "position": rep["languages"]["en"]["guideline_position"]},
                  "ja": {"body_chars": rep["languages"]["ja"]["body_chars"], "ratio": rep["languages"]["ja"]["ratio"],
                         "position": rep["languages"]["ja"]["guideline_position"]},
                  "repetition": rep["repetition"], "metric_only": True}
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", required=True)
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--gate-run", default=None, help="work directory outside the repository for analyze-prepare / analyze-ingest")
    a = ap.parse_args()
    reader = P1.Reader(a.cache, a.offline)
    reg = Registry.load()
    cfg = P1.jload(os.path.join(ROOT, "packages", "aidlc", "package.json"))

    r1_detail = {v: P1.jload(os.path.join(R1_CAND, "candidate-site-data", "updates", uid(v) + ".json")) for v in VERSIONS}
    r1_out = {v: P1.jload(os.path.join(R1_CAND, "analysis-output", uid(v) + ".json")) for v in VERSIONS}
    base_detail = {v: P1.jload(os.path.join(P1.BASE, "site-data", "updates", uid(v) + ".json")) for v in VERSIONS}
    r1_audit = P1.jload(os.path.join(R1_EV, "claim-audit.json"))
    r1_hashes = P1.jload(os.path.join(R1_EV, "candidate-hashes.json"))

    r2_detail = {v: copy.deepcopy(r1_detail[v]) for v in VERSIONS}
    r2_out = {v: copy.deepcopy(r1_out[v]) for v in VERSIONS}
    changes = {v: apply_edits(v, r2_detail[v], r2_out[v]) for v in VERSIONS}
    problems = {v: P1.validate_candidate(r2_detail[v]) for v in VERSIONS}
    for v in VERSIONS:
        if problems[v][0]:
            raise SystemExit("r2 candidate %s invalid: %s" % (v, problems[v][0][:5]))

    # semantic verification, verbatim check, reference audit, size metric
    sem = semantic_report(r1_audit, r1_detail, r2_detail, reader, changes)
    verb = verbatim_report(r1_detail, r2_detail, reader)
    for v in VERSIONS:
        if verb["versions"][v]["claims_at_or_over_200_after"]:
            raise SystemExit("verbatim run of 200 characters or more remains in %s: %s" % (v, verb["versions"][v]["claims_at_or_over_200_after"]))
    ref_audit = {v: P1.audit_refs(v, r2_detail[v]["record"], reader, reg, cfg) for v in VERSIONS}
    bad = [(v, r["ref_id"]) for v in VERSIONS for r in ref_audit[v]
           if not (r["verification"] == "MATCH" and r["permalink_https"] and r["permalink_pinned_and_consistent"] and r["path_in_allowlist"]
                   and r["source_permitted_and_eligible"] and r["quote_within_limit"] in (True, None))]
    if bad:
        raise SystemExit("reference audit failed: %s" % bad[:5])
    size = size_report(r2_out)
    probe = AD.pub_probe(r2_detail)

    # files
    hashes = {"schema_version": "adp-candidate-hashes/v2", "revision": REV, "status": "CANDIDATE_NOT_PUBLISHED", "human_review": "NOT_DONE",
              "canonicalization": r1_hashes["canonicalization"], "records": []}
    for v in VERSIONS:
        jp = os.path.join(CAND, "candidate-site-data", "updates", uid(v) + ".json")
        P1.jwrite(jp, r2_detail[v])
        P1.jwrite(os.path.join(CAND, "analysis-output", uid(v) + ".json"), r2_out[v])
        with open(jp, "rb") as f:
            fb = f.read()
        r1rec = next(r for r in r1_hashes["records"] if r["update_id"] == uid(v))
        hashes["records"].append({
            "update_id": uid(v), "version": r2_detail[v]["record"]["version"], "record_sha256": PC.review_digest(r2_detail[v]["record"]),
            "r1_record_sha256": r1rec["record_sha256"], "original_base_record_sha256": r1rec["base_record_sha256"],
            "file": "aidlc-candidate-r2/candidate-site-data/updates/%s.json" % uid(v), "file_sha256": hashlib.sha256(fb).hexdigest(),
            "analysis_output_file": "aidlc-candidate-r2/analysis-output/%s.json" % uid(v),
            "analysis_output_sha256": hashlib.sha256(open(os.path.join(CAND, "analysis-output", uid(v) + ".json"), "rb").read()).hexdigest(),
            "review_status": r2_detail[v]["record"]["review_status"], "changed_claims_r2": [c["claim_id"] for c in changes[v]]})
        for lang in ("en", "ja"):
            P1.twrite(os.path.join(CAND, "preview", "%s.%s.md" % (uid(v), lang)), AD.preview_md(v, r2_detail[v], lang))
    idx = P1.jload(os.path.join(R1_CAND, "candidate-site-data", "index.json"))
    idx["candidate_not_published"] = True
    idx["preview_not_published"] = True
    P1.jwrite(os.path.join(CAND, "candidate-site-data", "index.json"), idx)
    hashes["index_file_sha256"] = hashlib.sha256(open(os.path.join(CAND, "candidate-site-data", "index.json"), "rb").read()).hexdigest()
    hashes["r1_index_file_sha256"] = r1_hashes["index_file_sha256"]
    for r in hashes["records"]:
        pv = {lang: hashlib.sha256(open(os.path.join(CAND, "preview", "%s.%s.md" % (r["update_id"], lang)), "rb").read()).hexdigest() for lang in ("en", "ja")}
        r["preview_sha256"] = pv
    P1.jwrite(os.path.join(OUT_EV, "candidate-hashes.json"), hashes)
    P1.jwrite(os.path.join(CAND, "before-after-diff.json"), {
        "schema_version": "adp-candidate-diff/v2", "revision": REV, "compared": "r1 candidate (before) to r2 candidate (after)",
        "original_unchanged": True, "r1_unchanged": True, "changes": changes})
    P1.jwrite(os.path.join(OUT_EV, "semantic-verification.json"), sem)
    P1.jwrite(os.path.join(OUT_EV, "verbatim-check.json"), verb)
    P1.jwrite(os.path.join(OUT_EV, "reference-audit.json"), {"schema_version": "adp-reference-audit/v2", "ai_cross_check_only": True,
                                                              "human_verification": "NOT_DONE", "references": ref_audit})
    P1.jwrite(os.path.join(OUT_EV, "validation.json"), {
        "schema_version": "adp-candidate-validation/v1", "revision": REV, "human_review": "NOT_DONE",
        "record_checks": {v: {"problems": problems[v][0], "mechanical_flags": problems[v][1]} for v in VERSIONS},
        "references_checked": {v: len(ref_audit[v]) for v in VERSIONS}, "references_match": {v: sum(1 for r in ref_audit[v] if r["verification"] == "MATCH") for v in VERSIONS},
        "longest_quote_chars": max(r["quote_chars"] or 0 for v in VERSIONS for r in ref_audit[v]),
        "ja_en_pairs_non_empty": sum(len(r2_detail[v]["record"]["claims"]) + 2 for v in VERSIONS),
        "size_metric": size, "publication_gate_probe": probe,
        "quality_gate_full_run": "see gate-run/ (separate step)", "data_site_data_created": False})
    if a.gate_run:
        import candidate_r2_gate
        candidate_r2_gate.run(a.gate_run, r2_detail, r2_out, OUT_EV)
    write_past_evidence_manifest()
    gate_file = os.path.join(OUT_EV, "gate-run", "twin-comparison.json")
    import candidate_r2_review
    candidate_r2_review.write(os.path.join(OUT_DOC, "human-review.md"), {
        "versions": VERSIONS, "r1": r1_detail, "r2": r2_detail, "changes": changes, "sem": sem, "verb": verb, "size": size, "hashes": hashes,
        "probe": probe, "gate": P1.jload(gate_file) if os.path.isfile(gate_file) else None, "r1_audit": r1_audit,
        "longest_quote": max(r["quote_chars"] or 0 for v in VERSIONS for r in ref_audit[v])})
    print("r2 written; fetched this run: %d files; records: %s" % (len(reader.fetched), ", ".join(r["record_sha256"][:12] for r in hashes["records"])))


if __name__ == "__main__":
    main()
