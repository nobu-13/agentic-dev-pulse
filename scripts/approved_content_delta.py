#!/usr/bin/env python3
"""Approved content registration WP4: Pre-launch Delta Check (read only, one-off).

Reads only the three registered and enabled AI-DLC sources, through their registered endpoints (sources.json):
  aidlc-release-meta  GET repos/awslabs/aidlc-workflows/releases   (metadata fields only; the body is not stored)
  aidlc-tags          GET repos/awslabs/aidlc-workflows/tags
  aidlc-git-files     GET repos/awslabs/aidlc-workflows/contents/CHANGELOG.md   (blob sha and version headings only)
and compares them with the 34 bound candidates of approval-manifest.json. Nothing is analyzed, approved or added to data/.
A failed request is recorded as FETCH_FAILED and the overall result is then FETCH_FAILED, never NO_UPDATES.
Transport: the GitHub CLI (`gh api`, the sandbox credential). Output: pre-launch-delta.json.
Usage: python3 scripts/approved_content_delta.py [--out PATH]
Default output is the evidence file of the first run; pass --out for a later run so that file is not rewritten.
"""
import base64
import datetime
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
EVD = os.path.join(ROOT, "docs/evidence/phase-1/approved-content-registration")
REPO = "awslabs/aidlc-workflows"
BASELINE_LATEST = "v2.12.0"


def vkey(v):
    m = re.match(r"^v?(\d+)\.(\d+)\.(\d+)$", v or "")
    return tuple(int(x) for x in m.groups()) if m else None


def gh(path):
    p = subprocess.run(["gh", "api", "--paginate", "--slurp", path] if "contents/" not in path else ["gh", "api", path],
                       capture_output=True, text=True, timeout=120)
    if p.returncode != 0:
        raise RuntimeError((p.stderr or p.stdout).strip()[:300])
    data = json.loads(p.stdout)
    if "contents/" not in path:
        data = [x for page in data for x in page]
    return data


