"""Agentic analysis workflow. PYTHON NEVER CALLS A MODEL AND NEVER WRITES ANALYSIS TEXT.

Python selects candidates, structures the input bundle (quote-limited excerpts of eligible sources), validates the
output file that the Kiro agent wrote, and merges it into an adp-update-record/v2 record. See
docs/design/phase-1/functional/agentic-analysis.md. The deterministic template in analysis.py stays as the explicit
fallback (origin DETERMINISTIC_TEMPLATE, ai_generated false).
"""
import copy
import dataclasses
import json
import os
import re

from . import adapters as A
from . import analysis as AN
from . import candidate_gate as CG
from . import collection as C
from . import coverage as COV
from . import delivery as D
from . import delivery_run as DR
from . import division as DV
from . import gate as G
from . import limits as LIM
from . import pinning as PIN
from . import plan as P
from . import quality as Q
from . import schema
from . import sitedata as S
from .util import canonical_json, iso, normalize_text, read_json, sha256_text, write_json

INPUT_SCHEMA = "adp-agentic-input/v1"
OUTPUT_SCHEMA = "adp-agentic-analysis/v1"
PROMPT_VERSION = "agentic-analysis-prompt/v3"
LEGACY_PROMPT_VERSIONS = ("agentic-analysis-prompt/v1", "agentic-analysis-prompt/v2")  # committed evidence; looser rules
ORIGIN = "AGENT_INFERENCE"
FACT_ACCURACY = "UNCONFIRMED_PENDING_HUMAN_REVIEW"
FIELDS = ("specific_changes", "aws_developer_impact", "use_cases", "how_to_use", "applicability", "constraints",
          "compatibility", "security_considerations", "unknowns")
# Input budget (characters of CHANGELOG text handed to the agent in one bundle). The bundle lives in a temp dir outside git.
MAX_CHUNK_CHARS = 6000
MAX_INPUT_CHARS = 30000
MAX_CHUNKS = 8
MAX_INPUT_CHARS_CEILING = 60000  # an explicit --max-input-chars may raise the bundle budget, never beyond this
MAX_CHUNKS_RAISED = 12  # chunk cap used together with an explicit --max-input-chars
MAX_TEXT = 1000
# Quote volume: project self-imposed standard (an internal discipline, NOT a legally safe limit; see
# docs/design/phase-1/pre-acceptance/quote-policy.md). Per quote the limit is quote_limit_chars (200). Per record the
# quotes together stay within RECORD_QUOTE_BUDGET. Unused and duplicate quotes are not stored.
RECORD_QUOTE_BUDGET = 1500
COVERAGE_STATUSES = ("ANALYZED", "UNANALYZED")
IMPACT_CLASSES = ("DIRECT_IMPACT", "CONTEXTUAL_IMPACT", "UNKNOWN")
PERSPECTIVES = ("IAC", "CLOUDFORMATION_CDK", "CI_CD", "HUMAN_GATE", "PARALLEL_AGENTS", "SECURITY", "DEVELOPER_EXPERIENCE",
                "TESTING", "REPRODUCIBILITY", "OPS_AUTOMATION")
QUICK_SUMMARY_RANGE = (5, 8)  # recommended item count of the optional Layer 1; a soft flag, never an error
CONTEXTUAL_KEYS = ("reasoning", "assumed_aws_context", "applicability_conditions", "unverified_items")
# Wording that claims the analysis was checked in an AWS environment. A negated mention ("not verified in AWS") is allowed.
VERIFIED_EN = re.compile(r"\b(verified|tested|validated|confirmed|ran|run|deployed|works?|worked)\b[^.]{0,40}\b(in|on|with|against)\b[^.]{0,30}\bAWS\b"
                         r"|\bAWS\b[^.]{0,30}\b(was|were|has been|have been)\s+(verified|tested|validated|confirmed)", re.I)
VERIFIED_JA = re.compile(r"AWS[^。]{0,20}(で|上で|環境で)[^。]{0,12}(動作確認|検証|テスト|実行|デプロイ)(済|し(た|ました|てい)|でき(た|ました)|確認)")
NEGATION_EN = re.compile(r"\b(not|never|no|without|cannot|unverified|untested)\b|n't", re.I)
NEGATION_JA = re.compile(r"(未|ていない|しない|していません|ません|不明|できない|ない)")
FORBIDDEN_SOURCE_MARKERS = ("release-notes", "third-party", "kiro.dev")
CJK_RE = re.compile(r"[\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff]")
AWS_RE = re.compile(r"\b(AWS|Amazon)\b", re.I)


class AgenticError(ValueError):
    pass


def _forbidden(source_id):
    return any(m in source_id for m in FORBIDDEN_SOURCE_MARKERS)


def _allowed_sources(reg, package_id):
    """Eligible GitHub API sources of the package that are not Release Notes bodies, third-party or official-site sources."""
    return sorted(s["source_id"] for s in reg.sources(package_id)
                  if s["eligibility_status"] == "ELIGIBLE" and s["method"] == "GITHUB_API" and not _forbidden(s["source_id"]))


def _section(text, version):
    """(start_index, lines) of the CHANGELOG section for `version` (heading first) or None."""
    if not text or not version:
        return None
    v = re.escape(version.lstrip("v"))
    lines = text.split("\n")
    start = next((i for i, ln in enumerate(lines) if re.match(r"^##\s+\[?v?%s\]?(\s|$)" % v, ln)), None)
    if start is None:
        return None
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    return start, lines[start:end]


def _units(lines, base):
    """Indivisible units of non-blank section lines: a heading, or a bullet with its continuation lines.
    Returns [(is_heading, [(section_index, text)])]. A line is never cut and never separated from its continuation."""
    units = []
    for i, ln in enumerate(lines):
        t = ln.rstrip()
        if not t.strip():
            continue
        item = (i, t.strip())
        head = t.lstrip().startswith("#")
        bullet = bool(re.match(r"^\s*([-*+]|\d+[.)])\s", t))
        indented = t.startswith((" ", "\t"))
        if units and not head and not bullet and indented and units[-1][2] == "bullet":
            units[-1][1].append(item)
        else:
            units.append([head, [item], "head" if head else ("bullet" if bullet else "text")])
    return [(u[0], u[1]) for u in units]


def build_chunks(lines, base=0, max_chunk=None, max_total=None, max_chunks=None):
    """Split a CHANGELOG section into whole-line chunks within an input budget. Returns (chunks, coverage).
    Small sections are one chunk. Large ones are packed by heading blocks, then by units. Nothing is cut mid-line.
    Whatever does not fit the budget is reported as an unanalyzed range."""
    max_chunk, max_total, max_chunks = max_chunk or MAX_CHUNK_CHARS, max_total or MAX_INPUT_CHARS, max_chunks or MAX_CHUNKS
    units = _units(lines, base)
    # blocks start at a heading (the section heading itself is the first block's head)
    blocks = []
    for is_head, items in units:
        if is_head or not blocks:
            blocks.append([])
        blocks[-1].append((is_head, items))
    chunks, cur, cur_chars = [], [], 0

    def flush():
        nonlocal cur, cur_chars
        if cur:
            chunks.append(cur)
        cur, cur_chars = [], 0

    def size(u):
        return sum(len(t) + 1 for _, t in u[1])

    for blk in blocks:
        bsize = sum(size(u) for u in blk)
        if cur and cur_chars + bsize > max_chunk:
            flush()
        if bsize <= max_chunk:
            cur.extend(blk)
            cur_chars += bsize
            continue
        for u in blk:  # an oversized block is packed unit by unit at bullet boundaries
            if cur and cur_chars + size(u) > max_chunk:
                flush()
            cur.append(u)
            cur_chars += size(u)
    flush()
    out, used, total_chars = [], 0, sum(size(u) for c in chunks for u in c)
    n_ref, n_unit = 3, 0
    for idx, c in enumerate(chunks):
        items = [it for u in c for it in u[1]]
        chars = sum(len(t) + 1 for _, t in items)
        if len(out) >= max_chunks or used + chars > max_total:
            break
        heading = next((t for u in c if u[0] for _, t in u[1]), None)
        ls = []
        for u in c:
            n_unit += 1
            for i, t in u[1]:
                loc = "CHANGELOG.md:section-heading" if i == 0 else "CHANGELOG.md:section-line-%d" % i
                ls.append({"ref_id": "e%d" % n_ref, "locator": loc, "text": t, "file_line": base + i + 1, "line_sha256": sha256_text(t),
                           "unit_id": "u%d" % n_unit, "unit_kind": "head" if u[0] else "item"})
                n_ref += 1
        out.append({"chunk_id": "c%d" % (len(out) + 1), "heading": heading, "line_count": len(items), "char_count": chars,
                    "first_line": base + items[0][0] + 1, "last_line": base + items[-1][0] + 1, "lines": ls})
        used += chars
    rest = chunks[len(out):]
    unanalyzed = []
    if rest:
        its = [it for c in rest for u in c for it in u[1]]
        unanalyzed.append({"first_line": base + its[0][0] + 1, "last_line": base + its[-1][0] + 1, "line_count": len(its),
                           "char_count": sum(len(t) + 1 for _, t in its), "reason": "INPUT_BUDGET"})
    nonblank = sum(len(u[1]) for u in units)
    cov = {"nonblank_lines": nonblank, "total_chars": total_chars, "analyzed_chars": used,
           "analyzed_lines": sum(c["line_count"] for c in out), "unanalyzed_ranges": unanalyzed, "split": len(chunks) > 1}
    return out, cov


# ----------------------------------------------------------------------------------------------- complexity-aware analysis (WP5)
# A normal bundle keeps the existing flow (Agent A, Agent B, Integration, each over the whole bundle). A large or high-risk
# section is analyzed per change unit: the same chunking as build_chunks (heading blocks, then bullets; a line is never cut and
# nothing is dropped by character count) gives the units, each unit becomes a worksheet row that keeps the fixed commit, the
# evidence refs and the fields below, and the Integration agent merges the rows at the end. There is no new orchestration code:
# the operator runs the same three roles, and the worksheet is data in the integration input.
# 20,000 characters is a provisional first threshold (a review of five sections above it found lower scores; causality is not
# shown). It is a module constant, not a configuration item. The count and risk triggers exist because size alone does not
# tell how hard a section is.
LARGE_SECTION_CHARS = 20000
LARGE_CHANGE_COUNT = 60
RISK_MIN_CHARS = 10000
RISK_MIN_CHANGES = 30
HIGH_RISK_RE = re.compile(r"\b(breaking|purge|delete[sd]?|remov(e|es|ed|al)|drop(s|ped)?|destructive|irreversible|force[- ]push|reset --hard|"
                          r"rollback|disable[sd]?|bypass|credential|secret|exit(s|ed)? \d|migrat\w+)\b|--force", re.I)
