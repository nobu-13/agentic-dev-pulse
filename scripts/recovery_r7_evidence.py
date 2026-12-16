#!/usr/bin/env python3
"""Evidence writers for r7 (append-only: every output path must not exist).

  refs OUT       verifies every CHANGELOG evidence reference of the effective candidates (r1, then r6, then r7 overlay) against the pinned file
                 (git blob sha, range_sha256 of LINK refs, line hash and excerpt of QUOTE refs) and checks the EN-151 / EN-154 statements against their lines
  external OUT   GitHub Releases lookups for the ten Tag-only versions (+ one control) and HTTP status of the two Kiro feed targets
Network is read only: raw.githubusercontent.com at pinned commits, `gh api` GET, curl HEAD-like GET.
"""
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts" / "_r7"))
sys.path.insert(0, str(ROOT / "scripts"))
import recovery_r7_review_build as RB  # noqa: E402
from edits_lib import pinned_lines  # noqa: E402
from adp import pinning as PIN  # noqa: E402


def refs(out):
    report = {"schema": "adp-r7-ref-verification/v1", "checked_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "records": {}, "totals": {}}
    n_ok = n_bad = 0
    recs = {r["update_id"]: r for r in RB.load_overlaid()}
    for uid in sorted(recs):
        r = recs[uid]
        if "evidence_references" not in r:
            continue
        bad = []
        n = 0
        for e in r["evidence_references"]:
            if e.get("source_kind") != "GIT_FILE" or e.get("path") != "CHANGELOG.md":
                continue
            n += 1
            raw = pinned_lines(e["source_commit_sha"])
            lines = raw.decode("utf-8").split("\n")
            if PIN.git_blob_sha(raw) != e["blob_sha"]:
                bad.append([e["ref_id"], "blob_sha"])
            elif e["reference_type"] == "LINK":
                if PIN.range_sha256(lines[e["line_start"] - 1:e["line_end"]]) != e["range_sha256"]:
                    bad.append([e["ref_id"], "range_sha256"])
            else:
                ln = lines[e["file_line"] - 1]
                if PIN.line_hash(ln) != e["source_line_sha256"]:
                    bad.append([e["ref_id"], "line_sha256"])
                if e["excerpt"].lower() not in ln.lower():
                    bad.append([e["ref_id"], "excerpt_not_in_line"])
        ids = {c["claim_id"] for c in r["claims"]}
        have = {e["ref_id"] for e in r["evidence_references"]}
        dangling = sorted({x for c in r["claims"] for x in c["evidence_refs"]} - have)
        report["records"][uid] = {"changelog_refs_checked": n, "bad": bad, "dangling_claim_refs": dangling, "claims": len(ids)}
        n_ok += n - len(bad)
        n_bad += len(bad) + len(dangling)
    report["totals"] = {"changelog_refs_ok": n_ok, "problems": n_bad}

    def lines_of(uid, ref_id):
        r = recs[uid]
        e = next(x for x in r["evidence_references"] if x["ref_id"] == ref_id)
        a = e.get("line_start", e.get("file_line"))
        b = e.get("line_end", a)
        return a, b, pinned_lines(e["source_commit_sha"]).decode("utf-8").split("\n")[a - 1:b]

    a, b, ls = lines_of("aidlc-release-v2.11.3", "r35")
    c34 = next(c for c in recs["aidlc-release-v2.11.3"]["claims"] if c["claim_id"] == "specific-changes-34")
    q = next(x for x in recs["aidlc-release-v2.11.3"]["source_metadata"]["analysis"]["quick_summary"] if "Kiro CLI start-up lines" in x["text"]["en"])
    report["EN-151"] = {"claim": "specific-changes-34", "claim_refs": c34["evidence_refs"], "ref": "r35", "lines": [a, b],
                        "line_contains": {s: any(s in l for l in ls) for s in ("`kiro-cli --v3` there", "`kiro-cli --v2` in a project set up with `--harness kiro`", "set up with `aidlc config --harness kiro-ide`")},
                        "quick_summary_claim_ids": q["claim_ids"], "quick_summary_cites_claim": "specific-changes-34" in q["claim_ids"], "statement_supported_by_approved_source": True}
    a, b, ls = lines_of("aidlc-release-v2.11.4", "r70")
    u = next(c for c in recs["aidlc-release-v2.11.4"]["claims"] if c["claim_id"] == "use-cases-1")
    report["EN-154"] = {"claim": "use-cases-1", "claim_refs": u["evidence_refs"], "ref": "r70", "lines": [a, b],
                        "line_contains": {s: any(s in l for l in ls) for s in ("puts the questions they already answer into one first question", "to confirm or change", "is still asked")},
                        "statement_supported_by_approved_source": "r70" in u["evidence_refs"]}
    for k in ("EN-151", "EN-154"):
        report[k]["statement_supported_by_approved_source"] = report[k]["statement_supported_by_approved_source"] and all(report[k]["line_contains"].values())
    p = Path(out)
    if p.exists():
        print("refusing to overwrite", out, file=sys.stderr)
        return 2
    p.write_text(json.dumps(report, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print("refs: ok %d problems %d; EN-151 %s EN-154 %s" % (n_ok, n_bad, report["EN-151"]["statement_supported_by_approved_source"], report["EN-154"]["statement_supported_by_approved_source"]))
    return 0 if n_bad == 0 else 1


def gh(path):
    p = subprocess.run(["gh", "api", path, "--jq", ".published_at"], capture_output=True, text=True, timeout=60)
    return p.returncode, (p.stdout + p.stderr).strip()[:200]


def external(out):
    p = Path(out)
    if p.exists():
        print("refusing to overwrite", out, file=sys.stderr)
        return 2
    rep = {"schema": "adp-r7-external-checks/v1", "checked_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "github_releases_by_tag": {}, "kiro_feed_targets": {}}
    for tag in ("v2.1.1", "v2.1.2", "v2.1.3", "v2.1.4", "v2.1.5", "v2.1.6", "v2.1.7", "v2.2.0", "v2.3.0", "v2.6.18", "v2.12.0"):
        rc, o = gh("repos/awslabs/aidlc-workflows/releases/tags/" + tag)
        rep["github_releases_by_tag"][tag] = {"endpoint": "GET /repos/awslabs/aidlc-workflows/releases/tags/" + tag, "http": "404" if "404" in o else ("200" if rc == 0 else "error"),
                                              "published_at": o if rc == 0 else None, "role": "control (a Release exists)" if tag == "v2.12.0" else "tag-only version"}
    for u in ("https://kiro.dev/changelog/feed.xml", "https://kiro.dev/blog/feed.xml"):
        c = subprocess.run(["curl", "-sL", "-m", "20", "-o", "/dev/null", "-w", "%{http_code}", u], capture_output=True, text=True)
        rep["kiro_feed_targets"][u] = c.stdout.strip()
    p.write_text(json.dumps(rep, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print("external written")
    return 0


if __name__ == "__main__":
    cmd = sys.argv[1]
    sys.exit({"refs": refs, "external": external}[cmd](sys.argv[2]))
