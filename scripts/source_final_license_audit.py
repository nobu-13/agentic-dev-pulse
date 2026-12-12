#!/usr/bin/env python3
"""WP1 (source-eligibility-final): per-version license audit of the 34 AI-DLC publication candidates.

Read only. Uses the GitHub REST API through `gh api` (GET only). For each version the PINNED commit SHA from the Inventory snapshot is used,
never the license of today's default branch. One recursive tree request per commit, one blob request per distinct blob SHA of a license-like
file (identical blob SHAs are fetched once). Limits: >= MIN_INTERVAL_S between requests, stop when the remaining primary quota is low,
honour Retry-After on 403/429 (bounded), a request that cannot be completed makes the version RETRIEVAL_FAILED (never guessed).

Output: only hashes, sizes, classifications and short facts. No license text or other source text is stored.

Usage: python3 scripts/source_final_license_audit.py --snapshot <inventory snapshot> --out <dir>
"""
import argparse
import base64
import hashlib
import json
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

REPO = "awslabs/aidlc-workflows"
SNAPSHOT_SHA256 = "4bb07d976a7f1cc4528866f8fbf90075d6294684a93aba0b76eac6341a4b283b"
MIT0_URL = "https://raw.githubusercontent.com/spdx/license-list-data/main/text/MIT-0.txt"
MIN_INTERVAL_S = 1.0
MIN_REMAINING = 200
MAX_RETRY_AFTER_S = 120
MAX_BLOB_BYTES = 200_000
LICENSE_LIKE = re.compile(r"(^|/)(licen[sc]e[^/]*|copying[^/]*|notice[^/]*|third[-_ ]?party[^/]*|attribution[^/]*|patents[^/]*|copyright[^/]*|unlicense[^/]*|authors)$", re.I)
CLASSES = ("MIT_0_CONFIRMED", "DIFFERENT_LICENSE", "LICENSE_NOT_FOUND", "SCOPE_UNCLEAR", "RETRIEVAL_FAILED")


class Retrieval(Exception):
    pass


class Client:
    def __init__(self, sleep=time.sleep, run=subprocess.run):
        self.n, self.last, self.remaining, self.sleep, self.run = 0, 0.0, None, sleep, run
        self.log = []

    def get(self, path):
        for attempt in range(3):
            wait = MIN_INTERVAL_S - (time.monotonic() - self.last)
            if wait > 0:
                self.sleep(wait)
            if self.remaining is not None and self.remaining < MIN_REMAINING:
                raise Retrieval("RATE_QUOTA_LOW (%s remaining)" % self.remaining)
            p = self.run(["gh", "api", "-i", "-X", "GET", path], capture_output=True, text=True)
            self.last = time.monotonic()
            self.n += 1
            head, _, body = p.stdout.replace("\r\n", "\n").partition("\n\n")
            lines = head.split("\n")
            m = re.match(r"HTTP/\S+\s+(\d+)", lines[0]) if lines and lines[0] else None
            if not m:
                raise Retrieval("NO_HTTP_RESPONSE")
            status = int(m.group(1))
            hdr = {}
            for ln in lines[1:]:
                if ":" in ln:
                    k, v = ln.split(":", 1)
                    hdr[k.strip().lower()] = v.strip()
            if "x-ratelimit-remaining" in hdr:
                self.remaining = int(hdr["x-ratelimit-remaining"])
            self.log.append({"path": re.sub(r"\?.*", "", path)[:90], "status": status})
            if status in (403, 429):
                ra = hdr.get("retry-after")
                if ra and ra.isdigit() and int(ra) <= MAX_RETRY_AFTER_S and attempt < 2:
                    self.sleep(int(ra))
                    continue
                if hdr.get("x-ratelimit-remaining") == "0":
                    raise Retrieval("PRIMARY_RATE_LIMIT_EXHAUSTED")
                raise Retrieval("HTTP_%d (secondary limit or forbidden)" % status)
            if status >= 500 and attempt < 2:
                self.sleep(2 * (attempt + 1))
                continue
            return status, (json.loads(body) if body.strip().startswith(("{", "[")) else None)
        raise Retrieval("RETRIES_EXHAUSTED")


def norm(text):
    """Whitespace-collapsed license body. The preamble (title and copyright line) before "Permission is hereby granted" is dropped when it has
    at most 3 non-blank lines and every line is the MIT-0 title or a copyright line; those are the only parts that differ between MIT-0 files.
    A different preamble (extra clauses) is kept, so the text then differs from the reference."""
    lines = [ln.strip() for ln in text.replace("\r\n", "\n").split("\n") if ln.strip()]
    idx = next((i for i, ln in enumerate(lines) if ln.lower().startswith("permission is hereby granted")), None)
    if idx is not None and idx <= 3 and all(re.match(r"^(mit no attribution|copyright\b.*)$", ln, re.I) for ln in lines[:idx]):
        lines = lines[idx:]
    return re.sub(r"\s+", " ", " ".join(lines)).strip()


