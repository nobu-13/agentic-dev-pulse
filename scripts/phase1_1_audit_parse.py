#!/usr/bin/env python3
"""Structured parser for the two Phase 1.1 independent audit reports (private inputs).

The originals (JA 310 findings, EN 220 findings) are NEVER stored in this repository. They are read from a directory given by
`--inputs` or the env var ADP_AUDIT_INPUTS (default /projects/sandbox/audit-inputs). The output holds only structure: id, severity,
confidence, target URL, version or original per-article id, a short location pointer, line range, and SHA-256 of the finding block
and of each field. No finding text is copied.

Usage:
  python3 scripts/phase1_1_audit_parse.py check [--inputs DIR]          # verify counts, gaps, truncation; exit 1 on any problem
  python3 scripts/phase1_1_audit_parse.py write [--inputs DIR] [--out F] # also write the structured JSON

Only section 7 (the finding inventory) is parsed. Duplicated per-article score tables (section 5) and stray non-finding lines inside the
inventory (for example a horizontal rule plus a trailing note and a version sub-heading after JA-038) are not part of any finding block:
a block ends at the first line that is a heading, a horizontal rule, or a line after the last required field.
"""
import argparse
import hashlib
import json
import os
import re
import sys
from pathlib import Path

PARSER_VERSION = "1.0.0"
DEFAULT_INPUTS = "/projects/sandbox/audit-inputs"
ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUT = ROOT / "docs" / "evidence" / "phase-1.1" / "content-quality-hardening" / "audit-parse-result.json"
LOCATION_MAX = 80

SEVERITIES = ("HIGH", "MEDIUM", "LOW", "SUGGESTION")

JA_FILE = "FINAL_REPORT_JA.md"
EN_FILE = "adp-en-audit-2026-12-12.md"

JA_HEAD = re.compile(r"^### (JA-\d{3})（([A-Z]+)）\s*$")
EN_HEAD = re.compile(r"^### (EN-\d{3}) — ([A-Z]+) — (.+?)\s*$")
JA_FIELD = re.compile(r"^- ([^:：]+)[:：]\s?(.*)$")
EN_FIELD = re.compile(r"^- \*\*([^*]+?):\*\*\s?(.*)$")

JA_REQUIRED = ["対象URL・Version", "該当箇所", "現在の記述", "問題点", "読者が誤解する可能性", "根拠となるEvidence", "日本語の修正案", "Severity", "Confidence"]
EN_REQUIRED = ["Target URL / version", "Location", "Current wording", "Issue", "Potential reader misunderstanding", "Supporting evidence",
               "Proposed English correction", "Severity / Confidence"]
JA_LAST = "Confidence"
EN_LAST = "Severity / Confidence"

SEC_START = {"JA": re.compile(r"^## 7\."), "EN": re.compile(r"^## 7\.")}
SEC_END = re.compile(r"^## \d+\.")
URL_RE = re.compile(r"https?://[^\s（）()]+")
ORIG_ID_RE = re.compile(r"元ID\s*([A-Z]\d{2}-\d{3})")


def extract_ids(text, prefix):
    """Distinct finding numbers of `prefix` (JA or EN) anywhere in `text`, as sorted strings like 'JA-001'.

    Neither side may touch an ASCII letter or digit, so 'XJA-001' and 'JA-0011' are not counted, but a Japanese character may follow.
    """
    pat = re.compile(r"(?<![A-Za-z0-9])" + re.escape(prefix) + r"-(\d{3})(?!\d)")
    return sorted({prefix + "-" + n for n in pat.findall(text)})


def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _section_lines(lines, lang):
    start = None
    for i, ln in enumerate(lines):
        if start is None and SEC_START[lang].match(ln):
            start = i
        elif start is not None and SEC_END.match(ln):
            return start + 1, i
    if start is None:
        raise ValueError("%s: section 7 not found" % lang)
    return start + 1, len(lines)


