#!/usr/bin/env python3
"""Phase 1.1 WP1: adjudicate all 530 audit findings and write unified-findings.json and remediation-matrix.json.

The audit originals (JA 310, EN 220) are private and never stored here. `write` reads them from --inputs (default /projects/sandbox/audit-inputs),
runs measured checks and stores only structure, short paraphrased summaries, verdicts, rationales, measured counts and hashes. No audit sentence is copied.

Measured checks per finding (all re-run by `write`, nothing is copied from earlier status text):
  C1 wording presence: the wording the audit quotes as "current" is looked for, whitespace-insensitive, in the text of the rendered pages of
     (a) the audited build (commit e2aea21, published data), (b) the current official build (HEAD code, published data),
     (c) the current candidate review build (HEAD code, WP9 candidates). Official data is byte-identical to the audited data (git diff e2aea21..HEAD
     on data/site-data is empty), so a change between (a) and (b) comes from code, and a change between (b) and (c) comes from candidate content.
  C2 upstream evidence: English quotes in the audit's evidence field are looked for in the pinned upstream commit of the article
     (CHANGELOG.md first, then other files named by the audit) and in the GitHub release body. This tells whether the audit's own evidence reproduces.
  C3 source scope: the enabled source endpoint is CHANGELOG.md at the pinned commit (sources.json aidlc-git-files). A finding whose correction needs
     text that exists only in another file or a release body goes beyond the existing permission and is HUMAN_DECISION_REQUIRED.
Category and summary are labels assigned by keyword rules (TAGS below). They name the kind of problem, not a verified diagnosis.

Usage:
  python3 scripts/phase1_1_adjudicate.py write [--inputs DIR] [--dist-aud DIR] [--dist-off DIR] [--dist-cand DIR] [--upstream CLONE]
  python3 scripts/phase1_1_adjudicate.py check     # offline: validates the committed files
"""
import argparse
import collections
import html
import importlib.util
import json
import os
import re
import subprocess
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _evidence_write import write_evidence  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
EVID = ROOT / "docs" / "evidence" / "phase-1.1" / "content-quality-hardening"
FINDINGS = EVID / "unified-findings.json"
AUDITED_COMMIT = "e2aea21c420b76867e6718f86115508d95a11359"
DEFAULT_INPUTS = "/projects/sandbox/audit-inputs"