UNIT_FIELDS = ("change", "applicability_conditions", "exception_conditions", "severity", "breaking_change", "required_action", "unconfirmed_items")
UNIT_SEVERITIES = ("HIGH", "MEDIUM", "LOW", "MINOR")


def _bundle_lines(bundle):
    cs = (bundle or {}).get("changelog_section") or {}
    return [ln for c in cs.get("chunks") or [] for ln in c.get("lines") or []], cs


def assess_complexity(bundle):
    """{mode STANDARD | UNIT_SPLIT, reasons, metrics} from the bundle alone. Triggers: SIZE (section characters >= 20,000),
    COUNT (change units >= 60), RISK (a high-risk wording and at least 10,000 characters or 30 change units). Deterministic."""
    lines, cs = _bundle_lines(bundle)
    chars = ((cs.get("section_range") or {}).get("chars")) or sum(c.get("char_count", 0) for c in cs.get("chunks") or [])
    changes = len({ln["unit_id"] for ln in lines if ln.get("unit_kind") == "item"})
    risky = sorted({m.group(0).lower() for ln in lines for m in [HIGH_RISK_RE.search(ln.get("text", ""))] if m})
    reasons = []
    if chars >= LARGE_SECTION_CHARS:
        reasons.append("SIZE")
    if changes >= LARGE_CHANGE_COUNT:
        reasons.append("COUNT")
    if risky and (chars >= RISK_MIN_CHARS or changes >= RISK_MIN_CHANGES):
        reasons.append("RISK")
    return {"mode": "UNIT_SPLIT" if reasons else "STANDARD", "reasons": reasons, "provisional_threshold_chars": LARGE_SECTION_CHARS,
            "metrics": {"section_chars": chars, "change_units": changes, "high_risk_terms": risky[:10]}}


def change_unit_worksheet(bundle, max_unit_chars=None):
    """One row per meaningful change unit: a CHANGELOG heading with its bullets, split only at bullet boundaries when the heading
    block is larger than max_unit_chars (default MAX_CHUNK_CHARS). Each row carries the fixed commit and the evidence refs of its
    lines and empty agent fields (UNIT_FIELDS). Lines are never cut; every bundle line lands in exactly one row."""
    lines, cs = _bundle_lines(bundle)
    limit = max_unit_chars or MAX_CHUNK_CHARS
    blocks, cur = [], None
    for ln in lines:
        if ln.get("unit_kind") == "head" or cur is None:
            cur = {"heading": ln["text"] if ln.get("unit_kind") == "head" else None, "items": []}
            blocks.append(cur)
        cur["items"].append(ln)
    rows = []
    for b in blocks:
        parts, part, size = [], [], 0
        for ln in b["items"]:
            n = len(ln["text"]) + 1
            if part and size + n > limit and ln.get("unit_kind") != "head":
                parts.append(part)
                part, size = [], 0
            part.append(ln)
            size += n
        parts.append(part)
        for part in parts:
            row = {"unit_group_id": "g%d" % (len(rows) + 1), "heading": b["heading"], "first_line": part[0]["file_line"],
                   "last_line": part[-1]["file_line"], "commit": cs.get("commit_sha"), "evidence_refs": [ln["ref_id"] for ln in part],
                   "char_count": sum(len(ln["text"]) + 1 for ln in part), "high_risk": any(HIGH_RISK_RE.search(ln["text"]) for ln in part),
                   "has_condition_words": any(Q.condition_words(ln["text"]) for ln in part)}
            row.update({k: None for k in UNIT_FIELDS})
            rows.append(row)
    return rows


def unit_worksheet_problems(bundle, filled):
    """Errors for a filled worksheet (list of rows). Empty means: every unit of the bundle has exactly one row at the fixed commit,
    all of its evidence refs, every field filled, and a unit whose lines carry condition words records an applicability or an
    exception condition. The bundle itself must be complete (nothing outside the input budget). Deterministic; it does not judge
    whether a recorded condition is the right one."""
    errs = []
    lines, cs = _bundle_lines(bundle)
    if cs.get("unanalyzed_ranges") or cs.get("truncated"):
        errs.append("the bundle leaves part of the section unanalyzed (input budget); a unit analysis needs the whole section")
    want = {r["unit_group_id"]: r for r in change_unit_worksheet(bundle)}
    got = {}
    for r in filled or []:
        if r.get("unit_group_id") in got:
            errs.append("%s appears twice" % r.get("unit_group_id"))
        got[r.get("unit_group_id")] = r
    for gid in sorted(set(want) - set(got)):
        errs.append("%s has no row" % gid)
    for gid in sorted(set(got) - set(want)):
        errs.append("%s is not a unit of the bundle" % gid)
    for gid, w in want.items():
        r = got.get(gid)
        if not r:
            continue
        if r.get("commit") != w["commit"]:
            errs.append("%s: commit differs from the fixed commit" % gid)
        if sorted(r.get("evidence_refs") or []) != sorted(w["evidence_refs"]):
            errs.append("%s: evidence_refs differ from the unit lines" % gid)
        for k in UNIT_FIELDS:
            if r.get(k) is None:
                errs.append("%s: %s is not filled (use an empty list or false when there is none)" % (gid, k))
        if r.get("severity") not in UNIT_SEVERITIES and r.get("severity") is not None:
            errs.append("%s: severity must be one of %s" % (gid, ", ".join(UNIT_SEVERITIES)))
        if w["has_condition_words"] and r.get("applicability_conditions") == [] and r.get("exception_conditions") == []:
            errs.append("%s: the lines carry condition words but no applicability or exception condition is recorded" % gid)
        if w["high_risk"] and r.get("severity") == "MINOR":
            errs.append("%s: a unit with high-risk wording cannot be MINOR" % gid)
    return errs


def lost_condition_problems(filled, final_text):
    """Conditions recorded per unit must survive the merge. A recorded condition that names code tokens or versions is lost when
    none of them appears in the final analysis text (summary, claims and Quick Summary joined by the caller). Heuristic: a
    condition without tokens cannot be checked here and stays with the semantic review."""
    low = (final_text or "").lower()
    out = []
    for r in filled or []:
        for k in ("applicability_conditions", "exception_conditions"):
            for c in r.get(k) or []:
                toks = [t.lower() for t in Q.SEM_CODE.findall(c)] + [v.lstrip("v") for v in Q.SEM_VERSION.findall(c)]
                if toks and not any(t in low for t in toks):
                    out.append("%s %s '%s' does not reach the final analysis" % (r.get("unit_group_id"), k, c[:60]))
    return out


def _src_ref(reg, cand, now):
    return {"source_id": cand.source_id, "role": reg.get(cand.source_id)["role"], "url": cand.url, "retrieved_at": iso(now),
            "http_status": cand.http_status, "raw_sha256": cand.raw_sha256, "content_sha256": cand.content_sha256,
            "origin": cand.origin}


CHANGELOG_DATE_RE = re.compile(r"(\d{4}-\d{2}-\d{2})")


def tag_only_classification(changelog_meta):
    """Explicit classification of a Tag-only version (no GitHub Release exists, even when the CHANGELOG corroborates it).
    published_date stays null: a tag has no Release date and a date is never guessed. The CHANGELOG heading date, when the heading has
    one, is carried separately and labelled as a CHANGELOG date. It is not a release date."""
    heading = next((ch.get("heading") for ch in changelog_meta.get("chunks") or [] if ch.get("heading")), None)
    m = CHANGELOG_DATE_RE.search(heading or "")
    return {"classification": "TAG_ONLY", "github_release_exists": False, "published_date": None, "published_date_state": "UNKNOWN",
            "changelog_heading_date": m.group(1) if m else None,
            "changelog_heading_date_note": "date written in the CHANGELOG heading at the tag commit; not a Release or publication date"}


def status_line(c):
    """The release-metadata line of the bundle (evidence e2). A formal Release or prerelease keeps `release_status=...; published=...`.
    A tag has no GitHub Release: its `release_status=unknown` only says the tag is not classified as a formal release, and the line
    states `github_release_exists=false` next to it so the two are never read as one conflicting signal ("a Release of unknown status")."""
    if c.kind == "tag":
        return ("github_release_exists=false (tag only, no GitHub Release); release_status=%s (not a formal release classification); "
                "published=%s" % (c.release_status, c.published or "none, a tag has no Release date"))
    return "release_status=%s; published=%s" % (c.release_status, c.published or "unknown")


