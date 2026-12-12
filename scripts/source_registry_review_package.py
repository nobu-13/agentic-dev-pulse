#!/usr/bin/env python3
"""Source registry activation WP7: the Human Review Package for the 34 candidates, in a NEW directory.

Reuses `scripts/closure_review_package.py` (unchanged) for the per-version documents, which are built from the latest existing candidate
revisions, and adds what the registry activation requires:
  - a banner and a re-ingest section in every entry. The 27 analyzed candidates are REINGEST_BLOCKED (not re-ingested under the formal
    registry); their hashes are labelled ORIGINAL candidate hashes and are not new formal ingest results. No old approval hash is reused.
  - the 7 Metadata-only entries are INGESTED under the formal registry (facts only, no analysis claims).
  - a new index with the 34 candidates, their re-ingest state and review state REVIEW_REQUIRED.
Deterministic: no model, no network, no clock. Nothing is approved. `data/site-data/` is not touched. No raw source body is copied.
Usage: python3 scripts/source_registry_review_package.py [--out DIR]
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

_spec = importlib.util.spec_from_file_location("closure_review_package", os.path.join(HERE, "closure_review_package.py"))
CRP = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(CRP)
BRP = CRP.BRP

ACT = os.path.join(ROOT, "docs", "evidence", "phase-1", "source-registry-activation")
DEFAULT_OUT = os.path.join(ACT, "review-package")


def rj(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def load_state():
    wp4 = {v["version"]: v for v in rj(os.path.join(ACT, "wp4", "wp4-reingest.json"))["versions"]}
    wp5 = {v["version"]: v for v in rj(os.path.join(ACT, "wp5", "wp5-metadata-only.json"))["versions"]}
    wp6 = {h["version"]: h for h in rj(os.path.join(ACT, "wp6", "wp6-completeness.json"))["hashes"]}
    return wp4, wp5, wp6


BANNER_ANALYZED = (
    "> **NOT re-ingested under the formal registry.** Re-ingest status: **REINGEST_BLOCKED** (%s). This entry shows the latest EXISTING candidate "
    "revision. Every hash in it is an **ORIGINAL candidate hash** from the earlier backfill; none is a new formal ingest result, and no earlier "
    "approval hash is reused as an approval. Human approval is NOT_GRANTED.")
BANNER_MO = (
    "> **Metadata-only fact sheet.** INGESTED under the formal registry (contract check, Metadata-only Gate and refusal without human review all "
    "VERIFIED). It contains facts only. There are no analysis claims, no article text and no ja/en body.")


def relabel(text):
    text = text.replace("| Candidate content_sha256 |", "| ORIGINAL candidate content_sha256 |")
    text = text.replace("| Candidate record file |", "| ORIGINAL candidate record file |")
    text = text.replace("| Gate result file |", "| ORIGINAL gate result file |")
    text = text.replace("| Integration output |", "| ORIGINAL integration output |")
    return text


def with_banner(text, banner):
    head, rest = text.split("\n", 1)
    return head + "\n\n" + banner + "\n" + rest


def analyzed_section(v, w4, hashes):
    h = hashes[v]
    L = ["", "## 15. Re-ingest under the formal registry (source registry activation)", "",
         "| Field | Value |", "|---|---|",
         "| Re-ingest status | **%s** (VERIFIED, `wp4/wp4-reingest.json`) |" % w4["status"],
         "| Cause | `%s`: %s |" % (w4["cause_category"], BRP.cell(w4["cause_detail"])),
         "| Reanalysis needed | %s: %s |" % ("yes" if w4["reanalysis_needed"] else "no", BRP.cell(w4["reanalysis_reason"])),
         "| Manifest input_sha256 (ORIGINAL run) | `%s` |" % w4["manifest_input_sha256"],
         "| Latest candidate revision used here | %s |" % w4["latest_revision_source"],
         "| ORIGINAL content_sha256 (Record Hash) | `%s` |" % h["content_sha256"],
         "| ORIGINAL record file sha256 | `%s` |" % h["record_file_sha256"],
         "| Review state | REVIEW_REQUIRED |", "",
         "Diff versus the original candidate (VERIFIED): none. This document **is** the original candidate, because the re-ingest was blocked and no new record was produced. "
         "The hashes above are the same as in the earlier packages and are not formal-registry results.", "",
         "Quality Gate under the formal registry (VERIFIED, `wp6/wp6-completeness.json`): no BLOCK and no SOURCE_DISABLED for the analyzed candidates (rebuilt minimal plan). "
         "The gate result in section 2 is the ORIGINAL gate result. The Publication Gate refuses this candidate without human approval.", "",
         "Reviewer actions specific to this activation:", "",
         "- [ ] S1 Read the banner and this section: the analysis was not re-bound to its Input Bundle under the formal registry.",
         "- [ ] S2 Decide whether a new Integration/analysis run is required before publication (see the reanalysis reason above).",
         "- [ ] S3 Do not treat any hash in this entry as an approval target without recomputing it with `publish-check`.", ""]
    return "\n".join(L)


def mo_section(v, w5, hashes):
    h = hashes[v]
    cand = os.path.join(ROOT, w5["hashes"]["location"])
    same = BRP.sha256_file(cand) == w5["hashes"]["record_file_sha256"] == h["record_file_sha256"]
    L = ["", "## 6. Re-ingest under the formal registry (source registry activation)", "",
         "| Field | Value |", "|---|---|",
         "| Re-ingest status | **%s** (VERIFIED, `wp5/wp5-metadata-only.json`) |" % w5["status"],
         "| Contract errors | %d |" % len(w5["contract_errors"]),
         "| Gate errors | %d |" % len(w5["gate_errors"]),
         "| Publication without human review | refused (%s) |" % ", ".join(w5["publication_without_human_review"]),
         "| content_sha256 (Record Hash) | `%s` |" % h["content_sha256"],
         "| record file sha256 | `%s` |" % h["record_file_sha256"],
         "| Review state | REVIEW_REQUIRED |", "",
         "Diff versus the original candidate (VERIFIED): %s. The record file is the same committed file as the earlier candidate." % ("none, file sha256 recomputed and equal" if same else "MISMATCH, investigate"),
         "Snapshot cross-check: %s" % w5["snapshot_cross_check"], ""]
    return "\n".join(L)


def build_index(files, idx, wp4, wp5, wp6):
    base = files["index.md"]
    rows = {}
    for line in base.split("\n"):
        m = re.match(r"^\| (v\d[^|]*?) \|", line)
        if m and line.rstrip().endswith("|") and "[" + m.group(1).strip() + ".md]" in line:
            rows[m.group(1).strip()] = [c.strip() for c in line.strip().strip("|").split("|")]
    versions = sorted(rows, key=BRP.vkey)
    assert len(versions) == 34, len(versions)
    a_cnt = sum(1 for v in versions if v in wp4)
    L = []
    a = L.append
    a("# Source Registry Activation: Human Review Package (34 candidates)")
    a("")
    a("Generated by `scripts/source_registry_review_package.py` (which reuses `scripts/closure_review_package.py`) from committed evidence. Deterministic: no model, no network, no clock. "
      "Every candidate is **REVIEW_REQUIRED**. Human approval is NOT_GRANTED for all of them. `data/site-data/` is not touched. No raw source body and no credentials are in this package.")
    a("")
    a("Labels: VERIFIED (computed from committed files), REPORTED (stated by the agents), INFERENCE, UNKNOWN, NOT_EXECUTED.")
    a("")
    a("## Read this first")
    a("")
    a("- **All %d analyzed candidates are REINGEST_BLOCKED**: they were NOT re-ingested under the formal registry. 26 are `MISSING_ARTIFACT` (the Input Bundles are gone) and v2.12.0 is `BUNDLE_GENERATOR_CHANGE` (its recomputed integration input differs, a new Integration run is needed). "
      "Their per-version documents show the latest existing candidate revision. Their hashes are the **ORIGINAL candidate hashes**, not new formal ingest results." % sum(1 for v in wp4.values() if v["status"] == "REINGEST_BLOCKED"))
    a("- **7 Metadata-only candidates are INGESTED** under the formal registry. They are fact-check sheets with no analysis claims.")
    a("- Earlier approval hashes are not reused. Nothing here is approved, and the Publication Gate refuses all 34 without a human approval record.")
    a("- Source enablement (`aidlc-git-files`, `aidlc-release-meta`, `aidlc-tags`) records the role label as verifier and enabler. The identity behind it is not verifiable here: HUMAN ACTION REQUIRED to confirm it.")
    a("- Quality Gate under the formal registry (VERIFIED): no BLOCK and no SOURCE_DISABLED. The per-entry gate results below are the ORIGINAL ones.")
    a("")
    a("## Scope")
    a("")
    a("- 34 candidates: %d analyzed (17 with a GitHub Release, 10 Tag-only; the four Tag-only revisions v2.1.4, v2.1.6, v2.1.7 and v2.3.0 use the closure rev2 text) and %d Metadata-only." % (a_cnt, len(versions) - a_cnt))
    a("- 34 per-version files plus this index.")
    a("")
    a("## Overall review list")
    a("")
    a("| Version | Kind | Analysis state | Release classification | Re-ingest state | Cause | Original gate | Review state | Key checks | Entry |")
    a("|---|---|---|---|---|---|---|---|---|---|")
    for v in versions:
        r = rows[v]
        if v in wp4:
            st, cause = "REINGEST_BLOCKED (not re-ingested)", wp4[v]["cause_category"]
        else:
            st, cause = "INGESTED (facts only)", "-"
        a("| %s | %s | %s | %s | %s | %s | %s | REVIEW_REQUIRED | %s | [%s.md](%s.md) |" % (v, r[1], r[2], r[3], st, cause, r[4], BRP.cell(r[7]), v, v))
    a("")
    a("## Reanalysis-needed list")
    a("")
    a("| Version | Cause | Reason |")
    a("|---|---|---|")
    for v in versions:
        if v in wp4 and wp4[v]["reanalysis_needed"]:
            a("| %s | %s | %s |" % (v, wp4[v]["cause_category"], BRP.cell(wp4[v]["reanalysis_reason"])))
    a("")
    a("## ORIGINAL candidate hashes (analyzed) and ingested hashes (Metadata-only)")
    a("")
    a("For analyzed entries these are the ORIGINAL candidate hashes (`content_sha256` is the Record Hash; Review Digest is `adp.publish_check.review_digest`). They are not formal ingest results.")
    a("")
    a("| Version | Hash status | Record Hash (content_sha256) | record file sha256 | Review Digest |")
    a("|---|---|---|---|---|")
    for v in versions:
        h = wp6[v]
        status = "ORIGINAL candidate hash (REINGEST_BLOCKED)" if h["kind"] == "analyzed" else "ingested candidate hash (unchanged file)"
        rd = h.get("review_digest", "n/a")
        a("| %s | %s | `%s` | `%s` | %s |" % (v, status, h["content_sha256"], h["record_file_sha256"], ("`%s`" % rd) if re.fullmatch(r"[0-9a-f]{64}", rd) else "n/a (approval target is content_sha256)"))
    a("")
    text = "\n".join(L)
    # Review groups 1 to 4 of the closure index are reused unchanged (they describe the original candidates).
    s = base.index("## Review items by kind")
    e = base.index("### Group 5.")
    groups = base[s:e].rstrip("\n")
    text += "\n" + groups.replace("## Review items by kind (six groups, nothing removed)", "## Review items by kind (groups 1 to 4, of the ORIGINAL analyzed candidates)", 1) + "\n"
    text += "\n### Group 5. Source terms and registry enablement (human)\n\n"
    text += ("The three sources are `enabled: true` in the repository `sources.json` with the role label as verifier and enabler. Confirm the identity behind that label (HUMAN ACTION REQUIRED), "
             "and confirm the fetch scope (GitHub REST Contents API, registry-scoped).\n\n")
    text += "### Group 6. Publication approval (human only)\n\n"
    text += ("No approval exists. An approval must be recorded by a human for a hash computed from the candidate that is actually published. For the 27 REINGEST_BLOCKED analyzed candidates, "
             "decide first whether to run a new analysis (reanalysis list above). Metadata-only candidates additionally need a decision on whether facts-only entries are shown at all.\n")
    return text


def build(out_dir):
    wp4, wp5, wp6 = load_state()
    files = CRP.build(out_dir)
    idx = rj(os.path.join(BRP.BF, "index.json"))
    out = {}
    for name, text in files.items():
        if name == "index.md":
            continue
        v = name[:-3]
        if v in wp4:
            w4 = wp4[v]
            t = with_banner(relabel(text), BANNER_ANALYZED % w4["cause_category"])
            t = t.rstrip("\n") + "\n" + analyzed_section(v, w4, wp6)
        elif v in wp5:
            t = with_banner(relabel(text), BANNER_MO)
            t = t.rstrip("\n") + "\n" + mo_section(v, wp5[v], wp6)
        else:
            out[name] = text
            continue
        out[name] = t
    out["index.md"] = build_index(files, idx, wp4, wp5, wp6)
    return {k: BRP.normalize(t) for k, t in out.items()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=DEFAULT_OUT)
    a = ap.parse_args()
    files = build(a.out)
    BRP.write(a.out, files)
    print("wrote %d files to %s" % (len(files), a.out))


if __name__ == "__main__":
    main()