def _split_blocks(lines, lang, head_re):
    """Yield (start_idx, end_idx_exclusive_raw, match) for every finding heading inside section 7."""
    s, e = _section_lines(lines, lang)
    heads = [(i, head_re.match(lines[i])) for i in range(s, e) if lines[i].startswith("### " + lang + "-")]
    out = []
    for n, (i, m) in enumerate(heads):
        nxt = heads[n + 1][0] if n + 1 < len(heads) else e
        out.append((i, nxt, m))
    return out, heads


def _trim_block(lines, start, end, lang):
    """Return (last_line_idx_inclusive, stray_lines). A block ends at the last required field's end, before a rule or sub-heading."""
    field_re = JA_FIELD if lang == "JA" else EN_FIELD
    last = JA_LAST if lang == "JA" else EN_LAST
    stop = end
    for i in range(start + 1, end):
        ln = lines[i]
        if ln.startswith("#") or ln.strip() == "---":
            stop = i
            break
    # trailing blank lines are not part of the block
    k = stop
    while k > start + 1 and not lines[k - 1].strip():
        k -= 1
    # lines after the closing field that are not continuation of a field are stray
    stray = [i + 1 for i in range(start + 1, end) if i >= k and lines[i].strip()]
    return k, stray


def _fields(lines, start, end, lang):
    field_re = JA_FIELD if lang == "JA" else EN_FIELD
    fields, order, cur = {}, [], None
    for i in range(start + 1, end):
        m = field_re.match(lines[i])
        if m:
            cur = m.group(1).strip()
            fields.setdefault(cur, []).append(m.group(2))
            order.append(cur)
        elif cur is not None and lines[i].strip():
            fields[cur].append(lines[i])
    return {k: "\n".join(v).strip() for k, v in fields.items()}, order


def _short(text, n=LOCATION_MAX):
    t = " ".join(text.split())
    return t if len(t) <= n else t[: n - 1] + "…"


def parse_text(text, lang):
    """Parse one report. Returns {'findings': [...], 'problems': [...], 'stray': [...]}."""
    lines = text.split("\n")
    head_re = JA_HEAD if lang == "JA" else EN_HEAD
    required = JA_REQUIRED if lang == "JA" else EN_REQUIRED
    blocks, heads = _split_blocks(lines, lang, head_re)
    problems, stray_all, findings, seen = [], [], [], {}
    for i, nxt, m in blocks:
        if not m:
            problems.append("line %d: malformed finding heading" % (i + 1))
            continue
        fid, sev = m.group(1), m.group(2)
        if fid in seen:
            problems.append("%s: duplicate id (lines %d and %d)" % (fid, seen[fid], i + 1))
            continue
        seen[fid] = i + 1
        end, stray = _trim_block(lines, i, nxt, lang)
        for ln in stray:
            stray_all.append({"after": fid, "line": ln})
        fields, order = _fields(lines, i, end, lang)
        missing = [r for r in required if r not in fields]
        empty = [r for r in required if r in fields and not fields[r]]
        # Empty values exist in the source itself (blank after the label). They are recorded, not treated as truncation:
        # truncation means a missing required field or a missing closing Severity/Confidence field.
        if missing:
            problems.append("%s: missing fields %s" % (fid, missing))
        if sev not in SEVERITIES:
            problems.append("%s: unknown severity %s" % (fid, sev))
        rec = {"id": fid, "severity": sev, "line_start": i + 1, "line_end": end,
               "block_sha256": sha("\n".join(lines[i:end]).rstrip()),
               "field_sha256": {k: sha(v) for k, v in sorted(fields.items())}, "source_empty_fields": empty}
        if lang == "JA":
            tgt = fields.get("対象URL・Version", "")
            conf = fields.get("Confidence", "")
            if fields.get("Severity") and fields["Severity"] != sev:
                problems.append("%s: heading severity %s differs from Severity field %s" % (fid, sev, fields["Severity"]))
            u, o = URL_RE.search(tgt), ORIG_ID_RE.search(tgt)
            rec.update({"confidence": conf, "target_url": u.group(0) if u else None, "original_id": o.group(1) if o else None,
                        "location": _short(fields.get("該当箇所", ""))})
            if not u:
                problems.append("%s: no target URL" % fid)
        else:
            tgt = fields.get("Target URL / version", "")
            sc = fields.get("Severity / Confidence", "")
            parts = [p.strip() for p in sc.split("/")]
            if len(parts) != 2:
                problems.append("%s: cannot read Severity / Confidence" % fid)
            else:
                if parts[0] != sev:
                    problems.append("%s: heading severity %s differs from field %s" % (fid, sev, parts[0]))
            u = URL_RE.search(tgt)
            rec.update({"confidence": parts[1] if len(parts) == 2 else None, "target_url": u.group(0) if u else None,
                        "scope": _short(m.group(3)), "location": _short(fields.get("Location", ""))})
            if not u:
                problems.append("%s: no target URL" % fid)
        findings.append(rec)
    return {"findings": findings, "problems": problems, "stray": stray_all, "heading_count": len(heads)}