def build_analysis_input(m, decision, reg, collection, now, package_cfg, quality, changelog_cand=None, synthetic=False,
                         max_input_chars=None, pin=None, supplements=None):
    """Structured input for the agent. Section text is kept only as quote-limited line excerpts (never the whole file).

    pin: {"commit_sha", "tag", "file": PinnedFile or None, "problem": str or None}. Git-hosted primary sources are read at the
    release's own commit. Without a pinned CHANGELOG (pin None or no file) the CHANGELOG is NOT used: the bundle then has no
    section and the analysis can only be INSUFFICIENT_SOURCES. supplements: bundle entries from pinning.build_supplement."""
    c = m.candidate
    pf = (pin or {}).get("file")
    if pf is None:
        changelog_cand = None
    pid = package_cfg["id"]
    allowed = _allowed_sources(reg, pid)
    for sid in m.source_ids + ([changelog_cand.source_id] if changelog_cand is not None else []):
        if sid not in allowed:
            raise AgenticError("source %s is not allowed as analysis input" % sid)
    limit = min([quality.get("quote_limit_chars", 200)] + [reg.get(s)["project_policy"]["quote_limit_chars"] for s in allowed])
    ver = c.version or c.title
    kind = "release" if c.kind == "release" else "tag"
    skind = "RELEASE_META" if kind == "release" else "TAG_META"
    ev = [{"ref_id": "e1", "locator": "github-%s-metadata:name" % kind, "source_id": c.source_id, "url": c.url, "excerpt": ver[:limit],
           "source_kind": skind, "retrieved_at": iso(now), "content_sha256": c.content_sha256},
          {"ref_id": "e2", "locator": "github-%s-metadata:status-and-date" % kind, "source_id": c.source_id, "url": c.url,
           "excerpt": status_line(c)[:limit],
           "source_kind": skind, "retrieved_at": iso(now), "content_sha256": c.content_sha256}]
    found = _section(changelog_cand.text, c.version) if changelog_cand is not None else None
    sec_start, sec = found if found else (0, None)
    total_budget = min(max_input_chars or MAX_INPUT_CHARS, MAX_INPUT_CHARS_CEILING)
    chunks, cov = (build_chunks(sec, sec_start, max_total=total_budget, max_chunks=MAX_CHUNKS_RAISED if max_input_chars else None)
                   if sec else ([], None))
    constraints = []
    meta = {"found": sec is not None, "total_lines": len(sec) if sec else 0, "split": False, "chunks": chunks,
            "source_id": changelog_cand.source_id if changelog_cand is not None else None,
            "source_content_sha256": changelog_cand.content_sha256 if changelog_cand is not None else None,
            "url": changelog_cand.url if changelog_cand is not None else None, "source_label": "changelog",
            "source_kind": "GIT_FILE", "path": pf.path if pf else None, "commit_sha": pf.commit_sha if pf else None,
            "blob_sha": pf.blob_sha if pf else None, "repo": pf.repo if pf else None, "section_range": None, "analyzed_range": None, "unanalyzed_ranges": [], "constraints": constraints, "truncated": False}
    if sec:
        meta["section_range"] = {"first_line": sec_start + 1, "last_line": sec_start + len(sec), "nonblank_lines": cov["nonblank_lines"],
                                 "chars": cov["total_chars"]}
        meta["analyzed_range"] = ({"first_line": chunks[0]["first_line"], "last_line": chunks[-1]["last_line"], "lines": cov["analyzed_lines"],
                                   "chars": cov["analyzed_chars"]} if chunks else None)
        meta["unanalyzed_ranges"] = cov["unanalyzed_ranges"]
        meta["split"] = cov["split"]
        meta["truncated"] = bool(cov["unanalyzed_ranges"])
        constraints.append("Lines are whole. No line is cut. Quotes in evidence stay within %d chars." % limit)
        constraints.append("Input budget: %d chars per chunk, %d chars and %d chunks per bundle." % (
            MAX_CHUNK_CHARS, total_budget, MAX_CHUNKS_RAISED if max_input_chars else MAX_CHUNKS))
        if cov["split"]:
            constraints.append("The section was split at heading and bullet boundaries. Findings must be merged across chunks.")
        if cov["unanalyzed_ranges"]:
            constraints.append("Part of the section is outside the input budget and is NOT analyzed.")
    tag_sha = (pin or {}).get("commit_sha")
    srefs = [{**_src_ref(reg, c, now), "source_id": sid, "role": reg.get(sid)["role"],
              **({"tag_commit_sha": tag_sha} if tag_sha else {})} for sid in m.source_ids]
    if sec is not None:
        srefs.append({**_src_ref(reg, changelog_cand, now), "commit_sha": pf.commit_sha, "blob_sha": pf.blob_sha, "path": pf.path})
    for sp in supplements or []:
        srefs.append({"source_id": sp["source_id"], "role": reg.get(sp["source_id"])["role"], "url": sp["url"], "retrieved_at": iso(now),
                      "http_status": 200, "raw_sha256": sp["raw_sha256"], "content_sha256": sp["raw_sha256"], "origin": "AUTO",
                      "commit_sha": sp["commit_sha"], "blob_sha": sp["blob_sha"], "path": sp["path"]})
    catalog = [{"label": "release-metadata", "source_kind": skind, "source_id": c.source_id, "url": c.url}]
    if sec is not None:
        catalog.append({"label": "changelog", "source_kind": "GIT_FILE", "source_id": changelog_cand.source_id, "path": pf.path,
                        "commit_sha": pf.commit_sha, "blob_sha": pf.blob_sha, "url": pf.url})
    for sp in supplements or []:
        catalog.append({"label": sp["source_label"], "source_kind": "GIT_FILE", "source_id": sp["source_id"], "path": sp["path"],
                        "commit_sha": sp["commit_sha"], "blob_sha": sp["blob_sha"], "url": sp["url"]})
    if pin is not None and pin.get("problem"):
        constraints.append("Pinned CHANGELOG unavailable: %s. The CHANGELOG is not used." % str(pin["problem"])[:120])
    elif pin is None:
        constraints.append("No commit pin was supplied. The CHANGELOG is not used.")
    name = package_cfg.get("display_name", pid)
    labels_en = {"stable": "stable", "prerelease": "prerelease", "draft": "draft", "unknown": "unclassified"}
    labels_ja = dict(AN.STATUS_JA)
    classification = None
    if c.kind == "tag":
        # A tag candidate is never a GitHub Release (the plan drops a tag whose version has a Release). Say so explicitly.
        classification = tag_only_classification(meta)
        labels_en["unknown"], labels_ja["unknown"] = "tag only", "タグのみ"
    out = {
        "schema_version": INPUT_SCHEMA, "update_id": c.update_id, "package": pid, "product": package_cfg["product"],
        "repository": package_cfg.get("repository", pid), "prepared_at": iso(now), "prompt_version": PROMPT_VERSION,
        "quote_limit_chars": limit, "allowed_source_ids": allowed, "release_notes_body_used": False,
        "synthetic": bool(synthetic), "output_schema": "schemas/agentic-analysis.schema.json",
        "candidate": {"kind": c.kind, "version": c.version, "title": c.title, "published": c.published,
                      "release_status": c.release_status, "url": c.url, "canonical_key": c.canonical_key,
                      **({"github_release_exists": False} if c.kind == "tag" else {}),
                      "content_sha256": c.content_sha256, "source_ids": list(m.source_ids)},
        "plan_decision": {k: decision[k] for k in ("decision", "previous_content_sha256") if k in decision},
        "provenance": {"repository": package_cfg.get("repository", pid), "tag": c.version, "tag_commit_sha": tag_sha,
                       "pin_status": "PINNED" if pf is not None else "UNPINNED", "pin_problem": (pin or {}).get("problem")},
        "source_catalog": catalog, "supplements": list(supplements or []),
        "changelog_section": meta, "evidence_candidates": ev,
        "record_seed": {"title": {"en": "%s %s (%s)" % (name, ver, labels_en[c.release_status]),
                                  "ja": "%s %s(%s)" % (name, ver, labels_ja[c.release_status])},
                        "source_type": "github_release" if c.kind == "release" else "github_tag",
                        "source_references": srefs, "collection": collection.collection_block()},
    }
    if classification is not None:
        out["release_classification"] = classification
    return out


def evidence_index(bundle):
    """ref_id -> {locator, url, text, ...}. Metadata excerpts, whole CHANGELOG lines and whole supplement lines.
    Lines live in the temp bundle only. For commit-pinned bundles every line carries commit, blob, path and a permalink."""
    idx = {}
    for e in bundle["evidence_candidates"]:
        idx[e["ref_id"]] = {"locator": e["locator"], "url": e["url"], "text": e["excerpt"], "source_label": "release-metadata",
                            "source_kind": e.get("source_kind"), "source_id": e.get("source_id"), "retrieved_at": e.get("retrieved_at"),
                            "source_content_sha256": e.get("content_sha256")}
    sec = bundle["changelog_section"]
    for ch in sec.get("chunks", []):
        for ln in ch["lines"]:
            ent = {"locator": ln["locator"], "url": sec["url"], "text": ln["text"], "file_line": ln.get("file_line"),
                   "line_sha256": ln.get("line_sha256"), "source_id": sec.get("source_id"),
                   "source_content_sha256": sec.get("source_content_sha256"), "unit_id": ln.get("unit_id"), "unit_kind": ln.get("unit_kind"),
                   "source_label": "changelog"}
            if sec.get("source_kind") == "WEB":  # WP10: an official site entry page, no commit: the line is evidence by its text, url and line hash only
                ent.update(source_kind="WEB", url=sec["url"], retrieved_at=sec.get("retrieved_at"))
            elif sec.get("commit_sha"):
                ent.update(source_kind="GIT_FILE", repo=sec.get("repo"), path=sec.get("path"), commit_sha=sec["commit_sha"],
                           blob_sha=sec.get("blob_sha"), url=PIN.permalink(sec["repo"], sec["commit_sha"], sec["path"], ln["file_line"]))
            idx[ln["ref_id"]] = ent
    for sp in bundle.get("supplements") or []:
        for ln in sp["lines"]:
            idx[ln["ref_id"]] = {"locator": "%s:L%d" % (sp["path"], ln["file_line"]), "text": ln["text"], "file_line": ln["file_line"],
                                 "line_sha256": ln["line_sha256"], "source_id": sp["source_id"], "source_content_sha256": sp["raw_sha256"],
                                 "source_label": sp["source_label"], "source_kind": "GIT_FILE", "repo": sp["repo"], "path": sp["path"],
                                 "commit_sha": sp["commit_sha"], "blob_sha": sp["blob_sha"], "unit_id": None, "unit_kind": "supplement",
                                 "url": PIN.permalink(sp["repo"], sp["commit_sha"], sp["path"], ln["file_line"])}
    return idx


def source_lines(bundle):
    """label -> {meta, lines: {file_line: text}} for the git sources of a bundle (changelog and supplements)."""
    out = {}
    sec = bundle["changelog_section"]
    if sec.get("chunks") and sec.get("source_kind") != "WEB":  # a WEB entry page has no commit: no reference link (permalink) can point into it
        out["changelog"] = {"meta": sec, "kind": "GIT_FILE", "path": sec.get("path"), "commit_sha": sec.get("commit_sha"),
                            "blob_sha": sec.get("blob_sha"), "repo": sec.get("repo"),
                            "lines": {ln["file_line"]: ln for ch in sec["chunks"] for ln in ch["lines"]},
                            "span": (sec["chunks"][0]["first_line"], sec["chunks"][-1]["last_line"])}
    for sp in bundle.get("supplements") or []:
        out[sp["source_label"]] = {"meta": sp, "kind": "GIT_FILE", "path": sp["path"], "commit_sha": sp["commit_sha"],
                                   "blob_sha": sp["blob_sha"], "repo": sp["repo"], "lines": {ln["file_line"]: ln for ln in sp["lines"]},
                                   "span": (sp["first_line"], sp["last_line"])}
    return out


def input_sha256(bundle):
    return sha256_text(canonical_json(bundle))


# ----------------------------------------------------------------------------------------------- validation

