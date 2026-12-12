#!/usr/bin/env python3
"""WP7 Human Review Package for the Historical Backfill: one markdown file per version plus an index, generated deterministically
from the committed evidence under docs/evidence/phase-1/backfill-readiness/ (backfill/, wp4-rev1/ for v2.12.0, backfill/metadata-only/).
No model, no network, no clock. Nothing is approved: every entry stays REVIEW_REQUIRED and human approval is NOT_GRANTED.

Per analyzed version: final ja and en article, Quick Summary, important changes, Breaking Changes, applicability and constraints,
FACT to Evidence mapping (commit-pinned references), INFERENCE, UNKNOWN, review items, Quality Gate result, publication candidate hash.
Per Metadata-only version: facts only, the reason it is not analyzable, no analysis. Tag-only entries say that no GitHub Release exists.
Evidence excerpts are copied from the records as they are (they already respect the quote limits); no raw source bodies are read.

Usage: python3 scripts/backfill_review_package.py [--out DIR]
"""
import argparse
import hashlib
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
EV = os.path.join(ROOT, "docs", "evidence", "phase-1", "backfill-readiness")
BF = os.path.join(EV, "backfill")
REV1 = os.path.join(EV, "wp4-rev1")
DEFAULT_OUT = os.path.join(EV, "review-package")
SECTION_ORDER = ["specific_changes", "compatibility", "applicability", "constraints", "how_to_use", "aws_developer_impact",
                 "security_considerations", "use_cases", "unknowns"]
BREAKING_EN = re.compile(r"\bbreaking\b|incompatib|\bremoved?\b|no longer|deprecat|\bdrops?\b", re.I)
BREAKING_JA = re.compile(r"破壊|削除|非互換|廃止|廃止予定")
REL_EV = "../"  # review-package/ is a sibling of backfill/ and wp4-rev1/


