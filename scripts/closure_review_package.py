#!/usr/bin/env python3
"""Closure WP6: the Human Review Package for the 34 candidates after the closure revisions, in a NEW directory.

Reuses the generator of the earlier package (`scripts/backfill_review_package.py`, unchanged, its committed output stays as it was) and changes
only what the closure revisions require:
  - v2.1.4, v2.1.6, v2.1.7 and v2.3.0 are read from `docs/evidence/phase-1/backfill-closure/tag-only-rev2/<v>/` (new candidate revisions);
    the other 30 entries are read from the earlier evidence exactly as before.
  - the Tag-only release-status labels of those four are recomputed from the revised records.
  - every entry keeps all its earlier review items. The four revised entries get one added section that says what was revised and what to compare.
  - the index keeps the earlier lists and adds: the latest candidate hashes (content_sha256, record file sha256, review digest), and the review items
    separated into six groups (fact check, ja/en consistency, mechanical warnings, inter-agent contradictions, source terms, publication approval).

Deterministic: no model, no network, no clock. Nothing is approved: every entry stays REVIEW_REQUIRED and human approval is NOT_GRANTED.
Usage: python3 scripts/closure_review_package.py [--out DIR]
"""
import argparse
import importlib.util
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, HERE)
from adp import integration_checks as IC  # noqa: E402
from adp.publish_check import review_digest  # noqa: E402

_spec = importlib.util.spec_from_file_location("backfill_review_package", os.path.join(HERE, "backfill_review_package.py"))
BRP = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(BRP)

CLOSURE = os.path.join(ROOT, "docs", "evidence", "phase-1", "backfill-closure")
REV2 = os.path.join(CLOSURE, "tag-only-rev2")
DEFAULT_OUT = os.path.join(CLOSURE, "review-package")
REVISED = ("v2.1.4", "v2.1.6", "v2.1.7", "v2.3.0")
PARITY_CODES = ("JA_EN_TOKEN_MISMATCH", "NEGATION_PARITY", "CONDITION_PARITY", "CERTAINTY_PARITY", "HEDGE_PARITY", "SEMANTIC_PARITY")
NO_RELEASE = re.compile(r"no github release|GitHub Release は存在せず", re.I)

_orig_rj = BRP.rj
_orig_load = BRP.load_version


def revised_tag_row(v, old_row):
    """Tag-only status row of a revised record, same labels as scripts/backfill_wp6_tagonly_check.py."""
    final = _orig_rj(os.path.join(REV2, v, "integration-output.json"))["final_output"]
    claims = []
    for cid, t in IC.claim_texts(final).items():
        if BRP.re.search(r"github release|release status|release_status|release metadata|tag[- ]only|tag only|publication date|published|公開|リリース状態|GitHub Release|タグのみ", t["en"] + " " + t["ja"], re.I):
            claims.append({"claim_id": cid, "kind": t["kind"], "label": "STATES_NO_GITHUB_RELEASE" if NO_RELEASE.search(t["en"]) else "SAYS_STATUS_UNKNOWN_ONLY", "en": t["en"]})
    return dict(old_row, claims_mentioning_release_status=claims)


def patched_rj(path):
    data = _orig_rj(path)
    if os.path.basename(path) == "tag-only-release-status.json":
        data = dict(data, versions=[revised_tag_row(r["version"], r) if r["version"] in REVISED else r for r in data["versions"]])
    return data


def patched_load(v, idx, metrics, measures):
    x = _orig_load(v, idx, metrics, measures)
    if v in REVISED:
        d = os.path.join(REV2, v)
        x.update(dir=d, rec_path=os.path.join(d, "record.json"), rec=_orig_rj(os.path.join(d, "record.json")),
                 integ=_orig_rj(os.path.join(d, "integration-output.json")), gate=_orig_rj(os.path.join(d, "gate-result.json")))
    return x


def record_of(v, idx):
    e = idx["versions"][v]
    if e.get("base") == "wp4-rev1":
        p = os.path.join(BRP.REV1, "record", "aidlc-release-%s.json" % v)
        return BRP.rj(p)["record"], p
    p = os.path.join(CLOSURE, "tag-only-rev2", v, "record.json") if v in REVISED else os.path.join(BRP.BF, "versions", v, "record.json")
    return BRP.rj(p), p