def validate_analysis_output(out, bundle):
    """Returns a list of error strings. Empty means the output may be merged. Python judges structure and grounding only."""
    if not isinstance(out, dict):
        return ["$: output is not an object"]
    errs = ["schema %s" % e for e in schema.validate(out, "agentic-analysis.schema.json")]
    if errs:
        return errs
    if bundle.get("schema_version") != INPUT_SCHEMA:
        return ["bundle: unsupported schema_version"]
    if bundle.get("release_notes_body_used") is not False:
        errs.append("bundle: Release Notes body must not be used")
    if any(_forbidden(s) for s in bundle.get("allowed_source_ids", [])):
        errs.append("bundle: forbidden source in allowed_source_ids")
    if out["update_id"] != bundle["update_id"]:
        errs.append("update_id differs from the bundle")
    if out["input_sha256"] != input_sha256(bundle):
        errs.append("input_sha256 does not match the bundle (output was written for another input)")
    allowed = set(bundle["allowed_source_ids"])
    for s in out["sources"]:
        if _forbidden(s) or s not in allowed:
            errs.append("sources: %s is not an allowed source" % s[:60])
    limit = bundle["quote_limit_chars"]
    idx = evidence_index(bundle)
    excerpts = {r: v["text"] for r, v in idx.items()}
    quotes = {}
    for e in out["evidence"]:
        rid = e["ref_id"]
        if rid in quotes:
            errs.append("evidence: duplicate ref_id %s" % rid)
        elif rid not in excerpts:
            errs.append("evidence: ref_id %s is not in the bundle" % rid)
        elif e["quote"] not in excerpts[rid]:
            errs.append("evidence: quote for %s is not verbatim in the bundle excerpt" % rid)
        if len(e["quote"]) > limit:
            errs.append("evidence: quote for %s exceeds %d chars" % (rid, limit))
        quotes[rid] = e["quote"]
    errs += _check_coverage(out, bundle)
    errs += _check_quote_policy(out, quotes)
    strict = bundle.get("prompt_version") == PROMPT_VERSION
    rerrs, reftext, refmeta = _check_references(out, bundle, strict)
    errs += rerrs
    texts = {**quotes, **reftext}
    labels = {c["label"] for c in bundle.get("source_catalog", [])}
    if strict:
        if out["model"]["prompt_version"] != bundle["prompt_version"]:
            errs.append("model.prompt_version %s differs from the bundle %s" % (out["model"]["prompt_version"][:40], bundle["prompt_version"]))
        if bundle["changelog_section"]["found"] and (bundle.get("provenance") or {}).get("pin_status") not in ("PINNED", "WEB_PAGE"):
            errs.append("bundle: a CHANGELOG section without a commit pin cannot be analyzed")
    pairs = [("summary", out["summary"])]
    errs += _check_title(out, bundle)
    errs += _check_quick_summary(out)
    pairs += [("quick_summary[%d]" % i, q["text"]) for i, q in enumerate(out.get("quick_summary") or [])]
    insufficient = out["status"] == "INSUFFICIENT_SOURCES"
    found = bundle["changelog_section"]["found"]
    if not found and not insufficient:
        errs.append("status must be INSUFFICIENT_SOURCES when no CHANGELOG section for this version was found")
    for f in FIELDS:
        items = out["fields"][f]
        if insufficient and f != "unknowns" and items:
            errs.append("%s: must be empty when status is INSUFFICIENT_SOURCES" % f)
        if not items and (f == "unknowns" or not insufficient):
            errs.append("%s: at least one item is required (use an UNKNOWN item when nothing is known)" % f)
        for i, it in enumerate(items):
            where = "%s[%d]" % (f, i)
            refs = it.get("evidence_refs") or []
            kind = it["kind"]
            for r in refs:
                if r not in texts:
                    errs.append("%s: evidence_ref %s has no entry in evidence or references" % (where, r))
            if kind == "FACT" and not refs:
                errs.append("%s: FACT without evidence_refs" % where)
            if kind == "INFERENCE" and not (it.get("basis") or "").strip():
                errs.append("%s: INFERENCE without basis" % where)
            if f == "unknowns" and kind != "UNKNOWN":
                errs.append("%s: unknowns items must be UNKNOWN" % where)
            if f == "aws_developer_impact":
                if kind in ("FACT", "INFERENCE") and not refs:
                    errs.append("%s: ungrounded AWS developer impact (needs evidence_refs, else use UNKNOWN)" % where)
                errs += _check_impact(it, where, kind, refs, texts, idx, bundle, refmeta, strict)
            elif it.get("classification") or it.get("contextual"):
                errs.append("%s: classification and contextual belong to aws_developer_impact only" % where)
            for p in it.get("perspectives") or []:
                if p not in PERSPECTIVES:
                    errs.append("%s: unknown perspective %s" % (where, str(p)[:30]))
            if kind == "FACT" and AWS_RE.search(it["text"]["en"]) and not any(AWS_RE.search(texts.get(r, "")) for r in refs):
                errs.append("%s: FACT mentions AWS or Amazon but no cited quote or reviewed reference does" % where)
            if kind == "UNKNOWN" and refs:
                errs.append("%s: UNKNOWN must not cite evidence" % where)
            if strict and kind == "UNKNOWN":
                errs += Q.unknown_errors(it, where, labels)
            pairs.append((where, it["text"]))
    if strict:
        errs += _check_change_coverage(out, bundle, idx, refmeta)
    for n, t in pairs:
        ja, en = t["ja"].strip(), t["en"].strip()
        if not ja or not en:
            errs.append("%s: ja and en are both required" % n)
            continue
        if len(ja) > MAX_TEXT or len(en) > MAX_TEXT:
            errs.append("%s: text longer than %d chars" % (n, MAX_TEXT))
        if ja == en:
            errs.append("%s: ja equals en" % n)
        if len(ja) >= 10 and not CJK_RE.search(ja):
            errs.append("%s: ja text has no Japanese characters" % n)
    return errs


TITLE_MAX_CHARS = 140


def _check_title(out, bundle):
    """Optional article title written by the agent from the confirmed content. Python checks form only: both languages, the version and
    the product name present, not a version-only title (quality.title_version_only), and no title when the sources are insufficient.
    When no title is given the record keeps the version-only seed title, which the Quality Gate blocks (TITLE_VERSION_ONLY)."""
    if "title" not in out:
        return []
    if out["status"] == "INSUFFICIENT_SOURCES":
        return ["title: not allowed when status is INSUFFICIENT_SOURCES (no article is written from insufficient information)"]
    ver = (bundle.get("candidate") or {}).get("version") or ""
    tok = Q.product_token({"product": bundle.get("product")})
    errs = []
    for lang in ("en", "ja"):
        t = (out["title"].get(lang) or "").strip()
        if not t or len(t) > TITLE_MAX_CHARS:
            errs.append("title.%s: required, at most %d chars" % (lang, TITLE_MAX_CHARS))
        elif ver and ver.lstrip("v") not in t:
            errs.append("title.%s: must contain the version %s" % (lang, ver))
        elif tok and tok not in re.sub(r"[-\s]", "", t.lower()):
            errs.append("title.%s: must name the product" % lang)
        elif Q.title_version_only(t, ver, tok) or _title_content_size(t, ver, tok, lang) < TITLE_MIN_CONTENT[lang]:
            errs.append("title.%s: names only the product and a version, not the confirmed change" % lang)
    return errs


TITLE_MIN_CONTENT = {"en": 3, "ja": 8}  # words (en) or characters (ja) left after the product name, version and stability words are removed


def _title_content_size(t, ver, tok, lang):
    rest = Q._VERSION_TOKEN.sub(" ", Q._norm(t))
    if ver:
        rest = rest.replace(ver, " ").replace(ver.lstrip("v"), " ")
    rest = Q._STABILITY_WORDS.sub(" ", Q._strip_product(rest, tok))
    if lang == "en":
        return len(re.findall(r"[A-Za-z0-9]{2,}", rest))
    return len(re.sub(r"[\W_]+", "", rest))


def claim_ids_of(out):
    """claim_id -> kind, with the ids that build_record_from_output assigns (field name with '-', then -N from 1)."""
    return {"%s-%d" % (f.replace("_", "-"), i): it["kind"] for f in FIELDS for i, it in enumerate(out["fields"][f], 1)}


def _check_quick_summary(out):
    """Layer 1 (optional). Every item names existing items of fields; the label of a summary item cannot be stronger than what
    it points at (a FACT summary needs FACT items only; an UNKNOWN summary UNKNOWN items only). The count is not checked here."""
    qs = out.get("quick_summary")
    if not qs:
        return []
    if out["status"] == "INSUFFICIENT_SOURCES":
        return ["quick_summary: must be empty when status is INSUFFICIENT_SOURCES"]
    known, errs = claim_ids_of(out), []
    for i, q in enumerate(qs):
        for cid in q["claim_ids"]:
            if cid not in known:
                errs.append("quick_summary[%d]: claim id %s does not name an item of fields" % (i, cid[:40]))
        kinds = {known[c] for c in q["claim_ids"] if c in known}
        if q["kind"] == "FACT" and kinds - {"FACT"}:
            errs.append("quick_summary[%d]: a FACT summary item may point at FACT items only (use INFERENCE)" % i)
        if q["kind"] == "UNKNOWN" and kinds - {"UNKNOWN"}:
            errs.append("quick_summary[%d]: an UNKNOWN summary item may point at UNKNOWN items only" % i)
    return errs


def _check_quote_policy(out, quotes):
    """Self-imposed quote volume standard (NOT a legal limit). Every stored quote is cited by a claim, no quote text is
    stored twice, and all quotes of one record together stay within RECORD_QUOTE_BUDGET characters."""
    errs = []
    cited = set()
    for items in out["fields"].values():
        for it in items:
            cited.update(it.get("evidence_refs") or [])
    for rid in quotes:
        if rid not in cited:
            errs.append("evidence: quote %s is not cited by any claim (unused quotes are not stored)" % rid)
    seen = {}
    for rid, q in quotes.items():
        key = " ".join(q.split())
        if key in seen:
            errs.append("evidence: %s repeats the quote of %s (duplicate quotes are not stored)" % (rid, seen[key]))
        seen.setdefault(key, rid)
    total = sum(len(q) for q in quotes.values())
    if total > RECORD_QUOTE_BUDGET:
        errs.append("evidence: quotes total %d chars, over the %d char record budget (cut quotes or turn weak claims into UNKNOWN)"
                    % (total, RECORD_QUOTE_BUDGET))
    return errs


def _claims_verification(text):
    """True if text claims a check in an AWS environment and the match is not negated nearby."""
    for rx, neg in ((VERIFIED_EN, NEGATION_EN), (VERIFIED_JA, NEGATION_JA)):
        for m in rx.finditer(text):
            # The window never crosses a sentence boundary, so a negation in the previous sentence cannot cancel a claim.
            start = max(text.rfind(c, 0, m.start()) for c in ".。!?！？\n") + 1
            tail = re.split(r"[。.!?！？\n]", text[m.end():m.end() + (6 if neg is NEGATION_JA else 0)])[0]
            window = text[max(start, m.start() - 25):m.end()] + tail
            if not neg.search(window):
                return True
    return False


