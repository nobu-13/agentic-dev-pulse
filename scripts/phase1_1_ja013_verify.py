#!/usr/bin/env python3
"""Independent re-verification of JA-013 (aidlc-release-v2.11.5, evidence reference r1, CHANGELOG.md:L6-L8 @30d674e).

Recomputes range_sha256 from a clone of awslabs/aidlc-workflows (git objects only, no network use by this script) under the project
definition and under plain definitions, checks blob SHA, line range, newline convention, encoding and trailing newline, tests every
(start, end) pair in L1..L45 under both definitions (the JA reviewer's search), and checks the whole LINK population of the registered
records. Reads nothing from the private audit originals.

Usage:
  git clone https://github.com/awslabs/aidlc-workflows.git /tmp/adp_up
  python3 scripts/phase1_1_ja013_verify.py --upstream /tmp/adp_up [--out docs/evidence/.../ja-013-reproduction-r3.json]
Exit 0 and a classification are written when the computations ran. Exit 2 if the upstream clone cannot supply the pinned objects.
"""
import argparse
import glob
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from adp import pinning as PIN  # noqa: E402

PINNED = "30d674ed196c7051222130ce344bf513c82eff2b"
PATH = "CHANGELOG.md"
RECORD, REF_ID, START, END = "aidlc-release-v2.11.5", "r1", 6, 8
STORED = "348f3469c9b39de301077ec8f4028404fa5427ee6e64f963cc9524b749b79db3"
BLOB = "b3c43106fee7f61059d694e47f7d94497fcf907b"
DEFAULT_OUT = ROOT / "docs" / "evidence" / "phase-1.1" / "content-quality-hardening" / "ja-013-reproduction-r3.json"


def sha(b):
    return hashlib.sha256(b if isinstance(b, bytes) else b.encode("utf-8")).hexdigest()


def git(up, *args):
    return subprocess.run(["git", "-C", str(up)] + list(args), capture_output=True, check=True).stdout


def blob_bytes(up, commit, path):
    return git(up, "show", "%s:%s" % (commit, path))


def git_blob_sha(raw):
    return hashlib.sha1(b"blob %d\0" % len(raw) + raw).hexdigest()


def project_def(lines):
    return sha("\n".join(t.strip() for t in lines if t.strip()))


def plain_def(lines):
    return sha("\n".join(lines))


def variants(lines):
    """Candidate definitions, each keyed by a short name. Only the first is the project definition."""
    return {
        "project_strip_drop_blank_join_LF": project_def(lines),
        "plain_join_LF": plain_def(lines),
        "plain_join_LF_trailing_LF": sha("\n".join(lines) + "\n"),
        "strip_keep_blank_join_LF": sha("\n".join(t.strip() for t in lines)),
        "drop_blank_no_strip_join_LF": sha("\n".join(t for t in lines if t.strip())),
        "drop_blank_join_LF_trailing_LF": sha("\n".join(t.strip() for t in lines if t.strip()) + "\n"),
    }


def file_facts(raw):
    text_ok = True
    try:
        raw.decode("utf-8")
    except UnicodeDecodeError:
        text_ok = False
    return {"bytes": len(raw), "utf8_valid": text_ok, "bom": raw.startswith(b"\xef\xbb\xbf"), "cr_bytes": raw.count(b"\r"),
            "crlf_pairs": raw.count(b"\r\n"), "ends_with_lf": raw.endswith(b"\n"), "lf_count": raw.count(b"\n"),
            "unicode_line_separators_other_than_lf": sum(raw.decode("utf-8", "replace").count(c) for c in "\x0b\x0c\x85\u2028\u2029")}


def search_l1_to_l45(lines):
    hits = {"project_definition": [], "plain_join_LF": [], "plain_join_LF_trailing_LF": []}
    for a in range(1, 46):
        for b in range(a, 46):
            seg = lines[a - 1:b]
            if project_def(seg) == STORED:
                hits["project_definition"].append("L%d-L%d" % (a, b))
            if plain_def(seg) == STORED:
                hits["plain_join_LF"].append("L%d-L%d" % (a, b))
            if sha("\n".join(seg) + "\n") == STORED:
                hits["plain_join_LF_trailing_LF"].append("L%d-L%d" % (a, b))
    return hits


def population(up):
    """Every LINK reference with a range_sha256 in the registered records, recomputed from the pinned commit."""
    cache, rows = {}, []
    for f in sorted(glob.glob(str(ROOT / "data" / "updates" / "*" / "*" / "data.json"))):
        d = json.load(open(f, encoding="utf-8"))
        for r in d.get("evidence_references", []):
            if r.get("reference_type") != "LINK" or not r.get("range_sha256"):
                continue
            key = (r["source_commit_sha"], r["path"])
            if key not in cache:
                try:
                    cache[key] = _lines(blob_bytes(up, *key))
                except subprocess.CalledProcessError:
                    cache[key] = None
            lines = cache[key]
            row = {"record": r.get("update_id"), "ref_id": r["ref_id"], "locator": r.get("locator")}
            if lines is None:
                row["status"] = "OBJECT_MISSING"
            else:
                seg = lines[r["line_start"] - 1:r["line_end"]]
                p, n = project_def(seg) == r["range_sha256"], plain_def(seg) == r["range_sha256"]
                row.update(status="OK", project=p, plain=n, blank_lines_in_range=sum(1 for t in seg if not t.strip()))
            rows.append(row)
    return rows


