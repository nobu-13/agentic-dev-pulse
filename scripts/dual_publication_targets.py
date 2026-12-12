#!/usr/bin/env python3
"""Organize the initial publication targets of the AI-DLC historical backfill (WP6). Reads files only. No model, no network, no publication.

Input: an inventory snapshot (adp-inventory/v1) and the tag-only evidence file (CHANGELOG headings at each tag commit and at the latest
commit, collected read-only through the permitted CHANGELOG.md endpoint). Output: one JSON and one Markdown table.

Classes:
  FORMAL_RELEASE            a published, non-draft, non-prerelease GitHub Release exists for the tag (positive evidence)
  TAG_ONLY_RELEASE_STATUS_UNKNOWN
                            a plain vX.Y.Z tag without any Release object. Formality is NOT shown by any in-scope source. The
                            evidence grade says how much the CHANGELOG corroborates it. Never published without a human decision.
  PRERELEASE, DRAFT         out of the initial scope
The Publication Gate is not touched and nothing is published.
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from adp import backfill as BF  # noqa: E402


def grade(ev):
    """Evidence grade for a tag-only version from the CHANGELOG headings. All signals come from the project's own CHANGELOG, so they
    are not independent of the tag and they never prove a release."""
    if not ev or ev.get("err"):
        return "NONE", ["CHANGELOG could not be read at the tag commit"]
    notes = []
    dated = bool(ev.get("date_at_tag"))
    notes.append("dated CHANGELOG heading for this version at the tag commit: %s" % ("yes (%s)" % ev["date_at_tag"] if dated else "no"))
    top = (ev.get("top_heading_at_tag") or "") == (ev.get("heading_at_tag") or "x")
    notes.append("it is the newest heading at the tag commit: %s" % ("yes" if top else "no"))
    stable = ev.get("heading_in_latest") == ev.get("heading_at_tag") and bool(ev.get("heading_in_latest"))
    notes.append("same heading and date in the CHANGELOG of the latest formal release: %s" % ("yes" if stable else "no"))
    notes.append("GitHub Release object: none (the only in-scope positive evidence of a formal release is absent)")
    return ("CHANGELOG_CORROBORATED" if dated and top and stable else "WEAK"), notes


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--snapshot", required=True)
    ap.add_argument("--tag-evidence", required=True)
    ap.add_argument("--out-json", required=True)
    ap.add_argument("--out-md", required=True)
    a = ap.parse_args()
    snap = json.load(open(a.snapshot, encoding="utf-8"))
    tev = {e["version"]: e for e in json.load(open(a.tag_evidence, encoding="utf-8"))}
    rows, excluded = [], {"PRERELEASE": 0, "DRAFT": 0, "OTHER": 0}
    for v in snap["versions"]:
        cls = v["classification"]
        if cls not in ("FORMAL_RELEASE", "TAG_ONLY_FORMAL_CANDIDATE"):
            excluded[cls if cls in excluded else "OTHER"] += 1
            continue
        tier, why = BF.classify_tier(v)
        row = {"version": v["version"], "commit_sha": v["commit_sha"], "published_at": v["published_at"], "tier": tier, "tier_reason": why,
               "changelog_state": v["changelog"]["state"], "release_url": v.get("release_url")}
        if cls == "FORMAL_RELEASE":
            row.update(target_class="FORMAL_RELEASE", release_evidence="GitHub Release object (published, not draft, not prerelease)")
        else:
            g, notes = grade(tev.get(v["version"]))
            row.update(target_class="TAG_ONLY_RELEASE_STATUS_UNKNOWN", evidence_grade=g, evidence_notes=notes,
                       date_per_changelog=(tev.get(v["version"]) or {}).get("date_at_tag"),
                       release_evidence="none; formality NOT established")
        row["publication_form"] = ("METADATA_ONLY_ENTRY" if tier == "METADATA_ONLY" else "ANALYZED_ENTRY")
        rows.append(row)
    rows.sort(key=lambda r: (r["target_class"], r["version"]))
    n = lambda f: sum(1 for r in rows if f(r))  # noqa: E731
    summary = {"targets": len(rows), "formal_releases": n(lambda r: r["target_class"] == "FORMAL_RELEASE"),
               "tag_only_release_status_unknown": n(lambda r: r["target_class"] == "TAG_ONLY_RELEASE_STATUS_UNKNOWN"),
               "analyzable": n(lambda r: r["tier"] != "METADATA_ONLY"), "metadata_only": n(lambda r: r["tier"] == "METADATA_ONLY"),
               "by_tier": {t: n(lambda r, t=t: r["tier"] == t) for t in BF.TIERS},
               "tag_only_by_grade": {g: n(lambda r, g=g: r.get("evidence_grade") == g) for g in ("CHANGELOG_CORROBORATED", "WEAK", "NONE")},
               "excluded_from_initial_scope": excluded, "snapshot_fetched_at": snap["fetched_at"], "snapshot_status": snap["status"]}
    out = {"schema_version": "adp-publication-targets/v1", "summary": summary, "targets": rows,
           "publication": "NOT_EXECUTED: nothing is published, the Publication Gate is unchanged, HUMAN_APPROVED is not set"}
    with open(a.out_json, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1, ensure_ascii=False)
    lines = ["# Initial publication targets (generated)", "", "```json", json.dumps(summary, indent=1), "```", "",
             "| Version | Class | Tier | CHANGELOG | Release date | Form | Tag-only evidence grade |", "|---|---|---|---|---|---|---|"]
    for r in rows:
        lines.append("| %s | %s | %s | %s | %s | %s | %s |" % (
            r["version"], r["target_class"], r["tier"], r["changelog_state"], r["published_at"] or ("%s (per CHANGELOG, not a Release date)" % r.get("date_per_changelog") if r.get("date_per_changelog") else "UNKNOWN"),
            r["publication_form"], r.get("evidence_grade", "n/a (Release exists)")))
    with open(a.out_md, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(json.dumps(summary))


if __name__ == "__main__":
    main()