def _load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / (name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    sys.modules.setdefault(name, mod)
    spec.loader.exec_module(mod)
    return mod


FND = _load("phase1_1_findings")

VERDICTS = FND.VERDICTS
OWNERS = ("FEAT-003", "FEAT-004", "FEAT-005", "HUMAN")
# verdict -> (adjudication, final_status). Both stay inside the required vocabularies of phase1_1_findings.py.
VERDICT_MAP = {
    "FIXED_IN_CODE": ("CONFIRMED", "FIXED"),
    "FIXED_IN_DOCS": ("CONFIRMED", "FIXED"),
    "FIXED_IN_CANDIDATE": ("CONFIRMED", "DEFERRED"),
    "NOT_REPRODUCED": ("NOT_CONFIRMED", "NOT_APPLICABLE"),
    "JUSTIFIED": ("PARTIALLY_CONFIRMED", "NOT_APPLICABLE"),
    "HUMAN_DECISION_REQUIRED": ("PARTIALLY_CONFIRMED", "HUMAN_DECISION_REQUIRED"),
    "OPEN": ("CONFIRMED", "DEFERRED"),
}

# (code, regex over the audit's problem statement, English summary phrase, kind). Kind R = renderer or shared template, C = article content.
TAGS = [
    ("related_links", r"[Rr]elated links point|related updates|関連する更新", "related-update links point to distant versions", "R"),
    ("evidence_label", r"section-line|tag only, no GitHub Release|tag-status ref|tag-status", "evidence reference label or tag-status evidence", "R"),
    ("jargon", r"Internal terms are used without definition|[Uu]ndefined terms|These terms are used without|never introduced|is never introduced|is never defined", "terms used without a definition for a first-time reader", "C"),
    ("metadata_only", r"Page does not explain why|メタデータ(だけ|に限)|Metadata-only|metadata-only", "Metadata-only page wording or empty sections", "R"),
    ("aws_class", r"DIRECT_IMPACT|CONTEXTUAL|直接の影響|AWS への影響|Direct impact", "AWS impact label or framing does not match the claim text", "C"),
    ("fact_label", r"Labell?ed FACT|FACT 相当|FACT と表示|FACT と UNKNOWN|FACT and UNKNOWN|FACT に入|FACT として|as FACT|stated as FACT|is a deduction", "advice or inference shown with the FACT label, or one item under two labels", "C"),
    ("version_scope", r"累積|rolls? up|cumulative|前の版|earlier release|2\.6\.x 全体", "cumulative or earlier-version content presented as this version's change", "C"),
    ("claim_structure", r"重複|詰め|repeated|twice|duplicat|dense|独立した変更|many changes|one claim", "claim structure: duplicates, or many changes packed into one claim", "C"),
    ("dropped_condition", r"[Dd]rops|落ちて|落ち|[Oo]verstated|一般化|holds only|only for answers|applies only|条件|脱落|前提|限定|condition", "a condition or scope from the upstream text is dropped", "C"),
    ("ambiguity", r"ambiguous|曖昧|指示対象|読めて|reads as|can read as|読める|意味が不明|unclear", "ambiguous wording that a reader can take two ways", "C"),
    ("english_residue", r"英語の文|英語のまま|英文|English (sentence|text|basis)|英語が残|英語で表示|英語側|英語文", "English text shown on the Japanese page", "C"),
    ("status_line", r"人間承認済み.{0,30}確認前|Human-approved|human-approved|承認済み.{0,20}(矛盾|並び)", "approval status wording reads as contradictory", "R"),
    ("metadata_only", r"Metadata-only|metadata-only|Not analyzed|分析なし|No analysis|analysis sections", "Metadata-only page wording or empty sections", "R"),
    ("raw_markdown", r"バッククォート|Markdown|backtick|stray dash|literally|生の ", "raw Markdown markers shown to readers", "R"),
    ("evidence_label", r"section-line|引用なし|引用が付|excerpt|locator|\be2\b|重複表示|tag-status|no quote|link only|リンクのみ|evidence ref", "evidence reference label, duplicate, or missing quote or tag-status reference", "R"),
    ("aws_class", r"直接の影響|AWS への影響|AWS 開発への|AWS impact|Direct impact|AWS framing|AWS badge|AWS-impact|AWS 向け|AWS 固有|AWS 環境|names no AWS|never mentions AWS", "AWS impact label or framing does not match the claim text", "C"),
    ("fact_label", r"FACT.{0,40}(推奨|推論|助言|執筆者|分析側|判断)|(advice|inference|recommendation|analyst|prescriptive|conclusion).{0,60}FACT|labelled FACT|labeled FACT|as FACT|FACT として|FACT に入", "advice or inference shown with the FACT label", "C"),
    ("safety_condition", r"ガード|Guard|fail-open|bypass|unsafe|データ損失|data loss|上書き|overwrite|安全性|safety", "safety-relevant condition or warning is missing or weakened", "C"),
    ("dropped_condition", r"条件|脱落|落と|dropped|drops|omits the|only when|precondition|前提|限定|conditions|qualif", "a condition or scope from the upstream text is dropped", "C"),
    ("omission", r"取り上げ|omit|not covered|missing|欠落|触れて|書かれていない|記載がない|does not (mention|say|state|list)|leaves out|never says", "upstream content or caveat is not covered", "C"),
    ("jargon", r"未説明|説明がない|説明なし|説明されず|undefined|jargon|internal terms|first-time|初見|定義|is not introduced|not explained|分からない", "terms used without a definition for a first-time reader", "C"),
    ("translation", r"直訳|翻訳|意味が(取れ|通)|訳|awkward|spelling|typo|スペース|表記|用語|語順|文体|apostrophe|wording", "translation or wording quality", "C"),
    ("ui_layout", r"Mobile|Tablet|タップ|tap target|overflow|バナー|banner|並び|sort|目次|TOC|table of contents|layout|折り返|改行|スクロール|On this page|breadcrumb", "layout, sorting or navigation presentation", "R"),
    ("privacy_analytics", r"Privacy|プライバシー|Google Analytics|GA4|consent|Cookie|同意|analytics|referrer", "privacy or analytics wording or behaviour", "R"),
]
KIND = {c: k for c, _, _, k in TAGS}
PHRASE = {c: p for c, _, p, _ in TAGS}
PHRASE["other"] = "wording or accuracy issue not matched by a keyword rule"
KIND["other"] = "C"

# Finding families whose corrections need text that is outside the enabled source endpoint.
OMISSION_RX = re.compile(r"omit|not covered|missing|欠落|触れて|書かれていない|記載がない|does not (mention|say|state|list)|leaves out|never says|取り上げ|加え|adds|answer|解決|README|release page|リリースページ")


# Evidence outside the enabled endpoint (CHANGELOG.md at the pinned commit): other repository files, other commits' diffs, release bodies.
OUTSIDE_RX = re.compile(r"[\w-]+/README\.md|:README\.md|adds to README|SETUP\.md|codebuild\.yml|\.github/workflows|\) diff|release view v[\d.]+ body|release view v[\d.]+: '|"
                        r"[Oo]fficial release (notes|page)|公式リリース|リリースページ")


def sha_text(t):
    import hashlib
    return hashlib.sha256(t.encode("utf-8")).hexdigest()


def norm(s, loose=True):
    """Whitespace-insensitive form. Loose form also drops backticks and asterisks, so a literal Markdown mark in the audited build and a rendered
    code span in the current build compare equal; findings about the marks themselves use the strict form."""
    s = s.replace("\u00a0", " ")
    if loose:
        s = s.replace("`", "").replace("*", "")
    return re.sub(r"\s+", "", s)


def visible(h):
    h = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", "", h)
    return html.unescape(re.sub(r"<[^>]+>", " ", h))


def load_pages(root, loose=True):
    out = {}
    root = Path(root)
    for p in root.rglob("index.html"):
        rel = "/" + str(p.parent.relative_to(root)).replace("\\", "/") + "/"
        out[rel.replace("/./", "/")] = norm(visible(p.read_text(encoding="utf-8")), loose)
    return out


def target_path(f):
    t = f.get("対象URL・Version") or f.get("Target URL / version") or ""
    m = re.search(r"https://nobu-13\.github\.io/agentic-dev-pulse(/[^\s（）()—]*)", t)
    return m.group(1) if m else None


def version_of(f):
    t = f.get("対象URL・Version") or f.get("Target URL / version") or ""
    m = re.search(r"aidlc-(?:release|tag|metadata-only)-(v[\d.]+)", t)
    return m.group(1) if m else None


def quoted_segments(f, lang, loose=True):
    if lang == "JA":
        t = f.get("現在の記述", "")
        parts = re.findall(r"「([^」]+)」", t) or [t]
        minlen = 8
    else:
        t = f.get("Current wording", "")
        parts = [next(x for x in p if x) for p in re.findall(r"'([^']{12,})'|\"([^\"]{12,})\"|‘([^’]{12,})’|“([^”]{12,})”", t)] or [t]
        minlen = 14
    out = []
    for p in parts:
        for s in re.split(r"…|\.\.\.|\|", p):
            s = norm(s, loose)
            if len(s) >= minlen:
                out.append(s)
    return out


def pages_for(corpus, path, lang):
    if path and path in corpus:
        return [corpus[path]]
    pref = "/ja/" if lang == "JA" else "/"
    return [v for k, v in corpus.items() if (k.startswith("/ja/") if lang == "JA" else not k.startswith("/ja/"))] or list(corpus.values())


class Upstream:
    def __init__(self, clone):
        self.clone = clone
        self.cache = {}

    def git(self, *a):
        return subprocess.run(["git", "-C", self.clone] + list(a), capture_output=True, text=True)

    def resolve(self, ref):
        k = ("r", ref)
        if k not in self.cache:
            r = self.git("rev-parse", "--verify", "--quiet", ref + "^{commit}")
            self.cache[k] = r.stdout.strip() or None
        return self.cache[k]

    def show(self, commit, path):
        k = (commit, path)
        if k not in self.cache:
            r = self.git("show", "%s:%s" % (commit, path))
            self.cache[k] = r.stdout if r.returncode == 0 else None
        return self.cache[k]

    def release_body(self, tag):
        k = ("rb", tag)
        if k not in self.cache:
            r = subprocess.run(["gh", "api", "repos/awslabs/aidlc-workflows/releases/tags/" + tag, "--jq", ".body"], capture_output=True, text=True)
            self.cache[k] = r.stdout if r.returncode == 0 else ""
        return self.cache[k]


def unorm(s):
    return re.sub(r"\s+", " ", s.replace("`", "").replace("*", "")).strip().lower()


def upstream_check(f, up):
    ev = f.get("根拠となるEvidence") or f.get("Supporting evidence") or ""
    shas = [s for s in dict.fromkeys(re.findall(r"(?<![0-9a-zA-Z])([0-9a-f]{7,12})(?![0-9a-zA-Z])", ev)) if not s.isdigit() and re.search(r"[a-f]", s) and re.search(r"\d", s)]
    commits = [c for c in (up.resolve(s) for s in shas) if c]
    ver = version_of(f)
    pin = up.resolve(ver) if ver else None
    if pin and pin not in commits:
        commits.append(pin)
    quotes = [next(x for x in q if x) for q in re.findall(r"'([^']{12,200})'|\"([^\"]{12,200})\"|「([^」]{12,200})」", ev)]
    quotes = [q for q in quotes if re.search(r"[A-Za-z]{4}", q) and not re.search(r"[\u3040-\u30ff\u4e00-\u9fff]", q)]
    paths = list(dict.fromkeys(re.findall(r"([\w./-]+\.(?:md|yml|yaml|ts|json|sh|ps1))", ev)))
    other = [p for p in paths if p != "CHANGELOG.md"]
    vers = set(re.findall(r"release view (v[\d.]+)", ev))
    if ver:
        vers.add(ver)
    tot = ok = 0
    where = set()
    for q in quotes:
        q2 = unorm(q.split("...")[0].split("…")[0])
        if len(q2) < 10:
            continue
        tot += 1
        found = None
        for c in commits:
            for p in ["CHANGELOG.md"] + other:
                t = up.show(c, p)
                if t and q2 in unorm(t):
                    found = "changelog" if p == "CHANGELOG.md" else "other_file"
                    break
            if found:
                break
        if not found and "release" in ev:
            for v in vers:
                if q2 in unorm(up.release_body(v)):
                    found = "release_body"
                    break
        if found:
            ok += 1
            where.add(found)
    return {"quotes": tot, "quotes_reproduced": ok, "where": sorted(where), "other_files_named": len(other)}


def primary_tag(f, lang):
    if lang == "JA":
        t = f.get("問題点", "") + " " + f.get("日本語の修正案", "")
    else:
        t = f.get("Issue", "") + " " + f.get("Proposed English correction", "")
    for code, rx, _, _ in TAGS:
        if re.search(rx, t):
            return code
    return "other"


def all_tags(f, lang):
    t = (f.get("問題点", "") + " " + f.get("日本語の修正案", "")) if lang == "JA" else (f.get("Issue", "") + " " + f.get("Proposed English correction", ""))
    return [c for c, rx, _, _ in TAGS if re.search(rx, t)]


# ---------------------------------------------------------------------------------------------------------------------------------
# Evidence anchors per category: the code and tests that implement the renderer or candidate side of that category.
TAG_REFS = {
    "english_residue": ("RM-03", ["tests/adp/test_adp_phase11_lang_residue.py", "scripts/phase1_1_lang_residue.py"]),
    "status_line": ("RM-05", ["site/tests/round1-review.test.ts", "site/tests/round4-review.test.ts"]),
    "metadata_only": ("RM-13", ["site/tests/round2-review.test.ts", "site/tests/round3-review.test.ts"]),
    "raw_markdown": ("RM-06", ["site/tests/round3-review.test.ts", "site/tests/extract.test.ts"]),
    "evidence_label": ("RM-13", ["site/tests/round2-review.test.ts"]),
    "aws_class": ("RM-02", ["tests/adp/test_adp_phase11_aws_impact.py", "site/tests/round1-review.test.ts"]),
    "fact_label": ("RM-09", ["tests/adp/test_wp9_candidates.py"]),
    "safety_condition": ("RM-09", ["tests/adp/test_wp9_candidates.py"]),
    "dropped_condition": ("RM-09", ["tests/adp/test_wp9_candidates.py"]),
    "omission": ("RM-09", ["tests/adp/test_wp9_candidates.py"]),
    "jargon": ("RM-05", ["tests/adp/test_adp_phase11_glossary_reader.py", "site/tests/glossary.test.ts"]),
    "translation": ("RM-09", ["tests/adp/test_wp9_candidates.py"]),
    "related_links": ("RM-15", ["site/tests/round3-review.test.ts"]),
    "ui_layout": ("RM-06", ["site/tests/round2-review.test.ts"]),
    "privacy_analytics": ("RM-01", ["site/tests"]),
    "other": ("RM-09", ["tests/adp/test_wp9_candidates.py"]),
    "version_scope": ("RM-09", ["tests/adp/test_wp9_candidates.py"]),
    "claim_structure": ("RM-19", ["site/tests/round5-review.test.ts"]),
    "ambiguity": ("RM-09", ["tests/adp/test_wp9_candidates.py"]),
}

SUMMARY_MAX = 150


def page_defect_flags(corpus, path, regexes):
    """For each defect regex (applied to the whitespace-free page text) tell whether it matches the target page."""
    if not path or path not in corpus:
        return None
    t = corpus[path]
    return [bool(re.search(rx, t)) for rx in regexes]


def related_versions(text):
    m = re.search(r"Relatedupdates(.*?)Packageinformation", text)
    if not m:
        m = re.search(r"関連する更新(.*?)パッケージ情報", text)
    return re.findall(r"v\d+\.\d+\.\d+", m.group(1)) if m else []


def probe_family(fid, f, lang, tag, path, C, browser):
    """Page-structure probes for findings whose 'current wording' is a composite of separate elements and so has no verbatim anchor.
    Returns None or a dict(defects={name: (aud, off, cand)}, note=str)."""
    issue = f.get("問題点", "") + f.get("Issue", "")
    cur = f.get("現在の記述", "") + f.get("Current wording", "")
    if lang == "EN" and "Human review: Human-approved" in cur and "Not analyzed" in issue:
        d = {"approval_line_reads_as_content_verified": [bool(re.search(r"HumanreviewHuman-approved", C[k][path])) for k in ("aud", "off", "cand")]}
        return dict(defects=d, note="'Human-approved' beside 'Not analyzed'")
    if lang == "EN" and "Empty analysis sections" in issue:
        d = {"facts_none_recorded": [bool(re.search(r"FactsNonerecorded|1FactsNonerecorded", C[k][path])) for k in ("aud", "off", "cand")],
             "duplicate_on_this_page_block": [len(re.findall(r"Onthispage", C[k][path])) >= 2 for k in ("aud", "off", "cand")]}
        return dict(defects=d, note="empty analysis sections and duplicate table of contents")
    if re.search(r"Related links point to much newer", issue) and path:
        pins = ["v2.12.0", "v2.11.5", "v2.11.4"]
        d = {"related_links_are_the_three_newest_releases": [related_versions(C[k][path])[:3] == pins and path.count(pins[0]) == 0 and not any(v in path for v in pins) for k in ("aud", "off", "cand")]}
        return dict(defects=d, note="related-update list")
    if re.search(r"section-line", cur + issue) and path:
        d = {"section_line_locator_shown": [bool(re.search(r"section-line-\d+", C[k][path])) for k in ("aud", "off", "cand")]}
        return dict(defects=d, note="internal locator label")
    if re.search(r"no e2 / tag-status", cur) and path:
        d = {"no_tag_status_evidence_ref": [not re.search(r"github-tag-commit-metadata:status-and-date", C[k][path]) for k in ("aud", "off", "cand")]}
        return dict(defects=d, note="tag-only status asserted without a tag-status evidence reference")
    if re.search(r"tag only, no GitHub Release", cur + issue) and path:
        d = {"tag_status_evidence_is_a_commit_page_link": [bool(re.search(r"github-tag-commit-metadata:status-and-date", C[k][path])) for k in ("aud", "off", "cand")]}
        return dict(defects=d, note="tag-only status evidence")
    return None


AWS_COUNT_RX = re.compile(r"(?:Directimpactclaims|直接の影響の主張)(\d+)")


def aws_probe(f, lang, path, C):
    """Badge findings (the audit says the page shows a direct AWS impact): read the direct-impact claim count of the status panel in each build."""
    text = f.get("問題点", "") + f.get("現在の記述", "") + f.get("Issue", "") + f.get("Current wording", "") + f.get("該当箇所", "") + f.get("Location", "")
    if not path or "/updates/aidlc-" not in path or not re.search(r"直接の影響(あり| ?公式)|直接の影響の主張 ?1|Direct impact stated|Direct impact:|[Cc]lassified DIRECT_IMPACT|'Direct impact", text):
        return None
    counts = []
    for k in ("aud", "off", "cand"):
        m = AWS_COUNT_RX.search(C[k].get(path, ""))
        counts.append(int(m.group(1)) if m else None)
    if counts[0] is None:
        return None
    return dict(defects={"direct_impact_claims_shown": [bool(c) for c in counts]}, note="direct-impact claim count on the status panel: audited %s, official %s, candidate %s" % tuple(counts))


def evaluate(fid, f, ctx):
    lang = fid[:2]
    path = target_path(f)
    ver = version_of(f)
    tag = primary_tag(f, lang)
    tags = list(dict.fromkeys(all_tags(f, lang)))
    sev = f["_sev"]
    C, CS = ctx["loose"], ctx["strict"]
    strict = tag == "raw_markdown"
    D = CS if strict else C
    segs = quoted_segments(f, lang, not strict)
    pa, po, pc = (pages_for(D[k], path, lang) for k in ("aud", "off", "cand"))
    inaud = [s for s in segs if any(s in p for p in pa)]
    off_gone = [s for s in inaud if not any(s in p for p in po)]
    cand_gone = [s for s in inaud if not any(s in p for p in pc)]
    up = upstream_check(f, ctx["up"])
    facts = []
    if segs:
        facts.append({"kind": "wording_presence", "segments": len(segs), "found_in_audited_build": len(inaud), "gone_from_current_official_build": len(off_gone),
                      "gone_from_candidate_review_build": len(cand_gone), "audited_commit": AUDITED_COMMIT[:7]})
    if up["quotes"]:
        facts.append({"kind": "upstream_quotes", "quotes": up["quotes"], "reproduced_at_pinned_upstream": up["quotes_reproduced"], "found_in": up["where"]})
    probe = probe_family(fid, f, lang, tag, path, C, ctx["browser"]) if path and all(path in C[k] for k in C) else None
    verdict = owner = None
    why = []
    refs = TAG_REFS.get(tag, TAG_REFS["other"])
    repro = "NOT_ANCHORED_BY_WORDING"
    if inaud or probe:
        repro = "REPRODUCED_AT_AUDITED_BUILD"
    # source-scope check (C3)
    omission = bool(OMISSION_RX.search(f.get("問題点", "") + " " + f.get("Issue", "")))
    ev = f.get("根拠となるEvidence") or f.get("Supporting evidence") or ""
    issue = f.get("問題点", "") + f.get("Issue", "")
    named_outside = bool(OUTSIDE_RX.search(ev) or OUTSIDE_RX.search(issue))
    out_of_scope = tag not in ("metadata_only", "status_line", "evidence_label") and (
        (bool(set(up["where"]) & {"other_file", "release_body"}) and omission) or named_outside)
    if out_of_scope and not (set(up["where"]) & {"other_file", "release_body"}):
        up["where"] = sorted(set(up["where"]) | {"file_or_release_body_named_by_the_audit"})
    aws = aws_probe(f, lang, path, C) if tag == "aws_class" else None
    if aws and not probe:
        probe = aws
    if probe:
        d = probe["defects"]
        facts.append({"kind": "page_probe", "note": probe["note"], "defect_present_audited_official_candidate": {k: v for k, v in d.items()}})
        aud_any = any(v[0] for v in d.values())
        off_any = any(v[1] for v in d.values())
        cand_any = any(v[2] for v in d.values())
        if not aud_any:
            verdict, owner = "NOT_REPRODUCED", None
            why.append("the defect marker is not present on the audited page")
            repro = "NOT_REPRODUCED"
        elif not off_any:
            verdict = "FIXED_IN_CODE"
            why.append("every probed defect marker is present at the audited build and absent from the current official build (data unchanged since the audit)")
        elif not cand_any and tag != "related_links":
            verdict = "FIXED_IN_CANDIDATE"
            why.append("the defect marker is gone from the candidate review build only")
        else:
            gone = [k for k, v in d.items() if v[0] and not v[1]]
            verdict, owner = "OPEN", "FEAT-004" if KIND[tag] == "C" or tag == "evidence_label" else "UNOWNED_RENDERER"
            why.append("defect marker(s) %s still present in the current official build%s" % (sorted(k for k, v in d.items() if v[1]), "; already gone: %s" % sorted(gone) if gone else ""))
            if gone:
                repro = "PARTIALLY_REPRODUCED"
    elif out_of_scope:
        verdict, owner = "HUMAN_DECISION_REQUIRED", "HUMAN"
        why.append("the audit's own evidence for the missing information comes from %s, not from the enabled source endpoint (CHANGELOG.md at the pinned commit). "
                   "Adding it would exceed the existing source permission (sources.json aidlc-git-files lists only contents/CHANGELOG.md; aidlc-release-notes is UNCONFIRMED, decision H-1)" % "/".join(sorted(set(up["where"]) - {"changelog"})))
    elif inaud:
        if len(off_gone) == len(inaud):
            if KIND[tag] == "R" or tag in ("english_residue", "aws_class"):
                verdict = "FIXED_IN_CODE"
                why.append("all %d quoted segments are found in the audited build and none in the current official build; official data is unchanged since the audit, so the renderer changed the text" % len(inaud))
            else:
                verdict, owner = "OPEN", "FEAT-004"
                why.append("the quoted wording no longer appears in the official build although the official data is unchanged, so the renderer re-composed it, "
                           "but the %s issue is a content question that a re-composed sentence order does not settle" % PHRASE[tag])
                repro = "PARTIALLY_REPRODUCED"
        elif off_gone and len(cand_gone) < len(inaud):
            verdict, owner = "OPEN", "FEAT-004" if KIND[tag] == "C" else "UNOWNED_RENDERER"
            why.append("%d of %d quoted segments are gone from the current official build, the rest remain" % (len(off_gone), len(inaud)))
            repro = "PARTIALLY_REPRODUCED"
        elif len(cand_gone) == len(inaud):
            verdict = "FIXED_IN_CANDIDATE"
            why.append("all %d quoted segments are found at the audited build, %d remain in the current official build and none in the candidate review build: "
                       "the candidate record replaced the wording (unregistered, human review pending). Whether the replacement resolves the reader risk is for the independent re-audit" % (len(inaud), len(inaud) - len(off_gone)))
        else:
            verdict, owner = "OPEN", "FEAT-004" if KIND[tag] == "C" else "UNOWNED_RENDERER"
            if cand_gone:
                why.append("%d of %d quoted segments are replaced in the candidate, the rest remain in both builds" % (len(cand_gone), len(inaud)))
                repro = "PARTIALLY_REPRODUCED"
            else:
                why.append("the quoted wording is present at the audited build, the official build and the candidate review build")
    else:
        verdict, owner = "OPEN", "FEAT-004" if KIND[tag] == "C" else "UNOWNED_RENDERER"
        why.append("the audit's 'current wording' is a description or a composite of separate elements, so no verbatim anchor exists in any build; "
                   "the finding is classified from its problem statement only and is not re-measured")
        if up["quotes"] and up["quotes_reproduced"] == up["quotes"]:
            why.append("the audit's upstream evidence reproduces at the pinned commit (%d of %d quotes), so the premise is sound" % (up["quotes_reproduced"], up["quotes"]))
    if verdict == "OPEN" and up["quotes"] and up["quotes_reproduced"] < up["quotes"]:
        why.append("only %d of %d upstream quotes cited by the audit were found at the pinned commit or release body, so part of the audit's evidence is not reproduced" % (up["quotes_reproduced"], up["quotes"]))
    if verdict == "OPEN" and up["quotes"] and up["quotes_reproduced"] == up["quotes"] and inaud:
        why.append("the audit's upstream evidence reproduces at the pinned commit (%d of %d quotes)" % (up["quotes_reproduced"], up["quotes"]))
    if verdict == "FIXED_IN_CODE":
        facts.append({"kind": "code_ref", "commit_range": "%s..HEAD" % AUDITED_COMMIT[:7], "tests": refs[1], "remediation": refs[0]})
    if verdict == "FIXED_IN_CANDIDATE":
        facts.append({"kind": "candidate_ref", "path": "docs/evidence/phase-1.1/content-quality-hardening/candidates/" + (("aidlc-" + path.split("aidlc-", 1)[1].strip("/")) if path and "aidlc-" in path else "<article>"), "tests": refs[1]})
    loc = " ".join((f.get("Location") or f.get("該当箇所") or "").split())
    loc = re.sub(r"[「」\"'].*", "", loc).strip(" ,(（") if lang == "EN" else ""
    return dict(loc=loc[:60], fid=fid, lang=lang, ver=ver, tag=tag, tags=tags, sev=sev, verdict=verdict, owner=owner, why=why, facts=facts, refs=refs, repro=repro,
                conf=f.get("Confidence") or (f.get("Severity / Confidence", "/").split("/")[-1].strip()))


# ---------------------------------------------------------------------------------------------------------------------------------
# Findings checked by a dedicated probe (browser run, hash recomputation or page structure). Each entry is the measured result of a run
# recorded under docs/evidence/phase-1.1/content-quality-hardening/finding-probes.json; `write` re-reads that file.
PROBES_FILE = EVID / "finding-probes.json"
PASS2_FILE = EVID / "feat004-pass2.json"


def manual(fid, probes):
    p = probes.get(fid)
    return p


def glossary_terms():
    sys.path.insert(0, str(ROOT / "src"))
    from adp import glossary as G  # noqa: E402
    return [e["term"] for e in G.load("aidlc")["entries"]]


def jargon_probe(f, lang, path, C, terms):
    """Terms the audit names (comma or slash separated list in 'current wording'), and how many are glossary terms shown with a terms box."""
    cur = f.get("Current wording", "") if lang == "EN" else f.get("問題点", "")
    named = [t.strip(" .'`") for t in re.split(r",|/|、", cur) if 1 < len(t.strip()) < 40]
    if lang == "JA":
        named = [t for t in re.findall(r"[A-Za-z][A-Za-z ._'-]{1,30}", cur)]
    named = [t for t in dict.fromkeys(named) if t]
    low = {t.lower(): t for t in terms}
    covered = [t for t in named if t.lower() in low or t.lower().rstrip("s") in low]
    box = {k: bool(path and path in C[k] and (re.search(r"glossary", C[k][path]) or re.search(r"用語", C[k][path]))) for k in ("aud", "off", "cand")}
    return named, covered, box


def summarize(r):
    s = "%s %s: %s" % (r["sev"], (r["ver"] or "site-wide"), PHRASE[r["tag"]])
    if r.get("loc") and r["loc"] not in ("（上記）", "(上記)"):
        s += " (at %s)" % r["loc"]
    return s[:SUMMARY_MAX]


def finalize(r, f, block_sha):
    v = r["verdict"]
    adj, fin = VERDICT_MAP[v]
    if r.get("adjudication"):
        adj = r["adjudication"]
    if r.get("final_status"):
        fin = r["final_status"]
    owner = r["owner"]
    if v == "OPEN" and owner == "UNOWNED_RENDERER":
        owner = "FEAT-004" if r["tag"] == "metadata_only" else "UNASSIGNED"
    if v == "FIXED_IN_CANDIDATE":
        owner = owner or "FEAT-004"
    if v == "OPEN" and r["repro"] == "NOT_ANCHORED_BY_WORDING" and not r.get("adjudication"):
        adj = "PARTIALLY_CONFIRMED"
    rationale = "; ".join(r["why"])
    if v == "FIXED_IN_CANDIDATE":
        rationale += ". Not published: the candidate is unregistered and needs human approval; FEAT-004 re-checks the meaning"
    if v == "OPEN" and owner == "UNASSIGNED":
        rationale += ". No feature of this task changes the renderer for this item, so it stays open"
    refs = [{"file": "site/dist built at %s and at HEAD (scratch, not committed)" % AUDITED_COMMIT[:7], "commit": AUDITED_COMMIT[:7], "test": None}]
    for t in r["refs"][1]:
        refs.append({"file": t, "commit": "HEAD", "test": t if "test" in t else None})
    return {
        "original_id": r["fid"], "language": r["lang"], "version": r["ver"], "claim_id": None, "severity": r["sev"], "confidence": next((c for c in ("HIGH", "MEDIUM", "LOW") if (r["conf"] or "").upper().startswith(c)), None),
        "root_cause": "RC-" + r["tag"].upper().replace("_", "-"), "evidence": r["facts"], "reproduction_result": r["repro"], "adjudication": adj,
        "remediation_id": r["refs"][0] if v in ("FIXED_IN_CODE", "FIXED_IN_CANDIDATE", "FIXED_IN_DOCS") else None,
        "affected_files": sorted({x["file"] for x in refs[1:]}), "regression_test": "; ".join(t for t in r["refs"][1] if "test" in t) if v.startswith("FIXED") else None,
        "final_status": fin, "adjudication_detail": "%s (%s)" % (v, r["repro"]), "status_detail": "owner %s" % (owner or "none") if v in ("OPEN", "FIXED_IN_CANDIDATE", "HUMAN_DECISION_REQUIRED") else "closed: %s" % v,
        "category": r["tag"], "summary": summarize(r), "verdict": v, "owner": owner, "rationale": rationale, "evidence_refs": refs,
        "input_block_sha256": block_sha,
    }


def run(a):
    F = {}
    sys.path.insert(0, str(ROOT / "scripts"))
    P = _load("phase1_1_audit_parse")
    parsed = P.run(a.inputs)
    assert parsed["status"] == "PASS", parsed["problems"]
    blocks = {x["id"]: x["block_sha256"] for lang in ("JA", "EN") for x in parsed["inputs"][lang]["findings"]}
    for lang, fname, head in (("JA", P.JA_FILE, P.JA_HEAD), ("EN", P.EN_FILE, P.EN_HEAD)):
        lines = (Path(a.inputs) / fname).read_text(encoding="utf-8").split("\n")
        bl, _ = P._split_blocks(lines, lang, head)
        for i, nxt, m in bl:
            end, _ = P._trim_block(lines, i, nxt, lang)
            fields, _ = P._fields(lines, i, end, lang)
            fields["_sev"] = m.group(2)
            F[m.group(1)] = fields
    assert sorted(F) == sorted(FND.expected_ids())
    ctx = {"loose": {k: load_pages(d) for k, d in (("aud", a.dist_aud), ("off", a.dist_off), ("cand", a.dist_cand))},
           "strict": {k: load_pages(d, False) for k, d in (("aud", a.dist_aud), ("off", a.dist_off), ("cand", a.dist_cand))},
           "up": Upstream(a.upstream), "browser": None}
    probes = json.loads(PROBES_FILE.read_text(encoding="utf-8"))["findings"]
    pass2 = json.loads(PASS2_FILE.read_text(encoding="utf-8"))["findings"]  # FEAT-004 pass 2: verdicts measured or read per finding (scripts/phase1_1_feat004_pass2.py)
    assert not set(pass2) & set(probes), "a finding is in both probe files"
    probes = {**probes, **pass2}
    terms = glossary_terms()
    out = []
    for fid in FND.expected_ids():
        f = F[fid]
        r = evaluate(fid, f, ctx)
        lang = fid[:2]
        if r["tag"] == "jargon" and r["verdict"] == "OPEN":
            named, covered, box = jargon_probe(f, lang, target_path(f), ctx["loose"], terms)
            if named:
                r["facts"].append({"kind": "glossary_coverage", "terms_named": len(named), "terms_in_verified_glossary": len(covered), "terms_box_on_page_audited_official_candidate": [box["aud"], box["off"], box["cand"]]})
                r["why"].append("%d of %d named terms are in the verified glossary (adp.glossary, %d terms); the terms box is %s on the official page and was %s at the audit"
                                % (len(covered), len(named), len(terms), "shown" if box["off"] else "not shown", "shown" if box["aud"] else "absent"))
                if box["off"] and not box["aud"] and covered and len(covered) == len(named):
                    r["verdict"], r["owner"] = "FIXED_IN_CODE", None
                else:
                    r["owner"] = "FEAT-004"
        mp = manual(fid, probes)
        if mp:
            r.update(verdict=mp["verdict"], owner=mp.get("owner"), repro=mp["reproduction_result"], adjudication=mp.get("adjudication"), final_status=mp.get("final_status"))
            r["why"] = [mp["rationale"]]
            r["facts"].append({"kind": "dedicated_probe", "probe": mp["probe"], "result": mp["result"]})
            if mp.get("remediation"):
                r["refs"] = (mp["remediation"], mp.get("tests", r["refs"][1]))
            if mp.get("category"):
                r["tag"] = mp["category"]
        out.append(finalize(r, f, blocks[fid]))
    return out


def validate_final(data):
    errs = FND.validate_entries(data)
    for e in data:
        if e.get("verdict") not in VERDICTS:
            errs.append("%s: verdict %r" % (e["original_id"], e.get("verdict")))
        if not (e.get("rationale") or "").strip():
            errs.append("%s: empty rationale" % e["original_id"])
        if e.get("verdict") in ("OPEN", "FIXED_IN_CANDIDATE") and e.get("owner") not in OWNERS + ("UNASSIGNED",):
            errs.append("%s: open finding without owner" % e["original_id"])
        if len(e.get("summary") or "") > SUMMARY_MAX:
            errs.append("%s: summary too long" % e["original_id"])
    return errs


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=["write", "check"])
    ap.add_argument("--inputs", default=os.environ.get("ADP_AUDIT_INPUTS", DEFAULT_INPUTS))
    ap.add_argument("--dist-aud", default="/projects/sandbox/_fe2/dist-aud")
    ap.add_argument("--dist-off", default="/projects/sandbox/_fe2/dist-off")
    ap.add_argument("--dist-cand", default="/projects/sandbox/_fe2/review/dist")
    ap.add_argument("--upstream", default="/projects/sandbox/_ja013_up")
    a = ap.parse_args(argv)
    if a.cmd == "write":
        data = run(a)
        errs = validate_final(data)
        for e in errs:
            print("ERROR", e)
        if errs:
            return 1
        write_evidence(FINDINGS, json.dumps(data, indent=2, ensure_ascii=False) + "\n")
        print("written", FINDINGS.name, dict(sorted(collections.Counter(e["verdict"] for e in data).items())))
        return 0
    data = json.loads(FINDINGS.read_text(encoding="utf-8"))
    errs = validate_final(data)
    for e in errs:
        print("ERROR", e)
    print("unified findings", "OK" if not errs else "FAILED", dict(sorted(collections.Counter(e["verdict"] for e in data).items())))
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