def main():
    sources = {s["source_id"]: s for s in json.load(open(os.path.join(ROOT, "sources.json")))["sources"]}
    used = ["aidlc-release-meta", "aidlc-tags", "aidlc-git-files"]
    for sid in used:
        assert sources[sid]["enabled"] is True, sid
    manifest = json.load(open(os.path.join(EVD, "approval-manifest.json")))
    bound = {i["version"]: i for i in manifest["items"]}
    started = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    fetch = {}
    data = {}
    for sid in used:
        ep = sources[sid]["endpoints"][0]
        try:
            data[sid] = gh(ep + ("?per_page=100" if "contents/" not in ep else ""))
            fetch[sid] = {"endpoint": ep, "status": "OK"}
        except Exception as e:  # recorded, never treated as NO_UPDATES
            fetch[sid] = {"endpoint": ep, "status": "FETCH_FAILED", "error": str(e)}
    failed = [s for s, f in fetch.items() if f["status"] != "OK"]

    rel = {r["tag_name"]: r for r in data.get("aidlc-release-meta", [])}
    tags = {t["name"]: t["commit"]["sha"] for t in data.get("aidlc-tags", [])}
    fetch.get("aidlc-release-meta", {})["count"] = len(rel)
    fetch.get("aidlc-tags", {})["count"] = len(tags)

    new_releases, new_tags, prereleases, drafts, changes = [], [], [], [], []
    base = vkey(BASELINE_LATEST)
    for name, r in sorted(rel.items(), key=lambda kv: vkey(kv[0]) or (0,)):
        if r.get("prerelease"):
            prereleases.append({"tag": name, "published_at": r.get("published_at"), "in_bound_34": name in bound})
        if r.get("draft"):
            drafts.append(name)
        if name not in bound:
            k = vkey(name)
            new_releases.append({"tag": name, "after_baseline": bool(k and k > base), "prerelease": r.get("prerelease"),
                                 "draft": r.get("draft"), "published_at": r.get("published_at"), "html_url": r.get("html_url")})
    for name, sha in sorted(tags.items(), key=lambda kv: vkey(kv[0]) or (0,)):
        if name not in bound:
            k = vkey(name)
            new_tags.append({"tag": name, "commit": sha, "after_baseline": bool(k and k > base), "has_release": name in rel})

    per_item = []
    for v, i in bound.items():
        row = {"version": v, "kind": i["kind"], "bound_commit": i["source_commit"], "tag_commit_now": tags.get(v),
               "release_exists_now": v in rel}
        issues = []
        if "aidlc-tags" not in failed:
            if v not in tags:
                issues.append("TAG_MISSING_NOW")
            elif tags[v] != i["source_commit"]:
                issues.append("TAG_COMMIT_CHANGED")
        if "aidlc-release-meta" not in failed:
            rec = json.load(open(os.path.join(ROOT, i["record_path"])))
            if i["kind"] == "METADATA_ONLY":
                expect_release = rec["github_release_exists"]
                rec_date = (rec.get("published_date") or {}).get("value")
            else:
                expect_release = i["kind"] == "RELEASE"
                rec_date = rec.get("published_date")
            row["record_published_date"] = rec_date
            if expect_release and v not in rel:
                issues.append("RELEASE_MISSING_NOW")
            if not expect_release and v in rel:
                issues.append("RELEASE_NOW_EXISTS_FOR_TAG_ONLY")
            if v in rel:
                r = rel[v]
                row.update(prerelease_now=r.get("prerelease"), draft_now=r.get("draft"), published_at_now=r.get("published_at"))
                if r.get("prerelease") or r.get("draft"):
                    issues.append("RELEASE_NOW_PRERELEASE_OR_DRAFT")
                if isinstance(rec_date, dict):  # analyzed record: {"precision": "day", "value": "YYYY-MM-DD"}
                    rec_date = rec_date.get("value")
                n = 10 if rec_date and len(str(rec_date)) == 10 else 19
                if rec_date and r.get("published_at") and r["published_at"][:n] != str(rec_date)[:n]:
                    issues.append("RELEASE_PUBLISHED_AT_CHANGED")
        row["issues"] = issues
        if issues:
            changes.append({"version": v, "issues": issues})
        per_item.append(row)

    # Difference against the last committed inventory snapshot (all 110 versions, including prereleases).
    snap_path = "docs/evidence/phase-1/dual-agent-optimization/inventory/aidlc-inventory-snapshot.json"
    snap = json.load(open(os.path.join(ROOT, snap_path)))
    sv = {x["version"]: x for x in snap["versions"]}
    vs_snapshot = None
    if not failed:
        vs_snapshot = {
            "snapshot": snap_path, "snapshot_fetched_at": snap.get("fetched_at"),
            "snapshot_raw_counts": snap.get("raw_counts"), "now_raw_counts": {"releases_listed": len(rel), "tags_listed": len(tags)},
            "versions_new_since_snapshot": sorted(set(tags) - set(sv)),
            "versions_gone_since_snapshot": sorted(set(sv) - set(tags)),
            "tag_commit_changed_since_snapshot": sorted(v for v in tags if v in sv and sv[v].get("commit_sha") != tags[v]),
            "release_presence_changed_since_snapshot": sorted(v for v in tags if v in sv and bool(sv[v].get("has_release")) != (v in rel)),
            "prerelease_flag_changed_since_snapshot": sorted(v for v in rel if v in sv and (sv[v].get("classification") == "PRERELEASE") != bool(rel[v].get("prerelease"))),
        }
        for x in new_releases + new_tags:
            x["known_in_snapshot"] = x["tag"] in sv

    cl = data.get("aidlc-git-files")
    changelog = None
    if isinstance(cl, dict):
        text = base64.b64decode(cl.get("content", "")).decode("utf-8", "replace")
        heads = [h for h in re.findall(r"^##\s*\[?v?(\d+\.\d+\.\d+)\]?", text, re.M)]
        top = heads[0] if heads else None
        changelog = {"blob_sha": cl.get("sha"), "top_version_heading": top,
                     "headings_after_baseline": [h for h in heads if vkey(h) and vkey(h) > base]}

    if failed:
        result = "FETCH_FAILED"
    elif (any(x["after_baseline"] for x in new_releases + new_tags) or (changelog and changelog["headings_after_baseline"])
          or any(not x["prerelease"] for x in new_releases) or any(not x["has_release"] for x in new_tags)):
        result = "NEW_CANDIDATES_FOUND"
    elif changes or any(vs_snapshot[k] for k in vs_snapshot if k.endswith("_since_snapshot")):
        result = "DIFFERENCES_FOUND"
    else:
        # Every version outside the bound 34 is a prerelease that was already in the last snapshot (prerelease policy EXCLUDE_MVP).
        result = "NO_UPDATES_EXCEPT_KNOWN_PRERELEASES" if new_releases else "NO_UPDATES"
    doc = {
        "schema": "adp-pre-launch-delta/v1", "checked_at": started, "repository": REPO, "baseline_latest": BASELINE_LATEST,
        "sources_used": fetch, "result": result,
        "new_releases_not_in_bound_34": new_releases, "new_tags_not_in_bound_34": new_tags,
        "prereleases": prereleases, "drafts_visible": drafts,
        "changes_to_bound_candidates": changes, "changelog_default_branch": changelog, "vs_last_snapshot": vs_snapshot,
        "per_bound_item": sorted(per_item, key=lambda r: vkey(r["version"])),
        "handling": "Nothing was analyzed, approved or added to data/. Any new candidate waits for a human decision.",
    }
    out = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else os.path.join(EVD, "pre-launch-delta.json")
    with open(out, "w", encoding="utf-8") as f:
        f.write(json.dumps(doc, indent=2, ensure_ascii=False) + "\n")
    print(result, json.dumps({k: len(doc[k]) for k in ("new_releases_not_in_bound_34", "new_tags_not_in_bound_34", "prereleases", "changes_to_bound_candidates")}),
          json.dumps(changelog))
    return 0


if __name__ == "__main__":
    sys.exit(main())