def _loc(v):
    return (v.get("ja") or "") + "\n" + (v.get("en") or "") if isinstance(v, dict) else str(v or "")


def _check_impact(it, where, kind, refs, quotes, idx, bundle, refmeta=None, strict=False):
    """Rules for one aws_developer_impact item (prompt v2/v3): DIRECT_IMPACT, CONTEXTUAL_IMPACT or UNKNOWN.
    quotes: ref_id -> text the claim may rely on (a verbatim quote, or the text of a verified referenced range).
    strict (v3): DIRECT_IMPACT needs a term of the documented AWS list (quality.AWS_TERMS_*) in that text, or an AWS-oriented path."""
    refmeta = refmeta or {}
    errs = []
    cls = it.get("classification")
    ctx = it.get("contextual")
    if cls is None:
        if bundle.get("prompt_version") == PROMPT_VERSION:
            errs.append("%s: classification is required (DIRECT_IMPACT, CONTEXTUAL_IMPACT or UNKNOWN)" % where)
        return errs
    if cls not in IMPACT_CLASSES:
        return ["%s: unknown classification %s" % (where, str(cls)[:30])]
    texts = [_loc(it["text"]), it.get("basis") or ""]
    if cls == "UNKNOWN":
        if kind != "UNKNOWN":
            errs.append("%s: classification UNKNOWN requires kind UNKNOWN" % where)
        if ctx:
            errs.append("%s: UNKNOWN impact must not carry contextual details" % where)
    elif cls == "DIRECT_IMPACT":
        if kind != "FACT":
            errs.append("%s: DIRECT_IMPACT requires kind FACT" % where)
        if strict:
            if not any(Q.aws_terms(quotes.get(r, "")) or Q.aws_path((refmeta.get(r) or idx.get(r) or {}).get("path")) for r in refs):
                errs.append("%s: DIRECT_IMPACT needs a cited quote or reviewed reference containing an AWS term (documented list), "
                            "or a reference to an AWS-oriented path; otherwise use CONTEXTUAL_IMPACT or UNKNOWN" % where)
        elif not any(AWS_RE.search(quotes.get(r, "")) for r in refs):
            errs.append("%s: DIRECT_IMPACT needs an evidence quote that mentions AWS or Amazon" % where)
        if ctx:
            errs.append("%s: DIRECT_IMPACT must not carry contextual details" % where)
    else:
        if kind != "INFERENCE":
            errs.append("%s: CONTEXTUAL_IMPACT requires kind INFERENCE" % where)
        if not refs:
            errs.append("%s: CONTEXTUAL_IMPACT needs evidence_refs (the official basis)" % where)
        elif not any(str(idx.get(r, {}).get("locator", "")).startswith(("CHANGELOG.md:", "ENTRY.md:")) or idx.get(r, {}).get("source_kind") in ("GIT_FILE", "WEB") and not str(idx.get(r, {}).get("locator", "")).startswith("web-entry-metadata:")
                     or (refmeta.get(r) or {}).get("kind") == "GIT_FILE" for r in refs):
            errs.append("%s: CONTEXTUAL_IMPACT must cite at least one CHANGELOG line, not only release metadata" % where)
        if not (it.get("basis") or "").strip():
            errs.append("%s: CONTEXTUAL_IMPACT needs basis" % where)
        if not isinstance(ctx, dict):
            errs.append("%s: CONTEXTUAL_IMPACT needs contextual {reasoning, assumed_aws_context, applicability_conditions, unverified_items}" % where)
        else:
            for k in CONTEXTUAL_KEYS:
                v = ctx.get(k)
                if k in ("applicability_conditions", "unverified_items"):
                    ok = isinstance(v, list) and v and all(isinstance(x, dict) and (x.get("ja") or "").strip() and (x.get("en") or "").strip() for x in v)
                else:
                    ok = isinstance(v, dict) and (v.get("ja") or "").strip() and (v.get("en") or "").strip()
                if not ok:
                    errs.append("%s: contextual.%s is missing or lacks ja/en" % (where, k))
                elif k != "unverified_items":
                    texts.extend(_loc(x) for x in (v if isinstance(v, list) else [v]))
    for t in texts:
        if _claims_verification(t):
            errs.append("%s: wording claims verification in an AWS environment (not allowed)" % where)
            break
    return errs


def _check_references(out, bundle, strict):
    """Reference links (permalink to a commit-pinned path and line range). A link is accepted only when the range was fetched into
    this bundle and the hash the agent recorded equals the hash of the fetched lines (otherwise REF_UNVERIFIED).
    Returns (errors, {ref_id: text of the range}, {ref_id: meta})."""
    refs = out.get("references") or []
    if not refs:
        return [], {}, {}
    if not strict:
        return ["references: reference links need a prompt v3 bundle"], {}, {}
    errs, texts, meta, seen = [], {}, {}, set()
    src = source_lines(bundle)
    ev_ids = set(evidence_index(bundle)) | {e["ref_id"] for e in out["evidence"]}
    for r in refs:
        rid = r.get("ref_id", "?")
        if rid in seen or rid in ev_ids or not re.match(r"^r[0-9]+$", str(rid)):
            errs.append("references: ref_id %s must be unique and look like r1, r2" % str(rid)[:20])
            continue
        seen.add(rid)
        s = src.get(r.get("source"))
        if s is None:
            errs.append("REF_UNVERIFIED: %s points at source %s which was not fetched into this bundle" % (rid, str(r.get("source"))[:30]))
            continue
        a, b = r.get("first_line"), r.get("last_line")
        if not (isinstance(a, int) and isinstance(b, int) and 1 <= a <= b):
            errs.append("references: %s needs 1 <= first_line <= last_line" % rid)
            continue
        if a < s["span"][0] or b > s["span"][1]:
            errs.append("REF_UNVERIFIED: %s lines %d-%d are outside the fetched range %d-%d of %s" % (rid, a, b, s["span"][0], s["span"][1], r["source"]))
            continue
        if b - a + 1 > Q.MAX_REF_SPAN_LINES:
            errs.append("references: %s spans more than %d lines" % (rid, Q.MAX_REF_SPAN_LINES))
            continue
        got = [s["lines"][n] for n in sorted(s["lines"]) if a <= n <= b]
        if not got:
            errs.append("REF_UNVERIFIED: %s has no fetched line in %d-%d" % (rid, a, b))
            continue
        want = PIN.range_sha256([ln["text"] for ln in got])
        if r.get("range_sha256") != want:
            errs.append("REF_UNVERIFIED: %s range_sha256 does not match the fetched lines %d-%d (compute it from the bundle lines)" % (rid, a, b))
            continue
        texts[rid] = "\n".join(ln["text"] for ln in got)
        meta[rid] = {"kind": s["kind"], "path": s["path"], "source": r["source"], "first_line": a, "last_line": b,
                     "unit_ids": sorted({ln.get("unit_id") for ln in got if ln.get("unit_id")}), "range_sha256": want}
    cited = {x for items in out["fields"].values() for it in items for x in (it.get("evidence_refs") or [])}
    for rid in seen:
        if rid not in cited:
            errs.append("references: %s is not cited by any claim" % rid)
    return errs, texts, meta


def _units_of(bundle):
    """{unit_id: {first_line, chunk_id}} for the non-heading units of the analyzed chunks."""
    out = {}
    for ch in bundle["changelog_section"].get("chunks") or []:
        for ln in ch["lines"]:
            if ln.get("unit_kind") == "item" and ln["unit_id"] not in out:
                out[ln["unit_id"]] = {"first_line": ln["file_line"], "chunk_id": ch["chunk_id"]}
    return out


def covered_units(out, idx, refmeta):
    """Units cited by a claim (a quote on one of its lines, or a reference whose range includes one of its lines)."""
    cov = set()
    for items in out["fields"].values():
        for it in items:
            for r in it.get("evidence_refs") or []:
                if idx.get(r, {}).get("unit_id"):
                    cov.add(idx[r]["unit_id"])
                cov.update((refmeta.get(r) or {}).get("unit_ids") or [])
    return cov


def _check_change_coverage(out, bundle, idx, refmeta):
    """Every CHANGELOG item unit of an analyzed chunk is cited by a claim, or listed in change_coverage as MINOR or NOT_ANALYZED
    with a reason. Mechanical: it shows that no bullet was silently dropped, not that the claims about it are right."""
    units = _units_of(bundle)
    if not units:
        return []
    errs, listed = [], set()
    unanalyzed = {c["chunk_id"] for c in (out.get("coverage") or {}).get("chunks") or [] if c.get("status") == "UNANALYZED"}
    for i, e in enumerate(out.get("change_coverage") or []):
        where = "change_coverage[%d]" % i
        if e.get("disposition") not in Q.DISPOSITIONS:
            errs.append("%s: disposition must be one of %s" % (where, ", ".join(Q.DISPOSITIONS)))
        rs = e.get("reason") or {}
        if not ((rs.get("ja") or "").strip() and (rs.get("en") or "").strip()):
            errs.append("%s: reason (ja and en) is required" % where)
        if COV.budget_excuse(rs):
            errs.append("%s: the reason blames the quote budget or quote length. That is not a reason: cite the lines with a reference link "
                        "(no quote needed) or say why the change does not matter (MINOR) or what was not read (NOT_ANALYZED)" % where)
        for u in e.get("unit_ids") or []:
            if u not in units:
                errs.append("%s: unknown unit %s" % (where, str(u)[:20]))
            listed.add(u)
        if not e.get("unit_ids"):
            errs.append("%s: unit_ids is empty" % where)
    cov = covered_units(out, idx, refmeta)
    missing = [u for u, v in units.items() if u not in cov and u not in listed and v["chunk_id"] not in unanalyzed]
    if missing:
        errs.append("change_coverage: %d CHANGELOG unit(s) are not cited by a claim and not listed as MINOR or NOT_ANALYZED: %s"
                    % (len(missing), ", ".join("%s(line %d)" % (u, units[u]["first_line"]) for u in missing[:8])))
    return errs


def _claim_texts_en(out):
    res = {}
    for f in FIELDS:
        for i, it in enumerate(out["fields"].get(f) or [], 1):
            res["%s-%d" % (f.replace("_", "-"), i)] = {"kind": it["kind"], "en": (it.get("text") or {}).get("en") or "",
                                                       "ja": (it.get("text") or {}).get("ja") or ""}
    return res