def revision_section(v):
    s = _orig_rj(os.path.join(REV2, v, "revision-summary.json"))
    old_sha = s["previous_record_file_sha256"]
    L = ["", "## 14. Closure revision of this candidate (WP2)", "",
         "This entry reads the **revised** candidate under `backfill-closure/tag-only-rev2/%s/`. The earlier candidate (`backfill/versions/%s/record.json`, file sha256 `%s`) is kept unchanged as evidence." % (v, v, old_sha), "",
         "What changed (VERIFIED from `revision-summary.json`): the status and date UNKNOWN claim, and for v2.1.6 one summary sentence, now say two separate things: no GitHub Release exists for the tag (so there is no Release date), and whether the tag counts as a formal release is not stated by the sources checked. Agent A, Agent B, the bundle and every other claim are unchanged.", "",
         "`content_sha256` is **unchanged** (`%s`): it hashes the source content, not the analysis text. Tell the old and the new candidate apart by the record file sha256 `%s` and by the review digest (`adp.publish_check.review_digest`)." % (s["content_sha256"], s["record_file_sha256"]), "",
         "How it was made (REPORTED by the orchestrator): a deterministic wording edit of the Integration output by the orchestrator (`scripts/closure_tagonly_revision.py`), registered as an Integration revision (`orchestrator-closure-wp2-%s`), then `dual-ingest` and a delivery dry run. No separate Integration agent ran. Independence of the revision is NOT_GUARANTEED. Quality Gate: %s (before: %s), reason codes %s." % (v, s["gate_verdict"], s["gate_verdict_previous"], ", ".join(s["gate_reason_codes"])), "",
         "Review items added by the revision (the earlier items above all remain):", "",
         "- [ ] C1 Confirm on GitHub that no Release exists for the tag `%s`." % v,
         "- [ ] C2 Read the revised UNKNOWN claim (section 11) in ja and en and confirm the two facts are kept apart and match.",
         "- [ ] C3 Decide whether the wording \"not stated in the sources checked\" for the formal-release status is acceptable.",
         "- [ ] C4 The Gate still shows `review.unknown_status` because `release_status` stays `unknown` for a tag. Decide whether that is acceptable for publication.", ""]
    return "\n".join(L)


def patch_revised_entries(files):
    for v in REVISED:
        name = "%s.md" % v
        files[name] = files[name].rstrip("\n") + "\n" + revision_section(v)
    return files


def group_tables(idx, versions):
    """Per-version counts for the six groups. Everything is computed from the records; nothing is dropped."""
    out = {}
    metrics = {m["version"]: m for m in BRP.rj(os.path.join(BRP.BF, "metrics.json"))["versions"]}
    measures = BRP.rj(os.path.join(BRP.BF, "source-measures.json"))["versions"]
    for v in versions:
        x = BRP.load_version(v, idx, metrics, measures)
        rec, integ, gate = x["rec"], x["integ"], x["gate"]
        sm = rec["source_metadata"]
        kinds = BRP.claims_by_kind(rec)
        qf = sm.get("quality_flags", [])
        queue = sm["dual_analysis"]["integration_checks"]["review_queue"]["items"]
        qcodes = [c for it in queue for c in it["codes"]]
        warn = (x["result"] or {}).get("other_warning_codes", [])
        cls = {}
        for c in integ["comparison"]:
            cls[c["classification"]] = cls.get(c["classification"], 0) + 1
        out[v] = {
            "fact": len(kinds["FACT"]), "inference": len(kinds["INFERENCE"]), "unknown": len(kinds["UNKNOWN"]),
            "fact_no_evidence": sum(1 for c in kinds["FACT"] if not c["evidence_refs"]), "new_facts": len(integ.get("new_facts", [])),
            "high_minor": sum(1 for f in qf if f["code"] == "IMPORTANT_UNIT_MARKED_MINOR"),
            "parity_flags": sum(1 for f in qf if f["code"] in PARITY_CODES) + sum(1 for c in qcodes if c == "JA_EN_TOKEN_MISMATCH") + sum(1 for w in warn if w == "SEMANTIC_PARITY"),
            "ja_en_issues": len(integ.get("ja_en_consistency", {}).get("issues", [])),
            "gate_codes": sorted(set(gate.get("reason_codes", []))), "gate_failed": sum(1 for c in gate["checks"] if c["result"] == "FAILED"),
            "quality_flags": len(qf), "agent_warnings": sorted(set(warn)), "queue_total": len(queue),
            "contradictions": cls.get("CONTRADICTION", 0), "unsupported": cls.get("UNSUPPORTED", 0), "partial": cls.get("PARTIAL_AGREEMENT", 0),
            "a_only": cls.get("A_ONLY", 0), "b_only": cls.get("B_ONLY", 0), "unresolved": cls.get("UNRESOLVED", 0),
            "sc10": next((c["answer"] for c in integ.get("semantic_checklist", []) if c["item_id"] == "SC10"), "-"),
            "sources": sorted({s["source_id"] for s in rec["source_references"]}),
        }
    return out