def _lines(raw):
    return PIN.raw_lines(raw)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--upstream", required=True, help="path of a clone of awslabs/aidlc-workflows")
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    a = ap.parse_args(argv)
    up = Path(a.upstream)
    try:
        raw = blob_bytes(up, PINNED, PATH)
        commit = git(up, "rev-parse", PINNED).decode().strip()
    except subprocess.CalledProcessError as e:
        print("cannot read pinned objects from", up, e)
        return 2
    lines = _lines(raw)
    seg = lines[START - 1:END]
    facts = file_facts(raw)
    vs = variants(seg)
    code_value = PIN.range_sha256(seg)
    pop = population(up)
    ok = [r for r in pop if r["status"] == "OK"]
    only_diff = [r for r in ok if not r["plain"]]
    stored_in_records = sorted({r["range_sha256"] for f in glob.glob(str(ROOT / "data" / "updates" / RECORD / "*" / "data.json"))
                                for r in json.load(open(f, encoding="utf-8")).get("evidence_references", []) if r.get("ref_id") == REF_ID})
    checks = {
        "pinned_commit_resolves": commit == PINNED,
        "blob_sha_matches_stored": git_blob_sha(raw) == BLOB,
        "stored_hash_in_registered_record": stored_in_records == [STORED],
        "code_function_equals_project_definition": code_value == vs["project_strip_drop_blank_join_LF"],
        "project_definition_reproduces_stored": vs["project_strip_drop_blank_join_LF"] == STORED,
        "plain_definition_reproduces_stored": vs["plain_join_LF"] == STORED or vs["plain_join_LF_trailing_LF"] == STORED,
        "no_cr_no_bom_utf8": facts["cr_bytes"] == 0 and not facts["bom"] and facts["utf8_valid"],
        "range_contains_blank_line": any(not t.strip() for t in seg),
        "range_blank_line_numbers": [START + i for i, t in enumerate(seg) if not t.strip()],
    }
    population_ok = all(r["project"] for r in ok) and not any(r["status"] != "OK" for r in pop)
    search = search_l1_to_l45(lines)
    # Classification. EVIDENCE_INTEGRITY_VIOLATION: stored value does not reproduce under the project definition, or the line
    # content/blob differs. SPEC_DOCUMENTATION_GAP: stored value reproduces only under the project definition and a plain
    # reader gets a different value. CONFIRMED: reproduces under a plain definition too (JA's claim would then be a real mismatch).
    if not (checks["pinned_commit_resolves"] and checks["blob_sha_matches_stored"] and checks["project_definition_reproduces_stored"] and population_ok):
        cls = "EVIDENCE_INTEGRITY_VIOLATION"
    elif checks["plain_definition_reproduces_stored"]:
        cls = "CONFIRMED"
    else:
        cls = "SPEC_DOCUMENTATION_GAP"
    out = {
        "schema": "adp-phase1.1-ja013-reproduction/v3",
        "finding": "JA-013",
        "classification": cls,
        "classification_meaning": {
            "SPEC_DOCUMENTATION_GAP": "the stored hash is correct under the project definition, the line content and blob are intact, and only an independent reader's plain definition differs",
            "EVIDENCE_INTEGRITY_VIOLATION": "the stored hash, blob or line content does not reproduce under the project definition",
            "CONFIRMED": "the mismatch reproduces under every definition tried"},
        "record": RECORD, "ref_id": REF_ID, "locator": "%s:L%d-L%d" % (PATH, START, END), "pinned_commit": PINNED, "stored_range_sha256": STORED,
        "blob_sha_recomputed": git_blob_sha(raw), "file_facts": facts,
        "lines": [{"line": START + i, "blank": not t.strip(), "chars": len(t), "sha256_of_stripped_line": sha(t.strip())} for i, t in enumerate(seg)],
        "variants": {k: {"value": v, "matches_stored": v == STORED} for k, v in vs.items()},
        "code_pinning_range_sha256": code_value,
        "search_L1_L45_matching_ranges": search,
        "checks": checks,
        "population": {"link_references_checked": len(ok), "object_missing": len(pop) - len(ok),
                       "reproduce_under_project_definition": sum(1 for r in ok if r["project"]),
                       "reproduce_under_plain_join_LF": sum(1 for r in ok if r["plain"]),
                       "references_differing_under_plain": [{k: r[k] for k in ("record", "ref_id", "locator", "blank_lines_in_range")} for r in only_diff]},
        "private_audit_inputs_read": False,
    }
    try:
        with open(a.out, "x", encoding="utf-8") as f:  # exclusive create: registered Evidence is never overwritten, write a new file name instead
            f.write(json.dumps(out, indent=1, ensure_ascii=False, sort_keys=True) + "\n")
    except FileExistsError:
        print("refused: %s exists; Evidence is never overwritten, choose a new --out" % a.out)
        return 1
    print("classification", cls)
    print(json.dumps({"checks": checks, "population": out["population"], "search": search}, indent=1, ensure_ascii=False)[:3000])
    return 0


if __name__ == "__main__":
    sys.exit(main())