def quality_flags(out, bundle):
    """Non-blocking mechanical flags (heuristics): condition words without an applicability item, ja/en marker differences.
    They go into the record and the Quality Gate reports them as REVIEW. They are not errors and not a quality verdict."""
    idx = evidence_index(bundle)
    _, reftext, refmeta = _check_references(out, bundle, bundle.get("prompt_version") == PROMPT_VERSION)
    flags = []
    applic = set()
    for it in out["fields"]["applicability"]:
        if it["kind"] in ("FACT", "INFERENCE"):
            for r in it.get("evidence_refs") or []:
                applic.add(idx.get(r, {}).get("unit_id") or r)
                applic.update((refmeta.get(r) or {}).get("unit_ids") or [])
    for f, items in out["fields"].items():
        for i, it in enumerate(items):
            where = "%s[%d]" % (f, i)
            for code, d in Q.parity_flags(it["text"], it["kind"]):
                flags.append({"code": code, "where": where, "detail": d})
            if f in ("applicability", "unknowns") or it["kind"] != "FACT":
                continue
            for r in it.get("evidence_refs") or []:
                text = idx.get(r, {}).get("text") or reftext.get(r) or ""
                units = ([idx[r]["unit_id"]] if idx.get(r, {}).get("unit_id") else list((refmeta.get(r) or {}).get("unit_ids") or [])) or [r]
                if Q.condition_words(text) and not any(u in applic for u in units):
                    flags.append({"code": "CONDITION_WITHOUT_APPLICABILITY", "where": where,
                                  "detail": "cited source line has condition words (%s) but no applicability item cites the same unit" %
                                            ",".join(Q.condition_words(text)[:3])})
                    break
    if bundle.get("prompt_version") == PROMPT_VERSION and _units_of(bundle):
        flags += COV.important_unit_flags(out, bundle, covered_units(out, idx, refmeta))
        flags += COV.verbatim_flags(out, bundle, _claim_texts_en(out), reftext, idx)
    qs = out.get("quick_summary") or []
    for i, q in enumerate(qs):
        for code, d in Q.parity_flags(q["text"], q["kind"]):
            flags.append({"code": code, "where": "quick_summary[%d]" % i, "detail": d})
    if qs and not QUICK_SUMMARY_RANGE[0] <= len(qs) <= QUICK_SUMMARY_RANGE[1]:
        flags.append({"code": "QUICK_SUMMARY_COUNT", "where": "quick_summary",
                      "detail": "%d items; 5 to 8 are recommended (informational, not a defect)" % len(qs)})
    return flags


def _check_coverage(out, bundle):
    """Per-chunk coverage and the integration result. Bundles without a CHANGELOG section (or legacy bundles without the
    chunk list) need none. A found section of a prompt v2 bundle must have chunks, and the output must declare every one."""
    sec = bundle["changelog_section"]
    chunks = sec.get("chunks") or []
    if not chunks:
        if sec.get("found") and bundle.get("prompt_version") == PROMPT_VERSION:
            return ["bundle: a CHANGELOG section was found but the bundle has no chunks (cannot be analyzed or covered)"]
        return []
    cov = out.get("coverage")
    if not isinstance(cov, dict):
        return ["coverage: required when the bundle has chunks"]
    declared = cov.get("chunks")
    if not isinstance(declared, list) or not declared:
        return ["coverage: chunks must list every chunk of the bundle (an empty list is not accepted)"]
    errs, seen = [], {}
    for c in declared:
        cid = c.get("chunk_id")
        if cid in seen:
            errs.append("coverage: duplicate chunk %s" % cid)
        if c.get("status") not in COVERAGE_STATUSES:
            errs.append("coverage: chunk %s has unknown status %s" % (str(cid)[:20], str(c.get("status"))[:20]))
        seen[cid] = c
    want = [c["chunk_id"] for c in chunks]
    for cid in want:
        c = seen.get(cid)
        if c is None:
            errs.append("coverage: chunk %s is omitted (declare it ANALYZED or UNANALYZED with a reason)" % cid)
        elif c.get("status") == "UNANALYZED" and not (c.get("reason") or "").strip():
            errs.append("coverage: chunk %s is UNANALYZED without a reason" % cid)
    for cid in seen:
        if cid not in want:
            errs.append("coverage: unknown chunk %s" % str(cid)[:20])
    analyzed = [cid for cid in want if seen.get(cid, {}).get("status") == "ANALYZED"]
    integ = cov.get("integration") or {}
    if len(analyzed) > 1 and not integ.get("performed"):
        errs.append("coverage: integration over %d analyzed chunks is required" % len(analyzed))
    if integ.get("performed") and sorted(integ.get("chunks") or []) != sorted(analyzed):
        errs.append("coverage: integration.chunks must list exactly the analyzed chunks")
    if not analyzed and out.get("status") == "ANALYZED":
        errs.append("coverage: status ANALYZED with no analyzed chunk")
    return errs


# ----------------------------------------------------------------------------------------------- merge

def _coverage_record(out, bundle):
    """Coverage facts kept in the record: ranges and counts only, never CHANGELOG text."""
    sec = bundle["changelog_section"]
    cov = out.get("coverage") or {}
    declared = [{"chunk_id": c["chunk_id"], "status": c["status"]} for c in cov.get("chunks") or []]
    return {"section_range": sec.get("section_range"), "analyzed_range": sec.get("analyzed_range"),
            "unanalyzed_ranges": sec.get("unanalyzed_ranges", []), "split": sec.get("split", False),
            "chunks": declared, "integration_performed": bool((cov.get("integration") or {}).get("performed")),
            "constraints": list(sec.get("constraints", []))}


def _change_coverage_record(out, bundle, idx, refmeta):
    """What happened to each CHANGELOG item unit. Counts, unit ids and the agent's short reasons. No CHANGELOG text."""
    units = _units_of(bundle)
    cov = covered_units(out, idx, refmeta)
    listed = {}
    for e in out.get("change_coverage") or []:
        for u in e["unit_ids"]:
            listed[u] = e["disposition"]
    unanalyzed = {c["chunk_id"] for c in (out.get("coverage") or {}).get("chunks") or [] if c.get("status") == "UNANALYZED"}
    skipped = [u for u, v in units.items() if v["chunk_id"] in unanalyzed]
    unmapped = [u for u, v in units.items() if u not in cov and u not in listed and u not in skipped]
    return {"units_total": len(units), "cited": len([u for u in units if u in cov]),
            "minor": len([u for u, d in listed.items() if d == "MINOR" and u not in cov]),
            "not_analyzed": len([u for u, d in listed.items() if d == "NOT_ANALYZED" and u not in cov]),
            "in_unanalyzed_chunks": len(skipped), "unmapped_units": unmapped,
            "dispositions": [{"unit_ids": list(e["unit_ids"]), "disposition": e["disposition"], "reason": e["reason"]}
                             for e in out.get("change_coverage") or []]}


def build_record_from_output(out, bundle, now):
    """Merge a VALIDATED output into a v2 record. Raises AgenticError if validation fails."""
    errs = validate_analysis_output(out, bundle)
    if errs:
        raise AgenticError("; ".join(errs[:5]))
    uid = bundle["update_id"]
    cand, seed = bundle["candidate"], bundle["record_seed"]
    ev_by_id = evidence_index(bundle)
    strict = bundle.get("prompt_version") == PROMPT_VERSION
    _, reftext, refmeta = _check_references(out, bundle, strict)
    refs = []
    for e in out["evidence"]:
        src = ev_by_id[e["ref_id"]]
        ref = {"ref_id": e["ref_id"], "update_id": uid, "locator": src["locator"], "excerpt": e["quote"], "url": src["url"],
               "quote_sha256": sha256_text(e["quote"])}
        # Trace data to find the line again without storing it: file line, hash of the whole upstream line, hash of the file.
        for k_src, k_ref in (("file_line", "file_line"), ("line_sha256", "source_line_sha256"), ("source_id", "source_id"),
                             ("source_content_sha256", "source_content_sha256")):
            if src.get(k_src) is not None:
                ref[k_ref] = src[k_src]
        if strict:
            ref.update(reference_type=PIN.REF_QUOTE, source_kind=src["source_kind"], source_label=src["source_label"])
            if src["source_kind"] == "GIT_FILE":
                ref.update(repo=src["repo"], path=src["path"], source_commit_sha=src["commit_sha"], blob_sha=src["blob_sha"],
                           line_start=src["file_line"], line_end=src["file_line"], unit_ids=[src["unit_id"]] if src.get("unit_id") else [],
                           aws_terms=Q.aws_terms(src["text"]), condition_words=Q.condition_words(src["text"]))
            else:
                ref["retrieved_at"] = src["retrieved_at"]
        refs.append(ref)
    for r in out.get("references") or []:
        m = refmeta[r["ref_id"]]
        s_ = source_lines(bundle)[m["source"]]
        sha = bundle["changelog_section"]["source_content_sha256"] if m["source"] == "changelog" else s_["meta"]["raw_sha256"]
        ref = {"ref_id": r["ref_id"], "update_id": uid, "locator": "%s:L%d-L%d" % (m["path"], m["first_line"], m["last_line"]),
               "url": PIN.permalink(s_["repo"], s_["commit_sha"], m["path"], m["first_line"], m["last_line"]),
               "reference_type": PIN.REF_LINK, "source_kind": "GIT_FILE", "source_label": m["source"], "source_id": s_["meta"].get("source_id"),
               "source_content_sha256": sha, "repo": s_["repo"], "path": m["path"], "source_commit_sha": s_["commit_sha"],
               "blob_sha": s_["blob_sha"], "line_start": m["first_line"], "line_end": m["last_line"], "range_sha256": m["range_sha256"],
               "unit_ids": m["unit_ids"], "aws_terms": Q.aws_terms(reftext[r["ref_id"]]),
               "condition_words": Q.condition_words(reftext[r["ref_id"]])}
        if (r.get("note") or "").strip():
            ref["note"] = r["note"].strip()[:300]
        refs.append(ref)
    claims, sections = [], {}
    for f in FIELDS:
        sections[f] = []
        for i, it in enumerate(out["fields"][f], 1):
            cid = "%s-%d" % (f.replace("_", "-"), i)
            cl = {"claim_id": cid, "kind": it["kind"], "text": it["text"], "evidence_refs": list(it.get("evidence_refs") or [])}
            if it.get("basis"):
                cl["basis"] = it["basis"]
            if it.get("basis_i18n"):
                # Phase 1.1 root cause of MISSING_LANGUAGE_FIELD: the merge kept `basis` (a plain string with no language) and dropped the
                # localized basis the agent output schema already allows, so a Japanese page showed the English basis.
                cl["basis_i18n"] = copy.deepcopy(it["basis_i18n"])
            for k in ("classification", "contextual", "perspectives", "unknown_reason", "checked_sources", "scope"):
                if it.get(k):
                    cl[k] = copy.deepcopy(it[k])
            claims.append(cl)
            sections[f].append(cid)
    analysis = {"origin": ORIGIN, "ai_generated": True, "accuracy": "NOT_MEASURED", "fact_accuracy": FACT_ACCURACY,
                "status": out["status"], "validated": True,
                "model": {"name": out["model"]["name"], "produced_by": "kiro-agent"}, "prompt_version": out["model"]["prompt_version"],
                "input_sha256": out["input_sha256"], "sections": sections, "rules_prompt_version": bundle["prompt_version"],
                "note": "Written by the Kiro agent from the input bundle. Python validated structure and quote grounding only."}
    rec = {
        "schema_version": "adp-update-record/v2", "package": bundle["package"], "update_id": uid, "product": bundle["product"],
        "canonical_key": cand["canonical_key"], "title": copy.deepcopy(out.get("title") or seed["title"]), "summary": out["summary"],
        "primary_category": None, "related_categories": [], "version": cand["version"], "release_status": cand["release_status"],
        "published_date": {"value": cand["published"], "precision": "day",
                           "source": "web.entry_date" if cand["kind"] in ("changelog", "blog") else "github.published_at"} if cand["published"] else None,
        "updated_date": None, "retrieved_at": iso(now), "source_url": cand["url"], "source_type": seed["source_type"],
        "source_metadata": {"data_origin": "SYNTHETIC" if bundle["synthetic"] else "REAL", "analysis": analysis, "unofficial": True,
                            "repository": bundle["repository"], "changelog_section_found": bundle["changelog_section"]["found"],
                            "changelog_coverage": _coverage_record(out, bundle)},
        "content_sha256": cand["content_sha256"], "claims": claims, "flagged_claims": [], "evidence_references": refs,
        "source_references": copy.deepcopy(seed["source_references"]), "collection": seed["collection"],
        "analysis_level": 3, "pipeline_stage": "ANALYZED", "review_status": "REVIEW_REQUIRED",
        "discussion": {"key": uid, "discussion_id": None, "url": None}, "synthetic": bundle["synthetic"],
        "model_claim": out["model"]["name"],
    }
    if bundle["plan_decision"].get("decision") == "CONTENT_UPDATE":
        rec["supersedes_content_sha256"] = bundle["plan_decision"]["previous_content_sha256"]
    if bundle.get("release_classification"):
        rec["source_metadata"]["release_classification"] = copy.deepcopy(bundle["release_classification"])
    if strict:
        md = rec["source_metadata"]
        md["provenance"] = {k: (bundle.get("provenance") or {}).get(k) for k in ("repository", "tag", "tag_commit_sha", "pin_status")}
        md["source_labels"] = [c["label"] for c in bundle["source_catalog"]]
        md["change_coverage"] = _change_coverage_record(out, bundle, ev_by_id, refmeta)
        md["quality_flags"] = quality_flags(out, bundle)
    if out.get("quick_summary"):
        analysis["quick_summary"] = [{k: copy.deepcopy(q[k]) for k in ("kind", "text", "claim_ids", "action_needed") if q.get(k)}
                                     for q in out["quick_summary"]]
    analysis["output_sha256"] = AN.analysis_digest(rec)
    return rec