def closure_index(base_index, idx, rows):
    """base_index: the earlier index text (all its sections stay). Returns the closure index."""
    versions = sorted(idx["versions"], key=BRP.vkey)
    g = group_tables(idx, versions)
    mo_versions = sorted(idx["metadata_only"], key=BRP.vkey)
    text = base_index
    # Tag-only item 1 is superseded by the revision: say what is now the case. The earlier item is replaced, not hidden.
    pat = re.compile(r"^1\. \*\*Tag-only records whose only release-status statement.*$", re.M)
    new1 = ("1. **Tag-only wording (closure WP2).** The four versions that said only \"release status unknown\" (v2.1.4, v2.1.6, v2.1.7, v2.3.0) were revised "
            "(`tag-only-rev2/`): the claim now says that no GitHub Release exists and, separately, that formal-release status is not stated by the sources checked. "
            "The conflicting bundle line is fixed for new bundles (`github_release_exists=false` is part of the line); these four bundles were not rebuilt, because that would "
            "invalidate Agent A and B outputs. A human must still confirm on GitHub that no Release exists for each of the ten tags and decide the wording.")
    assert pat.search(text), "index item 1 not found"
    text = pat.sub(lambda m: new1, text, count=1)
    text = re.sub(r"Checklist items across all entries: (\d+) \(VERIFIED count of generated items;", lambda m: "Checklist items across all entries: %d (VERIFIED count of generated items, including %d closure items C1 to C4 in the four revised entries;" % (int(m.group(1)) + 4 * len(REVISED), 4 * len(REVISED)), text, count=1)
    text = text.replace("# Backfill Human Review Package: overall review list", "# Backfill Human Review Package (closure revision): overall review list", 1)
    text = text.replace("Generated by `scripts/backfill_review_package.py` from the committed evidence under `docs/evidence/phase-1/backfill-readiness/`",
                        "Generated by `scripts/closure_review_package.py` (which reuses `scripts/backfill_review_package.py`) from the committed evidence under `docs/evidence/phase-1/backfill-readiness/` and, for v2.1.4, v2.1.6, v2.1.7 and v2.3.0, `docs/evidence/phase-1/backfill-closure/tag-only-rev2/`. The earlier package (`backfill-readiness/review-package/`) is unchanged", 1)
    L = []
    a = L.append
    a("")
    a("## Latest candidate hashes (closure, 34 versions)")
    a("")
    a("`content_sha256` hashes the source content, not the analysis text, so it did **not** change for the four revised candidates. To tell candidates apart, use the record file sha256. For approval, `publish-check` needs the marker to carry `reviewed_content_sha256` and `reviewed_record_sha256` (the review digest below). Both digests are of the candidate as it stands (`REVIEW_REQUIRED`). A human who sets `review_status`, `approval` and `publication` changes the record, so the digest has to be computed again after the last edit (`docs/ops/publication-boundary.md`).")
    a("")
    a("| Version | Kind | Revision | content_sha256 | record file sha256 | review digest (record) |")
    a("|---|---|---|---|---|---|")
    for v in versions:
        rec, p = record_of(v, idx)
        kind = "Tag-only" if rec["source_metadata"].get("release_classification") else "Formal Release"
        a("| %s | %s | %s | `%s` | `%s` | `%s` |" % (v, kind, "closure rev2 (wording)" if v in REVISED else "earlier candidate", rec["content_sha256"], BRP.sha256_file(p), review_digest(rec)))
    for v in mo_versions:
        p = os.path.join(BRP.BF, "metadata-only", "candidates", "%s.json" % v)
        c = BRP.rj(p)
        a("| %s | Metadata-only | earlier candidate | `%s` | `%s` | n/a (approval target is `content_sha256`, which covers `review_status`) |" % (v, c["content_sha256"], BRP.sha256_file(p)))
    a("")
    a("The v2.12.0 file is a site-data wrapper (`wp4-rev1/record/`); its digest is of the inner `record`.")
    a("")
    a("## Review items by kind (six groups, nothing removed)")
    a("")
    a("The per-version entries keep every earlier review item. The groups below only separate the kinds so that each can be done by one person in one pass. A count is a count of mechanical signals, not a measure of quality.")
    a("")
    a("### Group 1. Claims that need a fact check (human, per entry sections 5 to 11 and 9)")
    a("")
    a("A fact check opens each pinned URL and compares the claim with the lines. Truth of every claim is UNKNOWN until then.")
    a("")
    a("| Version | FACT | INFERENCE | UNKNOWN | FACT without evidence | New facts by Integration | HIGH unit marked MINOR |")
    a("|---|---|---|---|---|---|---|")
    for v in versions:
        t = g[v]
        a("| %s | %d | %d | %d | %d | %d | %d |" % (v, t["fact"], t["inference"], t["unknown"], t["fact_no_evidence"], t["new_facts"], t["high_minor"]))
    a("")
    a("Special: v2.8.1 u6 (MINOR) was re-checked against the pinned CHANGELOG, see `v2.8.1-recheck.md` (MINOR judged justified, INFERENCE, a human confirms). Tag-only: confirm on GitHub that no Release exists for each tag.")
    a("")
    a("### Group 2. ja/en consistency checks (human reads both languages)")
    a("")
    a("Heuristic signals only (negation, condition, hedge, certainty, token mismatch, SEMANTIC_PARITY). They produce false positives and miss paraphrases. `Integration ja/en issues` are the issues the Integration agent itself reported and said it fixed.")
    a("")
    a("| Version | parity signals | Integration ja/en issues |")
    a("|---|---|---|")
    for v in versions:
        a("| %s | %d | %d |" % (v, g[v]["parity_flags"], g[v]["ja_en_issues"]))
    a("")
    a("### Group 3. Mechanical warnings (Quality Gate and agent-check; REVIEW means a human must look)")
    a("")
    a("| Version | Gate reason codes | quality flags | agent-check warnings | review queue entries |")
    a("|---|---|---|---|---|")
    for v in versions:
        t = g[v]
        a("| %s | %s | %d | %s | %d |" % (v, BRP.cell(", ".join(t["gate_codes"]) or "-"), t["quality_flags"], BRP.cell(", ".join(t["agent_warnings"]) or "-"), t["queue_total"]))
    a("")
    a("### Group 4. Contradictions and differences between Agent A and Agent B (Integration, REPORTED)")
    a("")
    a("| Version | CONTRADICTION | UNSUPPORTED (dropped) | PARTIAL_AGREEMENT | A_ONLY | B_ONLY | UNRESOLVED | SC10 answer (earlier wording) |")
    a("|---|---|---|---|---|---|---|---|")
    for v in versions:
        t = g[v]
        a("| %s | %d | %d | %d | %d | %d | %d | %s |" % (v, t["contradictions"], t["unsupported"], t["partial"], t["a_only"], t["b_only"], t["unresolved"], t["sc10"]))
    a("")
    a("SC10 was answered under the earlier, ambiguous wording for all 27 analyzed candidates; those answers are not comparable (see residual issue 1 and `docs/ops/agentic-analysis-instructions.md` section P for the new definition, which applies to new runs only).")
    a("")
    a("### Group 5. Source terms (human, outside the records)")
    a("")
    a("Every candidate depends on sources whose permissions are agent-proposed and not verified by a human, and which are all `enabled: false` in the repository `sources.json`. See `source-registry-investigation.md` for the table and decisions D1 to D4.")
    a("")
    a("| Source | Candidates using it |")
    a("|---|---|")
    uses = {}
    for v in versions:
        for s in g[v]["sources"]:
            uses.setdefault(s, []).append(v)
    for v in mo_versions:
        uses.setdefault(BRP.rj(os.path.join(BRP.BF, "metadata-only", "candidates", "%s.json" % v))["official_source"]["source_id"], []).append(v + " (Metadata-only)")
    for s in sorted(uses):
        a("| `%s` | %d: %s |" % (s, len(uses[s]), ", ".join(uses[s])))
    a("")
    a("### Group 6. Publication approval (human only)")
    a("")
    a("Decisions D5 to D8 in `source-registry-investigation.md` and the procedure in the closure report (section 9): decide whether Tag-only (10) and Metadata-only (7) items are shown at all, fact check, write the `human_review` marker with `reviewed_content_sha256`, `reviewed_record_sha256` (analyzed) or `reviewed_version` and `reviewed_commit_sha` (Metadata-only), run `publish-check`, deliver. This package sets no approval; `HUMAN_APPROVED` is set nowhere, and `data/site-data/` is not written.")
    a("")
    return text.rstrip("\n") + "\n" + "\n".join(L) + "\n"


def build(out_dir):
    BRP.rj = patched_rj
    BRP.load_version = patched_load
    BRP.REL_EV = "../../backfill-readiness/"  # this package sits in backfill-closure/review-package/
    try:
        files = BRP.build(out_dir)
        idx = _orig_rj(os.path.join(BRP.BF, "index.json"))
        files = patch_revised_entries(files)
        files["index.md"] = closure_index(files["index.md"], idx, None)
    finally:
        BRP.rj, BRP.load_version, BRP.REL_EV = _orig_rj, _orig_load, "../"
    return {k: BRP.normalize(t) for k, t in files.items()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=DEFAULT_OUT)
    a = ap.parse_args()
    files = build(a.out)
    BRP.write(a.out, files)
    print("wrote %d files to %s" % (len(files), a.out))


if __name__ == "__main__":
    main()