def fetch_mit0_reference(opener=urllib.request.urlopen):
    with opener(MIT0_URL, timeout=30) as r:  # noqa: S310 (fixed https URL)
        txt = r.read().decode("utf-8")
    return norm(txt), hashlib.sha256(norm(txt).encode()).hexdigest()


def classify_text(text, ref_norm):
    """(kind, detail). Kind in MIT-0_TEXT_IDENTICAL, MIT, APACHE-2.0, OTHER. Heuristic markers only for the non-MIT-0 kinds (INFERENCE)."""
    n = norm(text)
    if n == ref_norm:
        return "MIT-0_TEXT_IDENTICAL"
    low = text.lower()
    if "apache license" in low and "version 2.0" in low:
        return "APACHE-2.0"
    if "permission is hereby granted" in low and "the above copyright notice and this permission notice shall be included" in low:
        return "MIT"
    return "OTHER"


def copyright_line(text):
    for ln in text.replace("\r\n", "\n").split("\n"):
        if re.match(r"^\s*copyright\b", ln, re.I):
            return ln.strip()[:120]
    return None


def fetch_blob(cl, sha, cache, max_bytes=MAX_BLOB_BYTES):
    if sha in cache:
        return cache[sha]
    st, js = cl.get("repos/%s/git/blobs/%s" % (REPO, sha))
    if st != 200 or not js:
        raise Retrieval("BLOB_HTTP_%s" % st)
    if js.get("size", 0) > max_bytes:
        cache[sha] = {"size": js.get("size"), "kind": "OTHER", "skipped": "TOO_LARGE", "sha256": None, "copyright": None}
        return cache[sha]
    raw = base64.b64decode(js["content"]) if js.get("encoding") == "base64" else js["content"].encode()
    text = raw.decode("utf-8", "replace")
    return cache.setdefault(sha, {"size": len(raw), "sha256": hashlib.sha256(raw).hexdigest(), "copyright": copyright_line(text), "_text": text, "_raw": raw})


def audit_version(cl, v, ref_norm, cache):
    commit = v["commit_sha"]
    out = {"version": v["version"], "classification_in_inventory": v["classification"], "has_release": v["has_release"], "commit_sha": commit,
           "release_published_at": v["published_at"], "changelog_state": v["changelog"]["state"]}
    try:
        st, tree = cl.get("repos/%s/git/trees/%s?recursive=1" % (REPO, commit))
        if st != 200 or not tree:
            raise Retrieval("TREE_HTTP_%s" % st)
        out["tree_truncated"] = bool(tree.get("truncated"))
        entries = [e for e in tree["tree"] if e["type"] == "blob"]
        out["blob_count"] = len(entries)
        names = {e["path"]: e["sha"] for e in entries}
        out["root_files_of_interest"] = {p: names[p] for p in ("CHANGELOG.md", "README.md") if p in names}
        found = [e for e in entries if LICENSE_LIKE.search(e["path"])]
        root = [e for e in found if "/" not in e["path"]]
        extra = [e for e in found if "/" in e["path"]]
        lic = [e for e in root if re.match(r"^(licen[sc]e|copying|unlicense)", e["path"], re.I)]
        files = []
        for e in found:
            b = fetch_blob(cl, e["sha"], cache)
            kind = b.get("kind") or classify_text(b["_text"], ref_norm)
            b.setdefault("kind", kind)
            files.append({"path": e["path"], "blob_sha": e["sha"], "location": "root" if "/" not in e["path"] else "subpath", "size": b["size"],
                          "license_kind": kind, "copyright_line": b["copyright"], "sha256": b["sha256"]})
        out["license_like_files"] = files
        out["root_license"] = ({"path": lic[0]["path"], "blob_sha": lic[0]["sha"]} if lic else None)
        out["additional_license_files"] = [f for f in files if f["location"] == "subpath"]
        out["notice_like_root_files"] = [f["path"] for f in files if f["location"] == "root" and not re.match(r"^(licen[sc]e|copying|unlicense)", f["path"], re.I)]
        if tree.get("truncated"):
            raise Retrieval("TREE_TRUNCATED")
        if not lic:
            out["result"], out["reason"] = "LICENSE_NOT_FOUND", "no LICENSE/COPYING file at the repository root of this commit"
        else:
            rl = next(f for f in files if f["path"] == lic[0]["path"])
            out["license_type"] = rl["license_kind"]
            if rl["license_kind"] != "MIT-0_TEXT_IDENTICAL":
                out["result"], out["reason"] = "DIFFERENT_LICENSE", "root LICENSE text is not identical to MIT-0 (kind=%s)" % rl["license_kind"]
            elif out["additional_license_files"] or out["notice_like_root_files"]:
                kinds = sorted({f["license_kind"] for f in files if f["path"] != lic[0]["path"]})
                out["result"] = "SCOPE_UNCLEAR"
                out["reason"] = "root LICENSE is MIT-0, but additional license/notice files exist (%d, kinds %s): scope per path is not settled" % (len(files) - 1, ",".join(kinds))
            else:
                out["result"], out["reason"] = "MIT_0_CONFIRMED", "root LICENSE text identical to MIT-0 (copyright line aside); no other license/notice file at this commit"
    except Retrieval as e:
        out["result"], out["reason"] = "RETRIEVAL_FAILED", str(e)
    return out