# ----------------------------------------------------------------------------------------------- plan handling

def narrow_plan(plan, keep, reason):
    """Return a copy of plan where NEW/CONTENT_UPDATE candidates outside `keep` become PENDING(reason)."""
    plan = copy.deepcopy(plan)
    for d in plan["candidates"]:
        if d["decision"] in ("NEW", "CONTENT_UPDATE") and d["update_id"] not in keep:
            d["decision"], d["reason_code"] = "PENDING", reason
            d.pop("previous_content_sha256", None)
    lim = plan.get("limits")
    if keep and isinstance(lim, dict) and isinstance(lim.get("this_run"), list):
        # An id narrowed to PENDING is no longer a work item of this run (a partial batch): this_run keeps only the kept ids,
        # otherwise check_plan_limits rejects a this_run id that is not NEW or CONTENT_UPDATE (schema.plan BLOCK).
        # With nothing kept (no output accepted) this_run is left as planned, so the plan stays inconsistent and the Gate BLOCKs
        # a run that produced no record.
        lim["this_run"] = [u for u in lim["this_run"] if u in keep]
    counts = {"candidates": len(plan["candidates"])}
    for key, dec in (("new", "NEW"), ("content_update", "CONTENT_UPDATE"), ("unchanged", "UNCHANGED"),
                     ("pending", "PENDING"), ("excluded", "EXCLUDED")):
        counts[key] = sum(1 for d in plan["candidates"] if d["decision"] == dec)
    counts["to_process"] = counts["new"] + counts["content_update"]
    plan["counts"] = counts
    req = plan["source_completeness"]["required"]
    plan["outcome"] = P.derive_outcome(plan["package_state"], [r["status"] for r in req], counts, [r.get("scope") for r in req])
    return plan


def select_candidates(collection, plan, select=None, latest_stable=1):
    todo = {d["update_id"] for d in plan["candidates"] if d["decision"] in ("NEW", "CONTENT_UPDATE")}
    if select:
        select = list(dict.fromkeys(select))  # repeated values count once
        bad = [s for s in select if s not in todo]
        if bad:
            raise AgenticError("not a NEW/CONTENT_UPDATE candidate: %s" % ", ".join(bad))
        return list(select)
    by_id = {m.update_id: m.candidate for m in collection.candidates}
    stable = sorted((u for u in todo if by_id[u].kind == "release" and by_id[u].release_status == "stable"),
                    key=lambda u: (by_id[u].published or "", u), reverse=True)
    return stable[:latest_stable]


# ----------------------------------------------------------------------------------------------- prepare / ingest

def resolve_pin(col, cand, cl, adapters, reg, cfg):
    """Pin the CHANGELOG of one candidate to the commit of its tag. Returns {"commit_sha", "file", "problem", "files_source", "client"}.
    Never raises for a read problem: an unpinned bundle simply has no CHANGELOG section (INSUFFICIENT_SOURCES)."""
    commit = cand.commit_sha if cand.kind == "tag" else PIN.tag_commit(col, cand.version)
    pin = {"commit_sha": commit, "tag": cand.version, "file": None, "problem": None, "files_source": None, "client": None}
    if not commit:
        pin["problem"] = "the tag of %s was not read from the tags source (no commit to pin)" % (cand.version or "?")
        return pin
    if cl is None:
        pin["problem"] = "the CHANGELOG source was not collected"
        return pin
    src = reg.get(cl.source_id)
    ad = adapters.get(cl.source_id)
    if src["eligibility_status"] != "ELIGIBLE" or _forbidden(cl.source_id) or ad is None:
        pin["problem"] = "the CHANGELOG source is not an eligible readable source"
        return pin
    pin.update(files_source=src, client=ad.client)
    try:
        pf = PIN.fetch_pinned_file(ad.client, src, cfg["repository"], cfg.get("changelog_file", "CHANGELOG.md"), commit,
                                   cfg.get("supplement_path_prefixes", []), cfg.get("supplement_paths", []))
    except (A.AdapterError, PIN.PinError) as e:
        pin["problem"] = "%s" % (getattr(e, "message_code", None) or str(e))[:80]
        return pin
    pin["file"] = pf
    return pin


def pinned_changelog_candidate(cl, pf):
    """The CHANGELOG candidate as read at the pinned commit. Line numbers equal GitHub's; the url is the commit permalink."""
    return dataclasses.replace(cl, text=pf.text, url=pf.url, content_sha256=sha256_text(normalize_text(pf.text)), raw_sha256=pf.raw_sha256,
                               http_status=pf.http_status)


def build_supplements(pin, parsed, now):
    """Fetch the supplementary files that belong to this release (commit equals the release commit). Bounded count and bytes."""
    out, total = [], 0
    for path, commit, a, b in parsed:
        if commit not in ("release", pin["commit_sha"]):
            continue
        if pin["file"] is None:
            raise AgenticError("supplement %s: the release has no pinned commit" % path)
        try:
            pf = PIN.fetch_pinned_file(pin["client"], pin["files_source"], pin["file"].repo, path, pin["commit_sha"], pin.get("prefixes", []),
                                       pin.get("exact_paths", []))
            ent = PIN.build_supplement(pf, pin["files_source"]["source_id"], len(out) + 1, a, b)
        except (A.AdapterError, PIN.PinError) as e:
            raise AgenticError("supplement %s: %s" % (path, getattr(e, "message_code", None) or e))
        total += ent["chars"]
        if total > PIN.SUPPLEMENT_MAX_TOTAL_CHARS:
            raise AgenticError("supplements exceed %d characters in total" % PIN.SUPPLEMENT_MAX_TOTAL_CHARS)
        out.append(ent)
    return out


def _web_entry_input(m, decision, reg, col, adapters, now, cfg, quality, max_input_chars):
    """Input Bundle of an official site entry (kinds changelog and blog). The adapter of one of its sources (duck-typed: it has `entry_input`) reads the per-entry Markdown
    page through its client (Permission Gate, request budget and 403/429 stop apply) and builds the bundle; this module names no product module. A page that cannot be
    read (HTTP error or unparsable) gives a bundle without a section (INSUFFICIENT_SOURCES). A budget stop, a 403/429 or a refused endpoint ends the run."""
    ad = next((adapters[s] for s in m.source_ids if hasattr(adapters.get(s), "entry_input")), None)
    if ad is None:
        raise AgenticError("%s: no adapter that can read the per-entry page (site source not in scope)" % m.update_id)
    return ad.entry_input(m, decision, reg, col, now, cfg, quality, max_input_chars)


def _require_current_prompt_contract():
    from . import generator_contracts as GC  # lazy: generator_contracts imports this module
    try:
        GC.require_current_prompt_contract()
    except GC.ContractError as e:
        raise AgenticError(str(e))


