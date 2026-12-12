#!/usr/bin/env python3
"""WP2 (source-eligibility-final): rights check of the files the 27 analyzed candidates actually used.

No re-analysis. Inputs: the latest input bundle of each analyzed version (work tree, outside git) and the committed candidate record.
Used file = (commit, path) in the bundle `source_catalog` GIT_FILE entries or `supplements`, plus any (commit, path) cited by an evidence
reference of the record. For each distinct blob SHA the content is read once through `gh api git/blobs/<sha>` (read only) and checked:
the git blob SHA is recomputed from the bytes; the analyzed CHANGELOG line range and the file head are scanned for license/copyright
notices, third-party markers, images/logos, trademark symbols, block quotes and external hosts. Only counts and line numbers are stored,
no source text. The reported hits are indicators for a human look (a regex can miss things).

Usage: python3 scripts/source_final_used_files_audit.py --work /projects/sandbox/adp-backfill-work --license-results <json> --out <dir>
"""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import source_final_license_audit as L  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
EV = ROOT / "docs" / "evidence" / "phase-1"
REPO = L.REPO
PATTERNS = {
    "LICENSE_OR_COPYRIGHT_NOTICE": re.compile(r"spdx-license-identifier|copyright|©|\(c\)\s|licensed under|all rights reserved|permission is hereby", re.I),
    "OTHER_LICENSE_NAME": re.compile(r"\b(apache[- ]2|gpl|lgpl|agpl|bsd[- ]\d|mpl|creative commons|cc-by)\b", re.I),
    "THIRD_PARTY_MARKER": re.compile(r"third[- ]party|vendored|forked from|ported from|adapted from|copied from|derived from|based on the work", re.I),
    "IMAGE_OR_LOGO": re.compile(r"!\[|<img\b|\.(png|jpe?g|svg|gif|webp)\b|\blogo\b", re.I),
    "TRADEMARK_SYMBOL": re.compile(r"[®™]|\btrademark", re.I),
    "BLOCK_QUOTE": re.compile(r"^\s*>"),
}
URL = re.compile(r"https?://([A-Za-z0-9.-]+)")
MENTION = re.compile(r"(?<![\w/])@[A-Za-z0-9][A-Za-z0-9-]{0,38}\b")


def latest_bundle(work, v):
    cands = [work / "wp2-closure" / v / "work", work / "wp6" / v / "work"]
    if v == "v2.12.0":
        cands = [work / "wp4" / "work-rev1"]  # the wp4 (first pass) work dir is NO-GO evidence and is not a candidate
    for p in cands:
        for f in (p / "analysis-input").glob("*.json") if (p / "analysis-input").is_dir() else []:
            return f
    return None


def latest_record(v):
    if v == "v2.12.0":
        w = json.loads((EV / "backfill-readiness/wp4-rev1/record/aidlc-release-v2.12.0.json").read_text(encoding="utf-8"))
        return w["record"], "backfill-readiness/wp4-rev1/record"
    for base in ("backfill-closure/tag-only-rev2", "backfill-readiness/backfill/versions"):
        f = EV / base / v / "record.json"
        if f.exists():
            r = json.loads(f.read_text(encoding="utf-8"))
            return r.get("record", r), base
    raise SystemExit("no record for " + v)


def git_blob_sha(b):
    return hashlib.sha1(b"blob %d\0" % len(b) + b).hexdigest()  # noqa: S324 (git object id, not a security use)


def scan(text, first, last):
    lines = text.replace("\r\n", "\n").split("\n")
    hits = {k: [] for k in PATTERNS}
    hosts, mentions = {}, 0
    for i, ln in enumerate(lines, 1):
        in_range = first <= i <= last
        head = i <= 15
        if not (in_range or head):
            continue
        for k, rx in PATTERNS.items():
            if rx.search(ln):
                hits[k].append({"line": i, "where": "analyzed_range" if in_range else "file_head"})
        if in_range:
            for h in URL.findall(ln):
                hosts[h.lower()] = hosts.get(h.lower(), 0) + 1
            mentions += len(MENTION.findall(ln))
    return {"hits": {k: v for k, v in hits.items() if v}, "external_hosts_in_range": dict(sorted(hosts.items())), "at_mentions_in_range": mentions, "lines_total": len(lines)}