def completeness(findings, prefix, expected):
    """Check ids prefix-001..expected are present exactly once and in order."""
    want = ["%s-%03d" % (prefix, n) for n in range(1, expected + 1)]
    got = [f["id"] for f in findings]
    problems = []
    if len(set(got)) != len(got):
        problems.append("duplicate ids present")
    gaps = sorted(set(want) - set(got))
    extra = sorted(set(got) - set(want))
    if gaps:
        problems.append("gaps: %s" % gaps[:10])
    if extra:
        problems.append("unexpected ids: %s" % extra[:10])
    if got != sorted(got):
        problems.append("ids are not in ascending order")
    return problems


def severity_counts(findings):
    return {s: sum(1 for f in findings if f["severity"] == s) for s in SEVERITIES}


def run(inputs_dir, expected_ja=310, expected_en=220):
    d = Path(inputs_dir)
    result = {"schema": "adp-phase1.1-audit-parse/v1", "parser_version": PARSER_VERSION, "inputs": {}, "problems": []}
    for lang, fname, prefix, exp in (("JA", JA_FILE, "JA", expected_ja), ("EN", EN_FILE, "EN", expected_en)):
        raw = (d / fname).read_bytes()
        text = raw.decode("utf-8")
        r = parse_text(text, lang)
        probs = list(r["problems"]) + completeness(r["findings"], prefix, exp)
        if len(r["findings"]) != exp:
            probs.append("expected %d findings, parsed %d" % (exp, len(r["findings"])))
        if r["heading_count"] != exp:
            probs.append("expected %d finding headings in section 7, found %d" % (exp, r["heading_count"]))
        result["inputs"][lang] = {"file": fname, "size": len(raw), "sha256": hashlib.sha256(raw).hexdigest(), "count": len(r["findings"]),
                                  "severity_counts": severity_counts(r["findings"]), "non_finding_lines_ignored": r["stray"],
                                  "findings": r["findings"]}
        result["problems"] += ["%s: %s" % (lang, p) for p in probs]
    result["status"] = "PASS" if not result["problems"] else "FAIL"
    return result


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=["check", "write"])
    ap.add_argument("--inputs", default=os.environ.get("ADP_AUDIT_INPUTS", DEFAULT_INPUTS))
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    a = ap.parse_args(argv)
    res = run(a.inputs)
    for lang, v in res["inputs"].items():
        print("%s: %d findings, severity %s, non-finding lines ignored %d, sha256 %s" % (lang, v["count"], v["severity_counts"], len(v["non_finding_lines_ignored"]), v["sha256"][:12]))
    for p in res["problems"]:
        print("PROBLEM:", p)
    print("status", res["status"])
    if a.cmd == "write" and res["status"] == "PASS":
        try:
            with open(a.out, "x", encoding="utf-8") as f:  # exclusive create: registered Evidence is never overwritten, write a new file name instead
                f.write(json.dumps(res, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n")
        except FileExistsError:
            print("refused: %s exists; Evidence is never overwritten, choose a new --out" % a.out)
            return 1
        print("wrote", a.out)
    return 0 if res["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