def prepare(reg, cfg, quality, adapters, now, out_dir, select=None, latest_stable=1, published=None, open_prs=None,
            orphan_branches=None, synthetic=False, session_id=None, max_input_chars=None, overrides=None, supplements=None, session_cap=None, expected_hashes=None):
    """Collect, plan, pick candidates and write analysis-input/<update_id>.json. Calls no model.
    expected_hashes: {update_id: candidate content sha256} approved by run-state-decide. When given, exactly these ids are prepared (select is
    required, latest_stable is not used) and each must be a NEW/CONTENT_UPDATE candidate of the plan built now with the same content hash;
    otherwise AgenticError before any bundle is written. Another candidate is never substituted.
    supplements: ["PATH@<40 hex commit or release>[:START-END]", ...] bounded extra primary sources (see pinning.py)."""
    _require_current_prompt_contract()  # new work only under the CURRENT prompt contract generation (PROMPT_CONTRACT_STALE otherwise)
    parsed = []
    for a in supplements or []:
        try:
            parsed.append(PIN.parse_supplement(a))
        except PIN.PinError as e:
            raise AgenticError(str(e))
    try:
        limit = PIN.supplement_file_limit(cfg)
    except PIN.PinError as e:
        raise AgenticError(str(e))
    if len(parsed) > limit:
        raise AgenticError("at most %d --supplement files per run for package %s" % (limit, cfg.get("id")))
    if len({(p, c) for p, c, _, _ in parsed}) != len(parsed):
        raise AgenticError("--supplement repeats a path")
    pid = cfg["id"]
    store = C.PrivateStore()
    try:
        col = C.collect_package(reg, pid, adapters, now, store, role_overrides=cfg.get("source_role_overrides"),
                                source_order=cfg.get("source_order"))
        divisions = DV.apply(cfg, col, reg)
        sid = session_id or "%s-agentic-%s" % (pid, iso(now).replace(":", "").replace("-", "").lower())
        plan = P.build_plan(col, sid, now, published=published, open_prs=open_prs, orphan_branches=orphan_branches,
                            max_updates=10 ** 6, synthetic=synthetic, prerelease_policy=cfg["prerelease_policy"],
                            rules=cfg.get("candidate_rules"))
        # The session limit must not pick the candidates (it keeps the lowest update_ids). Selection is explicit or
        # newest stable first, and the session limit is then applied to the selection.
        if expected_hashes is not None:
            if not select:
                raise AgenticError("expected_hashes needs an explicit selection")
            now_todo = {d["update_id"]: d["content_sha256"] for d in plan["candidates"] if d["decision"] in ("NEW", "CONTENT_UPDATE")}
            for uid in dict.fromkeys(select):
                if uid not in expected_hashes or uid not in now_todo:
                    raise AgenticError("%s is not an approved NEW/CONTENT_UPDATE candidate of the plan built now" % uid)
                if now_todo[uid] != expected_hashes[uid]:
                    raise AgenticError("%s changed after run-state-decide (content hash differs from the approved one)" % uid)
        chosen = select_candidates(col, plan, select, latest_stable)
        try:
            cap, _src = LIM.effective_session_cap(cfg["max_updates_per_session"], session_cap)
        except ValueError as e:
            raise AgenticError(str(e))
        if len(chosen) > cap:
            raise AgenticError("selection of %d exceeds the session limit %d" % (len(chosen), cap))
        todo_before = [d["update_id"] for d in plan["candidates"] if d["decision"] in ("NEW", "CONTENT_UPDATE")]
        plan = narrow_plan(plan, set(chosen), "NOT_SELECTED_FOR_AGENTIC_ANALYSIS")
        plan["limits"]["max_updates_per_session"] = cfg["max_updates_per_session"]
        plan["limits"]["effective_session_cap"] = cap  # read back by run-state-decide, which checks it against the definition
        plan["limits"]["effective_session_cap_source"] = _src
        plan["limits"]["this_run"] = list(chosen)
        plan["limits"]["carried_over"] = sorted(set(todo_before) - set(chosen))
        by_id = {m.update_id: m for m in col.candidates}
        cl = next((m.candidate for m in col.candidates
                   if m.candidate.kind == "file" and m.candidate.title == cfg.get("changelog_file", "CHANGELOG.md")), None)
        os.makedirs(os.path.join(out_dir, "analysis-input"), exist_ok=True)
        decisions = {d["update_id"]: d for d in plan["candidates"]}
        used = set()
        for uid in chosen:
            if by_id[uid].candidate.kind in ("changelog", "blog"):  # WP10: a site entry; its evidence is the per-entry Markdown page, not a git file
                write_json(os.path.join(out_dir, "analysis-input", uid + ".json"),
                           _web_entry_input(by_id[uid], decisions[uid], reg, col, adapters, now, cfg, quality, max_input_chars))
                continue
            pin = resolve_pin(col, by_id[uid].candidate, cl, adapters, reg, cfg)
            pin["prefixes"] = cfg.get("supplement_path_prefixes", [])
            pin["exact_paths"] = cfg.get("supplement_paths", [])
            sup = build_supplements(pin, parsed, now)
            used.update((e["path"], c) for e in sup for p, c, _, _ in parsed if p == e["path"])
            cl_pinned = pinned_changelog_candidate(cl, pin["file"]) if pin["file"] is not None else None
            b = build_analysis_input(by_id[uid], decisions[uid], reg, col, now, cfg, quality, cl_pinned, synthetic, max_input_chars,
                                     pin=pin, supplements=sup)
            write_json(os.path.join(out_dir, "analysis-input", uid + ".json"), b)
        if parsed and not used:
            raise AgenticError("no --supplement matches the commit of a selected release (a supplement is read at the release's own commit)")
    finally:
        store.cleanup()
    write_json(os.path.join(out_dir, "plan.json"), plan)
    summary = {"schema_version": "adp-agentic-prepare/v1", "package": pid, "prepared_at": iso(now), "package_state": plan["package_state"],
               "selected": chosen, "counts": plan["counts"], "scope": col.scope_summary(), "disabled_sources": col.disabled(),
               "release_notes_body_used": False, "model_called_by_python": False,
               "local_dry_run": bool(overrides), "registry_overrides": sorted(overrides or [])}
    if divisions is not None:
        summary["divisions"] = divisions
    write_json(os.path.join(out_dir, "prepare-summary.json"), summary)
    return summary


def ingest(reg, cfg, gate_cfg, out_dir, now, remote=None, published=None, open_prs=None, overrides=None,
           published_origin="LOCAL_DATA_DIR", output_subdir="analysis-output", decorate=None, quality_gate=None):
    """Validate analysis-output/<id>.json against analysis-input/<id>.json, build records, run the Gate, dry-run delivery,
    export a site data preview. Rejected or missing outputs are recorded and produce no record.
    output_subdir and decorate are used by the dual-agent flow (adp.dual): the final analysis is read from another directory and
    decorate(record, update_id) may add a block to source_metadata. The defaults keep the single-agent flow unchanged."""
    _require_current_prompt_contract()
    plan0 = read_json(os.path.join(out_dir, "plan.json"))
    in_dir = os.path.join(out_dir, "analysis-input")
    results, records, bundles = [], [], {}
    for fn in sorted(os.listdir(in_dir)):
        if not fn.endswith(".json"):
            continue
        uid = fn[:-5]
        bundle = read_json(os.path.join(in_dir, fn))
        bundles[uid] = bundle
        op = os.path.join(out_dir, output_subdir, fn)
        if not os.path.isfile(op):
            results.append({"update_id": uid, "result": "MISSING_OUTPUT", "errors": []})
            continue
        try:
            out = read_json(op)
        except ValueError:
            results.append({"update_id": uid, "result": "REJECTED", "errors": ["output is not valid JSON"]})
            continue
        errs = validate_analysis_output(out, bundle)
        if errs:
            results.append({"update_id": uid, "result": "REJECTED", "errors": errs[:20]})
            continue
        rec = build_record_from_output(out, bundle, now)
        # Prompt contract generation stamp (checked by candidate.prompt_contract). Written here and not in build_record_from_output, whose
        # output hash is pinned by the Phase 2 golden test; the stamp is outside analysis_digest.
        from . import generator_contracts as GC  # lazy: generator_contracts imports this module
        rec["source_metadata"]["analysis"]["prompt_contract"] = GC.prompt_contract_stamp(GC.current_prompt_contract())
        if decorate is not None:
            decorate(rec, uid)
        records.append(rec)
        res = {"update_id": uid, "result": "ACCEPTED", "errors": []}
        flags = (rec["source_metadata"].get("quality_flags") or [])
        if flags:
            res["quality_flags"] = flags[:20]  # mechanical heuristics; the Gate reports them as REVIEW
        results.append(res)
    accepted = {r["update_id"] for r in records}
    plan = narrow_plan(plan0, accepted, "AGENTIC_OUTPUT_NOT_ACCEPTED")
    run_dir = os.path.join(out_dir, "run")
    os.makedirs(os.path.join(run_dir, "updates"), exist_ok=True)
    for r in records:
        write_json(os.path.join(run_dir, "updates", r["update_id"] + ".json"), r)
    write_json(os.path.join(run_dir, "plan.json"), plan)
    gate_res = CG.run_candidate_gate(run_dir, reg, gate_cfg, published, open_prs, now, **({"quality_gate": quality_gate} if quality_gate is not None else {}))
    write_json(os.path.join(out_dir, "gate-result.json"), gate_res)
    deliveries = []
    if records and gate_res["verdict"] in ("PASS", "REVIEW") and remote is not None:
        for r in records:
            # The same payload `adp.cli deliver` would send (record, site-data detail, merged index): dry run == real run.
            try:
                raw = remote.read_main_file(DR.SITE_INDEX_PATH)
                files = DR.build_files(r, json.loads(raw.decode("utf-8")) if raw is not None else None, now)
                res = D.deliver(remote, r["update_id"], r["content_sha256"], files, gate_res, DR.pr_title(r),
                                "Dry run only.", dry_run=True)
            except (D.DeliveryError, ValueError) as e:
                res = {"state": "FAILED_REMOTE", "reason_code": getattr(e, "code", "BAD_INPUT"), "branch": None, "dry_run": True}
            deliveries.append({"update_id": r["update_id"], "state": res["state"], "reason_code": res["reason_code"],
                               "branch": res["branch"], "dry_run": res["dry_run"]})
    write_json(os.path.join(out_dir, "delivery-dry-run.json"), {"results": deliveries})
    # No site data for a BLOCKed run: a record the Gate rejects is not shown, not even as a preview.
    exportable = records if gate_res["verdict"] in ("PASS", "REVIEW") else []
    index = S.export_site_data(exportable, os.path.join(out_dir, "site-data"), now,
                               states=("REVIEW_REQUIRED", "APPROVED", "PUBLISHED"), preview=True, local_dry_run=overrides)
    summary = {"schema_version": "adp-agentic-ingest/v1", "package": cfg["id"], "generated_at": iso(now),
               "results": results, "accepted": sorted(accepted), "gate_verdict": gate_res["verdict"],
               "gate_reason_codes": gate_res["reason_codes"], "delivery_dry_run": [d["state"] for d in deliveries],
               "remote_writes": 0, "exported_items": len(index["items"]), "fact_accuracy": FACT_ACCURACY,
               "local_dry_run": bool(overrides), "registry_overrides": sorted(overrides or []),
               "published_origin": published_origin, "model_called_by_python": False}
    write_json(os.path.join(out_dir, "ingest-summary.json"), summary)
    return summary