def used_pairs(bundle, rec):
    pairs = {}
    for s in bundle["source_catalog"]:
        if s.get("source_kind") == "GIT_FILE":
            pairs[(s["commit_sha"], s["path"])] = {"blob_sha": s["blob_sha"], "from": ["bundle.source_catalog"]}
    for s in bundle.get("supplements") or []:
        pairs.setdefault((s.get("commit_sha"), s.get("path")), {"blob_sha": s.get("blob_sha"), "from": []})["from"].append("bundle.supplements")
    for e in rec["evidence_references"]:
        if e.get("source_kind") == "GIT_FILE":
            k = (e["source_commit_sha"], e["path"])
            pairs.setdefault(k, {"blob_sha": e["blob_sha"], "from": []})
            if "record.evidence_references" not in pairs[k]["from"]:
                pairs[k]["from"].append("record.evidence_references")
    return pairs


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    ap.add_argument("--license-results", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    work = Path(a.work)
    lic = {r["version"]: r for r in json.loads(Path(a.license_results).read_text(encoding="utf-8"))["versions"]}
    cl, cache, rows = L.Client(), {}, []
    analyzed = sorted([v for v, r in lic.items() if not r.get("metadata_only")], key=lambda x: [int(n) for n in re.findall(r"\d+", x)])
    assert len(analyzed) == 27, len(analyzed)
    for v in analyzed:
        bf = latest_bundle(work, v)
        bundle = json.loads(bf.read_text(encoding="utf-8"))
        rec, base = latest_record(v)
        rng = bundle["changelog_section"]["analyzed_range"]
        pairs = used_pairs(bundle, rec)
        refs_by_line = {}
        for e in rec["evidence_references"]:
            if e.get("path") == "CHANGELOG.md" and e.get("file_line"):
                refs_by_line.setdefault(e["file_line"], []).append(e["ref_id"])
        claims_by_ref = {}
        for c in rec["claims"]:
            for r in c.get("evidence_refs", []):
                claims_by_ref.setdefault(r, []).append(c["claim_id"])
        row = {"version": v, "update_id": rec["update_id"], "record_base": base, "pin_commit": lic[v]["commit_sha"], "license_result_for_commit": lic[v]["result"],
               "release_notes_body_used": bundle.get("release_notes_body_used"),
               "evidence_refs": len(rec["evidence_references"]), "max_excerpt_chars": max([len(e.get("excerpt") or "") for e in rec["evidence_references"]] or [0]), "files": []}
        for (commit, path), meta in sorted(pairs.items()):
            f = {"commit": commit, "path": path, "blob_sha": meta["blob_sha"], "used_by": meta["from"], "commit_matches_pin": commit == lic[v]["commit_sha"]}
            under = [x["path"].rsplit("/", 1)[0] + "/" for x in lic[v].get("additional_license_files", []) if "/" in x["path"]]
            f["under_additional_license_scope"] = sorted({u for u in under if path.startswith(u)})
            try:
                b = L.fetch_blob(cl, meta["blob_sha"], cache, max_bytes=3_000_000)
                if "_raw" not in b:
                    raise L.Retrieval("BLOB_TOO_LARGE")
                raw = b["_raw"]
                f["blob_sha_recomputed_matches"] = git_blob_sha(raw) == meta["blob_sha"]
                f["size"] = len(raw)
                r = rng if path == "CHANGELOG.md" else {"first_line": 1, "last_line": 0}
                f["scan"] = scan(raw.decode("utf-8", "replace"), r["first_line"], r["last_line"])
                f["analyzed_range"] = r if path == "CHANGELOG.md" else None
                hit_lines = {h["line"] for k in f["scan"]["hits"] for h in f["scan"]["hits"][k] if h["where"] == "analyzed_range"}
                f["affected_refs_and_claims"] = {str(ln): {"refs": refs_by_line[ln], "claims": sorted({c for r_ in refs_by_line[ln] for c in claims_by_ref.get(r_, [])})} for ln in sorted(hit_lines) if ln in refs_by_line}
            except L.Retrieval as e:
                f["retrieval_failed"] = str(e)
            row["files"].append(f)
        rows.append(row)
    summary = {"versions": len(rows), "distinct_commit_path_pairs": len({(f["commit"], f["path"]) for r in rows for f in r["files"]}),
               "distinct_blobs": len({f["blob_sha"] for r in rows for f in r["files"]}),
               "paths": sorted({f["path"] for r in rows for f in r["files"]}),
               "readme_used": any(f["path"] == "README.md" for r in rows for f in r["files"]),
               "supplements_used": any("bundle.supplements" in f["used_by"] for r in rows for f in r["files"]),
               "release_notes_body_used_any": any(r["release_notes_body_used"] for r in rows),
               "commit_mismatch": [r["version"] for r in rows for f in r["files"] if not f["commit_matches_pin"]],
               "blob_hash_mismatch": [r["version"] for r in rows for f in r["files"] if f.get("blob_sha_recomputed_matches") is False],
               "under_additional_license_scope": [r["version"] for r in rows for f in r["files"] if f["under_additional_license_scope"]],
               "versions_with_scan_hits": {r["version"]: sorted({k for f in r["files"] for k in f.get("scan", {}).get("hits", {})}) for r in rows if any(f.get("scan", {}).get("hits") for f in r["files"])},
               "retrieval_failed": [r["version"] for r in rows for f in r["files"] if f.get("retrieval_failed")],
               "max_excerpt_chars_overall": max(r["max_excerpt_chars"] for r in rows), "quote_limit_chars": 200,
               "requests": cl.n}
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "used-files-results.json").write_text(json.dumps({"schema_version": "adp-used-files-audit/v1", "summary": summary, "versions": rows}, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
