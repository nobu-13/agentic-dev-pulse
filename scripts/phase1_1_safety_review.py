#!/usr/bin/env python3
"""Safety review data (read only): for each reviewed version, the safety-relevant lines of the official CHANGELOG section and whether a claim cites them.

Input: the official CHANGELOG.md of awslabs/aidlc-workflows at each version's pinned tag commit (fetched by the caller into a directory, one
file per version, for example cl/v2.11.1.md). The commit is read from the approved record (source_metadata.provenance.tag_commit_sha) and
the evidence line numbers refer to that file. Nothing is run and nothing is written except the printed report.
A "not cited" line is a candidate for the reader to check. It is not proof of an omission, and a cited line can still lose a condition.
Usage: python3 scripts/phase1_1_safety_review.py CL_DIR [--json]
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VERSIONS = [("tag", "v2.1.6"), ("tag", "v2.2.0"), ("release", "v2.7.0"), ("release", "v2.8.1"), ("release", "v2.11.0"), ("release", "v2.11.1"),
            ("release", "v2.11.2"), ("release", "v2.11.3"), ("release", "v2.11.4"), ("release", "v2.11.5"), ("release", "v2.12.0")]
TRIGGERS = re.compile(r"(CVE|\bpin(ned|ning)?\b|Guard Policy|\bpush|recursive|\bdelet|\bpurg|\.env\b|--allow-root|--force|credential|exit code|"
                      r"AIDLC_[A-Z_]+|environment variable|security|unattended|\bBreaking\b|\bUpgrade\b|default)", re.I)


def section_range(lines, version):
    start = next((i for i, l in enumerate(lines) if re.match(r"^## \[?%s\]?" % re.escape(version.lstrip("v")), l)), None)
    if start is None:
        return None
    end = next((j for j in range(start + 1, len(lines)) if lines[j].startswith("## ")), len(lines))
    return start, end


def review(cl_dir):
    out = []
    for kind, v in VERSIONS:
        rec = json.loads((ROOT / "data/site-data/updates" / ("aidlc-%s-%s.json" % (kind, v))).read_text(encoding="utf-8"))["record"]
        lines = (Path(cl_dir) / (v + ".md")).read_text(encoding="utf-8").split("\n")
        rng = section_range(lines, v)
        cited = {}
        for e in rec["evidence_references"]:
            if e.get("path") == "CHANGELOG.md" and e.get("line_start"):
                for n in range(e["line_start"], (e.get("line_end") or e["line_start"]) + 1):
                    cited.setdefault(n, set()).add(e["ref_id"])
        claims_by_ref = {}
        for c in rec["claims"]:
            for r in c.get("evidence_refs") or []:
                claims_by_ref.setdefault(r, []).append(c["claim_id"])
        rows = []
        for i in range(rng[0], rng[1]):
            l = lines[i].strip()
            if l and TRIGGERS.search(l):
                n = i + 1
                cl = sorted({c for r in cited.get(n, ()) for c in claims_by_ref.get(r, [])})
                rows.append({"line": n, "text": l[:200], "cited_by_claims": cl})
        out.append({"version": v, "section_lines": [rng[0] + 1, rng[1]], "claims": len(rec["claims"]), "safety_lines": rows,
                    "not_cited": sum(1 for r in rows if not r["cited_by_claims"])})
    return out


if __name__ == "__main__":
    res = review(sys.argv[1])
    if "--json" in sys.argv:
        print(json.dumps(res, ensure_ascii=False, indent=1))
    else:
        for r in res:
            print("%s section lines %s-%s, %d claims, %d trigger lines, %d not cited" % (r["version"], r["section_lines"][0], r["section_lines"][1],
                                                                                       r["claims"], len(r["safety_lines"]), r["not_cited"]))