def metadata_usability(r, v):
    """Separate from the license result. Facts (version, tag commit, release date/url) come from GitHub metadata, not from repository files."""
    return {"basis": "GitHub-held factual metadata (tag name, commit SHA, release date, URL) under GitHub terms; NOT derived from the repository license",
            "license_result_is_not_the_deciding_input": True,
            "metadata_fields_available": ["version", "commit_sha"] + (["release_url", "published_at"] if v["has_release"] else []),
            "assessment": "NOT_DEPENDENT_ON_LICENSE_RESULT",
            "note": "License result %s does not by itself make the factual metadata unusable (INFERENCE; human decision at formal enabling)" % r["result"]}


def render_md(res):
    rows = ["# AI-DLC 34 版 ライセンス確認結果(WP1)", "",
            "生成: `scripts/source_final_license_audit.py`(読み取り専用、固定コミット単位)。ラベル: VERIFIED(GitHub REST API の応答から機械的に判定)。",
            "今日の main の LICENSE は過去版に適用していない。ライセンス全文は保存していない(hash と分類のみ)。", "",
            "| Version | 種別 | commit | LICENSE blob | 型 | 追加 license/NOTICE | 判定 |", "|---|---|---|---|---|---|---|"]
    for r in res["versions"]:
        rl = r.get("root_license")
        rows.append("| %s | %s | `%s` | %s | %s | %s | **%s** |" % (
            r["version"], "Release" if r["has_release"] else "Tag-only", r["commit_sha"][:12], ("`%s`" % rl["blob_sha"][:12]) if rl else "-",
            r.get("license_type", "-"), len(r.get("additional_license_files", [])) + len(r.get("notice_like_root_files", [])), r["result"]))
    rows += ["", "## 集計", ""] + ["- %s: %d" % (k, n) for k, n in res["summary"]["by_result"].items()]
    rows += ["", "## 判定の理由(版ごと)", ""] + ["- %s: %s" % (r["version"], r["reason"]) for r in res["versions"]]
    return "\n".join(rows) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--snapshot", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    raw = Path(a.snapshot).read_bytes()
    if hashlib.sha256(raw).hexdigest() != SNAPSHOT_SHA256:
        print("snapshot sha256 mismatch", file=sys.stderr)
        return 2
    snap = json.loads(raw)
    vs = [v for v in snap["versions"] if v["classification"] in ("FORMAL_RELEASE", "TAG_ONLY_FORMAL_CANDIDATE")]
    assert len(vs) == 34, len(vs)
    ref_norm, ref_sha = fetch_mit0_reference()
    cl, cache, results = Client(), {}, []
    for v in sorted(vs, key=lambda x: [int(n) for n in re.findall(r"\d+", x["version"])]):
        r = audit_version(cl, v, ref_norm, cache)
        if v["changelog"]["state"] != "SECTION_FOUND":
            r["metadata_only"] = True
            r["metadata_usability"] = metadata_usability(r, v)
        results.append(r)
    by = {}
    for r in results:
        by[r["result"]] = by.get(r["result"], 0) + 1
    res = {"schema_version": "adp-license-audit/v1", "repo": REPO, "snapshot_sha256": SNAPSHOT_SHA256, "mit0_reference": {"url": MIT0_URL, "normalized_sha256": ref_sha},
           "method": "GET git/trees/<commit>?recursive=1 and GET git/blobs/<sha> (distinct blobs once); no default-branch license applied",
           "requests": {"count": cl.n, "min_interval_s": MIN_INTERVAL_S, "remaining_at_end": cl.remaining, "distinct_license_blobs": len(cache)},
           "summary": {"total": len(results), "by_result": by}, "versions": results}
    for r in results:  # never persist any text
        for f in r.get("license_like_files", []):
            f.pop("_text", None)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "license-results.json").write_text(json.dumps(res, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
    (out / "license-results.md").write_text(render_md(res), encoding="utf-8")
    print(json.dumps(res["summary"]), "requests", cl.n)
    return 0


if __name__ == "__main__":
    sys.exit(main())