def rj(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def sha256_file(p):
    with open(p, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def vkey(v):
    return tuple(int(x) for x in v[1:].split("."))


def clip(s, n=600):
    """Cut at a word boundary and mark the cut with an ellipsis so the reviewer knows text is missing."""
    if len(s) <= n:
        return s
    cut = s[:n].rsplit(" ", 1)[0] if " " in s[:n] else s[:n]
    return cut.rstrip() + " [...]"


def normalize(text):
    """No trailing whitespace on any line and exactly one newline at EOF (git diff --check clean)."""
    return "\n".join(l.rstrip() for l in text.split("\n")).rstrip("\n") + "\n"


def clean(s):
    """Em dashes are not used in this repository's written content; evidence text never contains them, this is a guard."""
    return str(s).replace("\u2014", "-")


def cell(s):
    return clean(s).replace("|", "\\|").replace("\n", " ")


def oneline(s):
    return clean(s).replace("\n", " ")


def rel(p):
    return os.path.relpath(p, EV).replace(os.sep, "/")


def load_notes():
    """AGENT-NOTES.md bullets split into segments that start at 'vX.Y.Z'; each segment is attached to every version it names."""
    path = os.path.join(BF, "AGENT-NOTES.md")
    segs = []
    with open(path, encoding="utf-8") as f:
        for line in f.read().splitlines():
            if not line.startswith("- "):
                continue
            for s in re.split(r"(?<=\.) (?=v\d)", line[2:].strip()):
                segs.append(s.strip())
    return segs


def notes_for(segs, v):
    pat = re.compile(r"(?<![\w.])" + re.escape(v) + r"(?![\w]|\.\d)")
    return [s for s in segs if pat.search(s)]


def load_version(v, idx, metrics, measures):
    e = idx["versions"][v]
    if e.get("base") == "wp4-rev1":
        d = REV1
        rec_path = os.path.join(REV1, "record", "aidlc-release-%s.json" % v)
        rec = rj(rec_path)["record"]
        integ = rj(os.path.join(REV1, "integration-output", "aidlc-release-%s.json" % v))
        gate = rj(os.path.join(REV1, "gate-result.json"))
        result = None
        prompts_dir = os.path.join(REV1, "prompts")
    else:
        d = os.path.join(BF, "versions", v)
        rec_path = os.path.join(d, "record.json")
        rec = rj(rec_path)
        integ = rj(os.path.join(d, "integration-output.json"))
        gate = rj(os.path.join(d, "gate-result.json"))
        result = rj(os.path.join(d, "result.json"))
        prompts_dir = os.path.join(d, "prompts")
    return {"v": v, "index": e, "dir": d, "rec_path": rec_path, "rec": rec, "integ": integ, "gate": gate, "result": result,
            "metrics": metrics.get(v, {}), "measures": measures.get(v, {}), "prompts_dir": prompts_dir}


def classification(x):
    rc = x["rec"]["source_metadata"].get("release_classification")
    if rc:
        return rc["classification"], rc["github_release_exists"], rc
    m = x["metrics"]
    return m.get("release_classification", "UNKNOWN"), m.get("github_release_exists"), None


def gate_failed(x):
    uid = x["rec"]["update_id"]
    return [c for c in x["gate"]["checks"] if c["result"] == "FAILED" and c.get("update_id") in (uid, None)]


def claims_by_kind(rec):
    out = {"FACT": [], "INFERENCE": [], "UNKNOWN": []}
    for c in rec["claims"]:
        out[c["kind"]].append(c)
    return out


def breaking_claims(rec):
    sec = rec["source_metadata"]["analysis"]["sections"]
    compat = set(sec.get("compatibility", []))
    hits = []
    for c in rec["claims"]:
        if c["kind"] == "UNKNOWN":
            continue
        t = c["text"]
        in_compat = c["claim_id"] in compat
        kw = bool(BREAKING_EN.search(t["en"]) or BREAKING_JA.search(t["ja"]))
        if in_compat or kw:
            hits.append((c, in_compat, kw))
    return hits


def comparison_issues(integ):
    return [c for c in integ["comparison"] if c["classification"] in ("CONTRADICTION", "UNSUPPORTED")]


def warn_codes(x):
    return [w for w in (x["result"] or {}).get("other_warning_codes", []) if re.fullmatch(r"[A-Z_]+", w)]


def key_points(x):
    """Short list for the index; the per-version file has the full list."""
    rec, integ = x["rec"], x["integ"]
    pts = []
    cls, exists, _ = classification(x)
    if exists is False:
        pts.append("no GitHub Release (tag-only)")
    flags = rec["source_metadata"].get("quality_flags", [])
    if any(f["code"] == "IMPORTANT_UNIT_MARKED_MINOR" for f in flags):
        pts.append("HIGH unit marked MINOR")
    ci = comparison_issues(integ)
    nc = sum(1 for c in ci if c["classification"] == "CONTRADICTION")
    nu = sum(1 for c in ci if c["classification"] == "UNSUPPORTED")
    if nc:
        pts.append("%d contradiction(s)" % nc)
    if nu:
        pts.append("%d unsupported drop(s)" % nu)
    if integ.get("new_facts"):
        pts.append("%d new fact(s)" % len(integ["new_facts"]))
    if "SEMANTIC_PARITY" in warn_codes(x):
        pts.append("warning SEMANTIC_PARITY")
    if x["index"].get("agent_revisions"):
        pts.append("%d agent revision(s)" % len(x["index"]["agent_revisions"]))
    if exists is False:
        tag = x.get("tag_row") or {}
        if any(c["label"] == "SAYS_STATUS_UNKNOWN_ONLY" for c in tag.get("claims_mentioning_release_status", [])):
            pts.append("claim says only status unknown")
    pts.append("gate " + x["gate"]["verdict"])
    return pts


# ---------------------------------------------------------------- rendering

def ref_locator(e):
    if e.get("line_start") is not None:
        lines = "L%s" % e["line_start"] if e["line_start"] == e.get("line_end") else "L%s-L%s" % (e["line_start"], e.get("line_end"))
    elif e.get("file_line") is not None:
        lines = "L%s" % e["file_line"]
    else:
        lines = "-"
    return "%s %s @ %s" % (e.get("path") or e.get("source_id"), lines, (e.get("source_commit_sha") or "")[:12])


def render_article_claim(c):
    t = c["text"]
    return ["- `%s` [%s]" % (c["claim_id"], c["kind"]), "  - ja: %s" % oneline(t["ja"]), "  - en: %s" % oneline(t["en"])]


def render_analyzed(x, notes, tag_row):
    v, rec, integ, gate = x["v"], x["rec"], x["integ"], x["gate"]
    sm = rec["source_metadata"]
    an = sm["analysis"]
    da = sm["dual_analysis"]
    cls, exists, rc = classification(x)
    by = {c["claim_id"]: c for c in rec["claims"]}
    kinds = claims_by_kind(rec)
    refs = {e["ref_id"]: e for e in rec["evidence_references"]}
    rec_rel = rel(x["rec_path"])
    file_sha = sha256_file(x["rec_path"])
    L = []
    a = L.append
    a("# %s review entry" % v)
    a("")
    a("Review state: **REVIEW_REQUIRED**. Human approval: NOT_GRANTED. This file is generated by `scripts/backfill_review_package.py` from committed evidence; do not edit by hand.")
    a("")
    a("[Back to the overall review list](index.md)")
    a("")
    a("## 1. Identity and publication candidate hash")
    a("")
    a("| Field | Value |")
    a("|---|---|")
    a("| Version | %s |" % v)
    a("| Update id | `%s` |" % rec["update_id"])
    a("| Entry kind | %s |" % ("Tag-only (no GitHub Release exists)" if exists is False else "Formal GitHub Release"))
    a("| Analysis state | ANALYZED by the dual-agent flow (A, B, Integration), Gate-validated, not human-verified |")
    a("| Release classification | %s (github_release_exists: %s) |" % (cls, str(exists).lower()))
    a("| release_status in record | %s |" % rec.get("release_status"))
    a("| Published date | %s |" % (rec.get("published_date") or "unknown (no GitHub Release)" if exists is False else rec.get("published_date")))
    if rc and rc.get("changelog_heading_date"):
        a("| CHANGELOG heading date (not a publication date) | %s |" % rc["changelog_heading_date"])
    prov = sm.get("provenance") or {}
    if prov.get("tag_commit_sha"):
        a("| Tag commit | `%s` (%s) |" % (prov["tag_commit_sha"], prov.get("pin_status")))
    a("| Review state | REVIEW_REQUIRED |")
    a("| Candidate content_sha256 | `%s` |" % rec["content_sha256"])
    a("| Candidate record file | [%s](%s%s) (file sha256 `%s`) |" % (rec_rel, REL_EV, rec_rel, file_sha))
    a("| Gate result file | [%s](%s%s) |" % (rel(os.path.join(x["dir"], "gate-result.json")), REL_EV, rel(os.path.join(x["dir"], "gate-result.json"))))
    a("| Integration output | [%s](%s%s) |" % (rel(os.path.join(x["dir"], "integration-output.json")) if x["result"] else rel(os.path.join(REV1, "integration-output", "aidlc-release-%s.json" % v)),
      REL_EV, rel(os.path.join(x["dir"], "integration-output.json")) if x["result"] else rel(os.path.join(REV1, "integration-output", "aidlc-release-%s.json" % v))))
    a("| Models | A, B, Integration: %s (model identity is not reported by the platform) |" % ", ".join(sorted({da["agents"][k]["model_name"] for k in da["agents"]})))
    a("")
    a("Hash note (VERIFIED): `content_sha256` is the hash of the record content; the file sha256 is computed from the committed file when this package is generated.")
    a("")
    a("## 2. Quality Gate result")
    a("")
    a("Verdict: **%s** (gate version `%s`). VERIFIED from `gate-result.json`. A REVIEW verdict means a human must look; it is not an approval." % (gate["verdict"], gate.get("gate_version")))
    a("")
    a("| Check | Severity | Result | Detail |")
    a("|---|---|---|---|")
    fails = gate_failed(x)
    for c in fails:
        a("| `%s` | %s | %s | %s |" % (c["id"], c["severity"], c["result"], cell(c["detail"])))
    if not fails:
        a("| (none failed) | | | |")
    a("")
    a("Passed checks: %d. BLOCK failures: %d." % (sum(1 for c in gate["checks"] if c["result"] == "PASSED"),
                                                   sum(1 for c in fails if c["severity"] == "BLOCK")))
    a("")
    a("## 3. Title and summary")
    a("")
    a("- ja title: %s" % oneline(rec["title"]["ja"]))
    a("- en title: %s" % oneline(rec["title"]["en"]))
    a("- ja summary: %s" % oneline(rec["summary"]["ja"]))
    a("- en summary: %s" % oneline(rec["summary"]["en"]))
    a("")
    a("## 4. Quick Summary (ja and en)")
    a("")
    for i, q in enumerate(an["quick_summary"], 1):
        a("%d. [%s, action %s] claims: %s" % (i, q["kind"], q.get("action_needed"), ", ".join("`%s`" % c for c in q["claim_ids"])))
        a("   - ja: %s" % oneline(q["text"]["ja"]))
        a("   - en: %s" % oneline(q["text"]["en"]))
    a("")
    sec = an["sections"]
    titles = {"specific_changes": "Important changes", "compatibility": "Compatibility (Breaking Changes side)",
              "applicability": "Applicability conditions", "constraints": "Constraints", "how_to_use": "How to use",
              "aws_developer_impact": "AWS developer impact", "security_considerations": "Security considerations",
              "use_cases": "Use cases", "unknowns": "Unknowns"}
    a("## 5. Important changes")
    a("")
    for cid in sec.get("specific_changes", []):
        L.extend(render_article_claim(by[cid]))
    a("")
    a("## 6. Breaking Changes")
    a("")
    a("Selected by section (compatibility) and by keyword match on the final claim text (INFERENCE: the match is mechanical; a human decides what is breaking).")
    a("")
    hits = breaking_claims(rec)
    if hits:
        for c, in_compat, kw in hits:
            L.extend(render_article_claim(c))
            a("  - selected by: %s" % ", ".join(w for w, ok in (("section compatibility", in_compat), ("keyword", kw)) if ok))
    else:
        a("No claim was selected. This is not proof that the version has no breaking change: read the source CHANGELOG section.")
    a("")
    a("## 7. Applicability conditions and constraints")
    a("")
    for s in ("applicability", "constraints"):
        a("### %s" % titles[s])
        a("")
        ids = sec.get(s, [])
        if not ids:
            a("(no claim in this section)")
        for cid in ids:
            L.extend(render_article_claim(by[cid]))
        a("")
    a("## 8. Final article, remaining sections (ja and en)")
    a("")
    for s in SECTION_ORDER:
        if s in ("specific_changes", "applicability", "constraints", "compatibility") or s not in sec:
            continue
        a("### %s" % titles[s])
        a("")
        for cid in sec[s]:
            L.extend(render_article_claim(by[cid]))
        a("")
    if "compatibility" in sec:
        a("### %s" % titles["compatibility"])
        a("")
        for cid in sec["compatibility"]:
            L.extend(render_article_claim(by[cid]))
        a("")
    a("## 9. FACT to Evidence mapping")
    a("")
    a("Every FACT claim with its commit-pinned references. Reference ids `rN` are line-range links (no quote), `eN` carry a short quote. Open the URL, read the pinned lines and compare with the claim text. Whether a reference supports its claim semantically is NOT_MEASURED until a human checks.")
    a("")
    a("| FACT claim | Scope | Evidence references (location @ commit) |")
    a("|---|---|---|")
    for c in kinds["FACT"]:
        rs = []
        for rid in c["evidence_refs"]:
            e = refs.get(rid)
            rs.append("%s %s" % (rid, ref_locator(e)) if e else "%s (MISSING)" % rid)
        a("| `%s` | %s | %s |" % (c["claim_id"], c.get("scope", "-"), cell("; ".join(rs)) if rs else "NONE (check point)"))
    a("")
    a("### Evidence references (pinned)")
    a("")
    a("| Ref | Type | Source | Lines | Commit | Blob | Hash | URL | Quote or note |")
    a("|---|---|---|---|---|---|---|---|---|")
    for rid in sorted(refs, key=lambda r: (r[0], int(r[1:]))):
        e = refs[rid]
        lines = "%s-%s" % (e.get("line_start"), e.get("line_end")) if e.get("line_start") is not None else str(e.get("file_line", "-"))
        h = e.get("quote_sha256") or e.get("range_sha256") or "-"
        text = e.get("excerpt") if e["reference_type"] == "QUOTE" else e.get("note", "")
        a("| %s | %s | %s %s | %s | `%s` | `%s` | `%s` | %s | %s |" % (rid, e["reference_type"], e.get("source_id"), e.get("path", ""), lines,
          (e.get("source_commit_sha") or "")[:12], (e.get("blob_sha") or "")[:12], h[:12], e.get("url", ""), cell(text or "")))
    a("")
    a("## 10. INFERENCE claims")
    a("")
    if not kinds["INFERENCE"]:
        a("(none)")
    for c in kinds["INFERENCE"]:
        L.extend(render_article_claim(c))
        a("  - basis: %s" % oneline(c.get("basis", "")))
        a("  - references: %s" % (", ".join(c["evidence_refs"]) or "none"))
    a("")
    a("## 11. UNKNOWN claims")
    a("")
    if not kinds["UNKNOWN"]:
        a("(none)")
    for c in kinds["UNKNOWN"]:
        L.extend(render_article_claim(c))
        a("  - reason: %s; checked sources: %s" % (c.get("unknown_reason"), ", ".join(c.get("checked_sources", [])) or "-"))
    a("")
    a("## 12. Review items")
    a("")
    a("Check every item. Accuracy of checking comes first; the list is not reduced to a sample. Priorities P1 to P3 come from the Integration review queue (mechanical).")
    a("")
    n = 0

    def item(kind, text):
        nonlocal n
        n += 1
        a("- [ ] R%d %s: %s" % (n, kind, oneline(text)))

    for c in fails:
        item("Gate %s (%s)" % (c["id"], c["severity"]), c["detail"] or "failed")
    if exists is False:
        item("Tag-only", "no GitHub Release exists for this tag. Confirm on GitHub that there is no Release, and decide whether a tag-only entry may be published at all.")
        for cl in (tag_row or {}).get("claims_mentioning_release_status", []):
            item("Release-status claim `%s` [%s, %s]" % (cl["claim_id"], cl["kind"], cl["label"]), cl["en"])
        if not (tag_row or {}).get("claims_mentioning_release_status"):
            item("Release-status claims", "no final claim mentions the release status (tag-only-release-status.json). Confirm the page still shows the Tag-only badge and the unknown date.")
    for f in sm.get("quality_flags", []):
        item("Quality flag %s at %s" % (f["code"], f["where"]), f["detail"])
    cc = sm.get("change_coverage", {})
    for dpos in cc.get("dispositions", []):
        item("MINOR disposition for units %s" % ", ".join(dpos["unit_ids"]), "reason en: %s | ja: %s" % (dpos["reason"]["en"], dpos["reason"]["ja"]))
    for k in ("not_analyzed", "unmapped_units"):
        if cc.get(k):
            item("Coverage %s" % k, str(cc[k]))
    for c in comparison_issues(integ):
        item("A/B %s `%s` (severity %s, %s)" % (c["classification"], c["comparison_id"], c.get("severity"), c["resolution"]["status"]),
             "%s [final claims: %s]" % (c["rationale"], ", ".join(c.get("final_claim_ids", [])) or "none"))
    for nf in integ.get("new_facts", []):
        item("New fact added by Integration", clip(json.dumps(nf, ensure_ascii=False)))
    for i in integ.get("ja_en_consistency", {}).get("issues", []):
        item("ja/en issue reported by Integration", clip(json.dumps(i, ensure_ascii=False)))
    for i in integ.get("semantic_checklist", []):
        if i["answer"] != "YES":
            item("Semantic checklist %s answered %s" % (i["item_id"], i["answer"]), "check the meaning of this item against the claims" + (" (SC10 wording is ambiguous, see index)" if i["item_id"] == "SC10" else ""))
    sc10 = [i["answer"] for i in integ.get("semantic_checklist", []) if i["item_id"] == "SC10"]
    if sc10 and sc10[0] == "YES":
        item("Semantic checklist SC10 answered YES", "SC10 is worded so that the honest answer is no; a YES here may mean 'checked' (SC10 wording is ambiguous, see index)")
    for w in (x["result"] or {}).get("other_warning_codes", []):
        if w != "SEMANTIC_PARITY":
            item("Agent-check warning", w)
    if "SEMANTIC_PARITY" in warn_codes(x):
        item("Agent-check warning SEMANTIC_PARITY", "SEMANTIC_PARITY is a heuristic on version, number, command, exit code and exception tokens; compare ja and en by hand")
    for r in x["index"].get("agent_revisions", []):
        item("Agent revision", json.dumps(r, ensure_ascii=False, sort_keys=True))
    for r in x["index"].get("failure_history", []):
        item("Earlier failure", json.dumps(r, ensure_ascii=False, sort_keys=True))
    for k, unitlist in (("FACT claims without evidence", [c["claim_id"] for c in kinds["FACT"] if not c["evidence_refs"]]),):
        if unitlist:
            item(k, ", ".join(unitlist))
    for s in notes:
        item("Agent self-reported deviation or note (REPORTED, not platform-verified)", s)
    if not notes:
        item("Agent self-reported deviations", "none recorded in AGENT-NOTES.md for this version (REPORTED absence, NOT_MEASURED by the platform)")
    item("Independence", "process independence of A and B is %s; agent, context and model independence are %s. Do not treat A and B agreement as independent verification." % (da["independence"]["process"], da["independence"]["agent"]))
    item("Recall", "whether every important change in the source section was found is NOT_MEASURED; read the CHANGELOG section for this version against the Important changes list")
    q = sm["dual_analysis"]["integration_checks"].get("review_queue", {})
    a("")
    a("### Integration review queue (mechanical, %s)" % ", ".join("%s %s" % (k, q["counts"][k]) for k in ("P1", "P2", "P3", "P4") if k in q.get("counts", {})))
    a("")
    for it in sorted(q.get("items", []), key=lambda i: (i["priority"], i["ref"])):
        a("- [ ] %s %s `%s`: %s" % (it["priority"], ",".join(it["codes"]), it["ref"], oneline(it["text"])))
    if not q.get("items"):
        a("(empty)")
    a("")
    a("## 13. Process facts")
    a("")
    m = x["metrics"]
    if m:
        s = m["agent_seconds_reported"]
        a("- Agent seconds (REPORTED by the agents): A %s, B %s, Integration %s, revisions %s, total %s. Credits: NOT_MEASURED." % (s["A"], s["B"], s["INTEGRATION"], sum(s["revisions"].values()) if isinstance(s["revisions"], dict) else s["revisions"], s["total"]))
        a("- Comparison items %s: %s." % (m["integration"]["comparison_items"], ", ".join("%s %s" % (k, v_) for k, v_ in sorted(m["integration"]["classification_counts"].items()))))
        a("- Units: %s total, %s cited, %s MINOR, %s not analyzed. HIGH-priority units: %s, %s marked MINOR." % (m["units"]["total"], m["units"]["cited"], m["units"]["minor"], m["units"]["not_analyzed"], m["high_priority"]["total"], m["high_priority"]["minor"]))
        a("- FACT claims over the 200 character verbatim limit: %s." % m["fact_claims_over_200_consecutive_source_chars"]["count"])
    a("- Candidate stays REVIEW_REQUIRED; Publication Gate, Human Gate and delivery are NOT_EXECUTED.")
    a("")
    return "\n".join(L) + "\n", n + len(q.get("items", []))


def render_metadata_only(v, mo, cand, report_row, file_sha, notes):
    L = []
    a = L.append
    a("# %s review entry (Metadata-only)" % v)
    a("")
    a("Review state: **REVIEW_REQUIRED**. Human approval: NOT_GRANTED. This entry holds facts only. There is **no analysis**, no article and no ja/en text, because the release is not analyzable (reason below). Generated by `scripts/backfill_review_package.py` from committed evidence.")
    a("")
    a("[Back to the overall review list](index.md)")
    a("")
    a("## 1. Facts and publication candidate hash")
    a("")
    a("| Field | Value |")
    a("|---|---|")
    a("| Version | %s |" % v)
    a("| Update id | `%s` |" % cand["update_id"])
    a("| Analysis state | %s |" % cand["analysis_state"])
    a("| Release classification | %s (github_release_exists: %s) |" % (cand["release_classification"], str(cand["github_release_exists"]).lower()))
    pd = cand["published_date"]
    a("| Published date | %s (%s, source %s) |" % (pd["value"], pd["state"], pd["source"]))
    a("| Commit | `%s` |" % cand["commit_sha"])
    a("| Official source | %s (%s) |" % (cand["official_source"]["url"], cand["official_source"]["source_id"]))
    a("| Reason not analyzable | `%s`: %s |" % (cand["reason_not_analyzable"]["code"], cand["reason_not_analyzable"]["detail"]))
    a("| Review state | %s |" % cand["review_status"])
    a("| Candidate content_sha256 | `%s` |" % cand["content_sha256"])
    a("| Candidate record file | [%s](%s%s) (file sha256 `%s`) |" % ("backfill/metadata-only/candidates/%s.json" % v, REL_EV, "backfill/metadata-only/candidates/%s.json" % v, file_sha))
    a("")
    a("## 2. Quality Gate result")
    a("")
    a("Metadata-only gate_check: **%s** (VERIFIED from `backfill/metadata-only/report.json`). publishable: %s. Human approval: %s. The Metadata-only record is not covered by the analysis Quality Gate or by publish-check; it cannot be published without a separate human decision." % (
        report_row["gate_check"], str(report_row["publishable"]).lower(), report_row["human_approval"]))
    a("")
    a("## 3. Quick Summary, important changes, Breaking Changes, applicability, FACT to Evidence, INFERENCE, UNKNOWN")
    a("")
    a("Not applicable: NOT_ANALYZED. No analysis was run for this version, so none of these exist. Do not infer content from the version number.")
    a("")
    a("## 4. Review items")
    a("")
    a("- [ ] R1 Open the official source URL above and confirm that a GitHub Release `%s` exists and its published date matches `%s`." % (v, pd["value"]))
    a("- [ ] R2 Confirm the commit `%s` is the commit the tag points to." % cand["commit_sha"])
    a("- [ ] R3 Confirm the reason not analyzable (`%s`: %s) by looking at the repository at that commit." % (cand["reason_not_analyzable"]["code"], cand["reason_not_analyzable"]["detail"]))
    a("- [ ] R4 Decide whether a facts-only entry for this version should be shown on the site at all (human decision; nothing is published by this package).")
    a("- [ ] R5 Confirm the candidate hash `%s` matches the file listed above before approving anything." % cand["content_sha256"])
    for s in notes:
        a("- [ ] Agent note (REPORTED): %s" % oneline(s))
    a("")
    return "\n".join(L) + "\n"


def build(out_dir):
    idx = rj(os.path.join(BF, "index.json"))
    metrics = {m["version"]: m for m in rj(os.path.join(BF, "metrics.json"))["versions"]}
    measures = rj(os.path.join(BF, "source-measures.json"))["versions"]
    tagrows = {t["version"]: t for t in rj(os.path.join(BF, "tag-only-release-status.json"))["versions"]}
    report = {c["version"]: c for c in rj(os.path.join(BF, "metadata-only", "report.json"))["candidates"]}
    inv = rj(os.path.join(EV, "inventory", "inventory-summary.json"))
    segs = load_notes()
    files = {}
    rows = []
    stats = {"review_items": 0}
    for v in sorted(idx["versions"], key=vkey):
        x = load_version(v, idx, metrics, measures)
        x["tag_row"] = tagrows.get(v)
        text, nitems = render_analyzed(x, notes_for(segs, v), x["tag_row"])
        files["%s.md" % v] = text
        cls, exists, _ = classification(x)
        kinds = claims_by_kind(x["rec"])
        rows.append({"v": v, "kind": "Tag-only" if exists is False else "Formal Release", "state": "ANALYZED", "cls": cls,
                     "gate": x["gate"]["verdict"], "claims": "%d/%d/%d" % (len(kinds["FACT"]), len(kinds["INFERENCE"]), len(kinds["UNKNOWN"])),
                     "points": key_points(x), "items": nitems, "contradictions": sum(1 for c in comparison_issues(x["integ"]) if c["classification"] == "CONTRADICTION"),
                     "unsupported": sum(1 for c in comparison_issues(x["integ"]) if c["classification"] == "UNSUPPORTED"),
                     "high_minor": any(f["code"] == "IMPORTANT_UNIT_MARKED_MINOR" for f in x["rec"]["source_metadata"].get("quality_flags", [])),
                     "hash": x["rec"]["content_sha256"], "deviations": len(notes_for(segs, v)), "uid": x["rec"]["update_id"]})
        stats["review_items"] += nitems
    for v in sorted(idx["metadata_only"], key=vkey):
        p = os.path.join(BF, "metadata-only", "candidates", "%s.json" % v)
        cand = rj(p)
        files["%s.md" % v] = render_metadata_only(v, idx["metadata_only"][v], cand, report[v], sha256_file(p), notes_for(segs, v))
        rows.append({"v": v, "kind": "Metadata-only", "state": "NOT_ANALYZED", "cls": cand["release_classification"], "gate": "gate_check " + report[v]["gate_check"],
                     "claims": "-", "points": ["no analysis; facts only", "reason %s" % cand["reason_not_analyzable"]["code"]], "items": 5,
                     "contradictions": 0, "unsupported": 0, "high_minor": False, "hash": cand["content_sha256"], "deviations": 0, "uid": cand["update_id"]})
        stats["review_items"] += 5
    rows.sort(key=lambda r: vkey(r["v"]))
    files["index.md"] = render_index(rows, inv, idx, stats)
    return {k: normalize(t) for k, t in files.items()}


def render_index(rows, inv, idx, stats):
    n_an = sum(1 for r in rows if r["state"] == "ANALYZED")
    n_tag = sum(1 for r in rows if r["kind"] == "Tag-only")
    n_meta = sum(1 for r in rows if r["kind"] == "Metadata-only")
    L = []
    a = L.append
    a("# Backfill Human Review Package: overall review list")
    a("")
    a("Generated by `scripts/backfill_review_package.py` from the committed evidence under `docs/evidence/phase-1/backfill-readiness/` (`backfill/`, `wp4-rev1/` for v2.12.0, `backfill/metadata-only/`). Deterministic: no model, no network, no clock. Nothing here is approved. Every entry is **REVIEW_REQUIRED**, human approval is NOT_GRANTED for all of them, and `data/site-data/` is not touched.")
    a("")
    a("Labels: VERIFIED (computed from committed files), REPORTED (stated by the agents), INFERENCE (mechanical or judged guess), UNKNOWN, NOT_EXECUTED, NOT_MEASURED.")
    a("")
    a("## Scope")
    a("")
    c = inv["counts"]
    a("- Inventory snapshot `%s` (fetched %s, status %s, VERIFIED): %d versions, %d formal, %d tag-only, %d prerelease, %d draft visible (lower bound, unauthenticated), %d unretrievable." % (
        inv["snapshot_sha256"], inv["fetched_at"], inv["snapshot_status"], c["total"], c["formal"], c["tag_only"], c["prerelease"], c["draft"], c["unretrievable"]))
    a("- In scope for review: %d versions = %d analyzed (dual-agent) + %d Metadata-only. Of the analyzed, %d are Tag-only (no GitHub Release)." % (len(rows), n_an, n_meta, n_tag))
    a("- Review entries: %d files (one per version) plus this index. Checklist items across all entries: %d (VERIFIED count of generated items; the per-version integration review queues are included for analyzed versions)." % (len(rows), stats["review_items"]))
    a("- Prereleases (%d) and drafts are out of scope for this backfill." % c["prerelease"])
    a("")
    a("## Explicit human check items")
    a("")
    unk = [r["v"] for r in rows if r["kind"] == "Tag-only" and "claim says only status unknown" in r["points"]]
    a("1. **Tag-only records whose only release-status statement is \"release status unknown\": %s (INFERENCE keyword match, `backfill/tag-only-release-status.json`).** These articles never say that no GitHub Release exists. The bundle line `release_status=unknown` conflicts with `github_release_exists=false`. A human must open each article, confirm on GitHub that no Release exists for the tag, and decide the wording before any publication. The UI badge for these records already says \"no GitHub Release\"." % (", ".join(unk) or "none"))
    a("2. **v2.12.0 NO-GO evidence (`wp4/`) is defect evidence, not a publication candidate.** It contains the first-pass output with over-limit verbatim runs (21 FACT claims over the limit) and is kept only to document the defect. The candidate for v2.12.0 is the revised record under `wp4-rev1/`. See `wp4/README.md`.")
    a("")
    a("## Overall review list")
    a("")
    a("| Version | Kind | Analysis state | Release classification | Gate | FACT/INF/UNK | Review state | Important check points | Review items | Entry |")
    a("|---|---|---|---|---|---|---|---|---|---|")
    for r in rows:
        a("| %s | %s | %s | %s | %s | %s | REVIEW_REQUIRED | %s | %d | [%s.md](%s.md) |" % (r["v"], r["kind"], r["state"], r["cls"], r["gate"], r["claims"], cell("; ".join(r["points"])), r["items"], r["v"], r["v"]))
    a("")
    a("## Publication candidate hashes")
    a("")
    a("| Version | Update id | content_sha256 |")
    a("|---|---|---|")
    for r in rows:
        a("| %s | `%s` | `%s` |" % (r["v"], r["uid"], r["hash"]))
    a("")
    a("## Known residual issues (check points that apply across versions)")
    a("")
    a("1. **SC10 ambiguity (REPORTED, observed in AGENT-NOTES.md).** Semantic checklist item SC10 is phrased so that the honest answer is no, but NO is rejected, so agents answered NOT_APPLICABLE or YES meaning 'checked'. Treat SC10 answers as unreliable; the per-version entries list non-YES answers and YES answers.")
    a("2. **Independence limits (VERIFIED in records).** Agent A, Agent B and Integration are separate sub-agent invocations, but agent, context and model independence are NOT_GUARANTEED and process independence is ATTESTED_BY_OPERATOR_NOT_TECHNICALLY_VERIFIED. The model name is UNKNOWN. Agreement of A and B is not independent verification.")
    a("3. **SEMANTIC_PARITY and ja/en parity flags are heuristics (INFERENCE).** They match tokens (version, number, command, exit code, exception, negation, condition, hedge). They produce false positives and cannot catch a changed meaning without those tokens. Compare ja and en by reading.")
    hm = [r["v"] for r in rows if r["high_minor"]]
    a("4. **HIGH-priority unit marked MINOR (VERIFIED flag IMPORTANT_UNIT_MARKED_MINOR):** %s. The MINOR reason is the agent's judgment; read the source unit and decide." % (", ".join(hm) or "none"))
    cs = [(r["v"], r["contradictions"]) for r in rows if r["contradictions"]]
    us = [(r["v"], r["unsupported"]) for r in rows if r["unsupported"]]
    a("5. **Contradictions between A and B (REPORTED by Integration; %d total):** %s. Each was resolved by Integration against the source; check the resolution." % (sum(n for _, n in cs), ", ".join("%s (%d)" % t for t in cs) or "none"))
    a("6. **Unsupported claims dropped (REPORTED by Integration; %d total):** %s. A claim marked UNSUPPORTED was left out of the final article; check that nothing important was lost." % (sum(n for _, n in us), ", ".join("%s (%d)" % t for t in us) or "none"))
    a("7. **Recall of important changes is NOT_MEASURED** and the semantic support of every claim is NOT_MEASURED until a human fact-checks. Coverage numbers (cited units) are mechanical upper bounds.")
    a("8. **Tag-only wording (INFERENCE keyword match, `backfill/tag-only-release-status.json`).** Tag-only versions whose claims only say the release status is unknown, not that no GitHub Release exists, must be compared with the facts: %s." % (", ".join(r["v"] for r in rows if "claim says only status unknown" in r["points"]) or "none"))
    a("9. **Agent self-reported deviations (REPORTED).** Stray scratch files in /tmp, listing of directories outside the workspace and similar; see `backfill/AGENT-NOTES.md`. Per-version counts: %s." % (", ".join("%s %d" % (r["v"], r["deviations"]) for r in rows if r["deviations"]) or "none"))
    a("10. **Input bundles are not committed** (they hold raw source text); only their sha256 is kept. Source-dependent metrics are stored in `backfill/source-measures.json` and are recomputable only with the work tree.")
    a("")
    a("## How to review (suggested order)")
    a("")
    a("1. Start with the entries with the most check points (contradictions, unsupported drops, HIGH unit marked MINOR, tag-only claims).")
    a("2. In each analyzed entry: read section 5 and 6 against the CHANGELOG section, then walk section 9 (FACT to Evidence) opening each pinned URL, then sections 10 and 11, then tick the section 12 items.")
    a("3. For Metadata-only entries: confirm the facts on GitHub and decide on facts-only display.")
    a("4. Record the human decision outside this package. This package never sets approval; generated entries stay REVIEW_REQUIRED.")
    a("")
    return "\n".join(L) + "\n"


def write(out_dir, files):
    os.makedirs(out_dir, exist_ok=True)
    for name, text in files.items():
        with open(os.path.join(out_dir, name), "w", encoding="utf-8", newline="\n") as f:
            f.write(normalize(text))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=DEFAULT_OUT)
    a = ap.parse_args()
    files = build(a.out)
    write(a.out, files)
    print("wrote %d files to %s" % (len(files), a.out))


if __name__ == "__main__":
    main()
