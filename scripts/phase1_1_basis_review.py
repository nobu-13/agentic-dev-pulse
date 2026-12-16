#!/usr/bin/env python3
"""Phase 1.1 FEAT-004 (WP3): per-string meaning review of the 120 machine-drafted Japanese `basis_i18n` explanations.

Output: docs/evidence/phase-1.1/content-quality-hardening/basis-ja-review.json

This is an IMPLEMENTER review (the same agent that drafted and fixed the strings), not an independent review. Independent review comes later.
Each string was read against (1) the English basis, (2) the claim it explains, (3) the cited CHANGELOG line(s) at the pinned upstream commit,
(4) the applicability, condition and safety limits the English states. "No unmarked English in the Japanese" is NOT a pass criterion.
Verdicts: OK (meaning matches), FIXED (the Japanese differed in meaning or wording and was replaced in scripts/_wp9/ja_part*.py, then the candidates
were regenerated), ESCALATE (a human must decide; the Japanese was kept).

Only the reviewed verdict and a short reason are stored. The English basis and the Japanese are the candidates' own text. Cited source lines are
recorded by reference (update id, claim id, ref id, line range), not copied.

Usage:
  python3 scripts/phase1_1_basis_review.py write    # rebuilds the file (needs the approved records in data/updates and git history for ja_before)
  python3 scripts/phase1_1_basis_review.py check    # offline: validates the committed file against candidates/basis-ja-drafts.json
"""
import json
import re
import subprocess
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _evidence_write import write_evidence  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from adp import publish_check as PC  # noqa: E402
EVID = ROOT / "docs" / "evidence" / "phase-1.1" / "content-quality-hardening"
DRAFTS = EVID / "candidates" / "basis-ja-drafts.json"
OUT = EVID / "basis-ja-review.json"
BASELINE_COMMIT = "44baf85"  # the drafts before FEAT-004
UPSTREAM_CHECKED = "pinned source_commit_sha of each cited evidence reference (CHANGELOG.md only)"

# Per-string results beyond OK. index -> (verdict, reason). Indexes are positions in basis-ja-drafts.json pairs.
REVIEWED = {
    0: ("FIXED", "The cited lines (L16 and L23 of the v0.1.7 CHANGELOG section) say a developer's guide for running CodeBuild locally and --local-run-dir support were added. "
                 "The draft said 'ローカルの CodeBuild ガイド', which reads as a local copy of a guide, not a guide for running CodeBuild locally. Replaced with the accurate noun phrase. The not-stated limit and the 'consideration, not a stated use' hedge are kept."),
    6: ("FIXED", "The cited line says agent-driven setup drops the manual steps (the setup no longer needs them). The draft said '手動手順が削除された', which reads as steps deleted from a document, and "
               "rendered 'suggested check' as '推奨される確認' (recommended), a stronger word than the English 'suggested'. Now 'をなくすと述べている' and '提案される確認'."),
    28: ("OK", "The approved English names an internal role ('the integration agent's recommendation'). The candidate English was already reworded by review round 4 (S-1) to 'a recommendation of this analysis', which the Japanese 'この分析による推奨' matches. "
                "The retirement, failure and `next` facts and the unknown-script limit match the cited line L26."),
    44: ("ESCALATE", "The English basis, also in the candidate, says 'the integration reading', an internal role term that review round 4 (S-1) removed elsewhere but not here. The Japanese says 'この分析の解釈', which keeps the hedge and is the reader-facing wording. "
                  "The joined facts (Reverse Engineering reaches its gate in many-repository workspaces; add-repo at any stage) match lines L55 and L56. Whether the English should drop the role term is a human wording decision; the Japanese was kept."),
    59: ("OK", "A first attempt in this task restored 'integration agent' and 'two agents' in the Japanese. That was reverted: the candidate English was reworded by review round 4 (S-1) to 'the reasoning of this analysis' so readers never see pipeline wording, "
                "and the Japanese 'この分析による推論' now matches the candidate English. The CHANGELOG facts (unattended driver, exit 1; L14, L15) match. The dropped 'both agents' signal is a conscious round 4 decision, noted in global_notes."),
    60: ("OK", "As string 59: reverted to 'この分析の解釈', which matches the candidate English ('the interpretation of this analysis'). The source statement (team-owned Units converge through a pinned, human-gated merge; L11) is unchanged."),
    86: ("FIXED", "The candidate English glosses 'bare fixtures' as '(minimal test data)'. The Japanese kept the loanword 'fixture' with no gloss, so a reader of the Japanese page lacked the explanation the English gives. Now '素の fixture(最小限のテストデータ)'. "
                 "The CHANGELOG facts (--test-run removed, SDK/TUI drivers, AIDLC_SKIP_ARTIFACT_GUARD=1 the sole remaining bypass; L7, L12) and the 'no AWS service named, link is an assumption' limit match."),
}
# Fixed only for a spacing defect: a stray ASCII space after 'は' before 'この分析' (strings 104, 105, 108, 109, 110, 111). The meaning matched the English.
SPACING = {104, 105, 108, 109, 110, 111}

# Hedge families: the English limit marker and the Japanese words that carry it. A missing family in the Japanese is a mechanical warning.
HEDGES = [
    ("not_stated", re.compile(r"(not stated|does not (say|state|describe|mention|name|give|tell)|do not (describe|name)|is not in|not in the (source|sources|changelog)|names? no|no source line|not described|contains no|gives no|lists no|has no)", re.I),
     re.compile(r"(書かれて|述べて|説明して|挙げて|言及して|含ま|ない|示して|記載)")),
    ("assumption", re.compile(r"assum", re.I), re.compile(r"仮定")),
    ("inference", re.compile(r"(infer|reasoned|reasoning|derive|deduce|a reading|\\breading of|integration reading|interpretation|judgment|follows from|restates|combines)", re.I), re.compile(r"(推論|推測|導|解釈|読み|判断|言い直|組み合わせ|から.*する)")),
    ("suggestion", re.compile(r"(suggest|consideration|recommend|precaution|\\badvice\\b|advisable)", re.I), re.compile(r"(提案|検討|推奨|予防|助言|勧め)")),
]
TOKEN = re.compile(r"(`[^`]+`|--[a-z][a-z-]*|#\d+|\b\d+(?:\.\d+)+\b|\b[A-Z][A-Z_]{3,}\b|\bL\d+\b|\bexit \d\b|\b\d+\b)")


def tokens(s):
    return sorted(set(t.strip("`") for t in TOKEN.findall(s)))


def mech(en, ja):
    res = {"tokens_missing_in_ja": [t for t in tokens(en) if t not in ja and t not in ("L",)], "hedge_families_missing_in_ja": []}
    for name, en_re, ja_re in HEDGES:
        if en_re.search(en) and not ja_re.search(ja):
            res["hedge_families_missing_in_ja"].append(name)
    return res


def uses_of(basis_list):
    """{english basis: [{update_id, claim_id, kind, refs:[{ref_id, line_start, line_end}]}]} from the approved records (read only)."""
    out = {}
    for f in PC.registered_revision_paths(str(ROOT / "data")):
        p = Path(f)
        rec = json.loads(p.read_text(encoding="utf-8"))
        refs = {e.get("ref_id"): e for e in rec.get("evidence_references") or []}
        for c in rec.get("claims") or []:
            b = c.get("basis")
            if b in basis_list:
                out.setdefault(b, []).append({
                    "update_id": p.parent.parent.name, "claim_id": c["claim_id"], "kind": c.get("kind"),
                    "refs": [{"ref_id": r, "line_start": (refs.get(r) or {}).get("line_start"), "line_end": (refs.get(r) or {}).get("line_end")} for r in c.get("evidence_refs") or []]})
    return out


def candidate_ja():
    """{approved English basis: {"en": set, "ja": set}} of the basis_i18n values on the candidate claims that replace the approved claims carrying that basis."""
    out = {}
    for f in PC.registered_revision_paths(str(ROOT / "data")):
        rec = json.loads(Path(f).read_text(encoding="utf-8"))
        cpath = EVID / "candidates" / rec["update_id"] / "record.candidate.json"
        cand = {c["claim_id"]: c for c in json.loads(cpath.read_text(encoding="utf-8")).get("claims") or []}
        for c in rec.get("claims") or []:
            cc = cand.get(c["claim_id"])
            if c.get("basis") and cc and (cc.get("basis_i18n") or {}).get("ja"):
                e = out.setdefault(c["basis"], {"en": set(), "ja": set()})
                e["en"].add(cc["basis_i18n"]["en"])
                e["ja"].add(cc["basis_i18n"]["ja"])
    return out


ROUND_FIX_NOTE = "The candidate text differs from the draft because an earlier independent-review round edited it (scripts/_wp9/round*.py). Checked here for meaning: "
# index -> what the round changed and why the meaning still matches (the English of the same candidate claim was read).
ROUND_FIX_MEANING = {
    94: "FEAT-004 pass 2 (finding JA-074, F4 text fix) edited the English and Japanese of the claim and its basis together: the basis now also says that approve and answer refuse to commit unless a real human acted (CHANGELOG L9), and that stopping on a refusal and not imitating a human turn is the analysis's own reasoning. Both languages say the same; the inference limit is kept and the added advice is labelled as not stated by the source.",
    33: "the round added the official-glossary sentence to both languages and changed 'what Guard Policy off skips in practice' to 'what it skips is not listed'; both languages say the same and the glossary paraphrase (guards stand aside: whether a changed input reopens its approval, which fences hold) matches the English.",
    53: "'引用された行' (quoted lines) became '参照された行' (referenced lines) because the reference is a link without a quotation on the page; the statement that the team limit is a reading, not a CHANGELOG sentence, is unchanged.",
    55: "'引用された行' became '参照された行' (same reason as string 53); the assumption about AWS pipelines is unchanged.",
    56: "'引用された行' became '参照された行' (same reason as string 53); the not-stated limit is unchanged.",
    66: "the round added the Cursor failClosed fact (the hook blocked every tool call, source L13) and the Copilot-unknown limit to both languages; the Japanese carries both, and the inference limit is kept.",
    91: "'シェル' became 'ハーネスファイル一式' because the CHANGELOG's 'shell' means the `dist/claude/.claude/` file set and 'シェル' reads as a command shell in Japanese; the two upgrade routes and the not-stated limit are unchanged.",
    95: "the round dropped the phrase 'calling them deliberate' from both languages; the remaining statement (each path is stated as skipping the gate; the interactive-environment advice is the analysis's judgment) matches.",
    102: "the round replaced the claim id 'specific-changes-1' by '「具体的な変更」の 1 件目' in both languages so a reader sees a section name, not an internal id.",
}


def generic_reason(en, ja, m, uses):
    lines = sorted({r["line_start"] for u in uses for r in u["refs"] if r["line_start"]})
    fams = [n for n, rx, _ in HEDGES if rx.search(en)]
    src = ("the cited CHANGELOG line(s) %s" % ", ".join("L%d" % x for x in lines)) if lines else "the claim text (the claim cites no line; the basis itself says what it rests on)"
    return ("Read against the English basis, the claim and %s: the Japanese states the same source facts and keeps the same limit of what the source says (%s); no condition or safety qualifier was dropped or strengthened."
            % (src, ", ".join(fams) if fams else "no hedge family in the English"))


# Candidate basis_i18n pairs that are not among the 120 drafts: written by review rounds 5 and 6 for claims they added or rewrote. Read against the cited lines.
ADDITIONAL = [
    {"update_id": "aidlc-release-v1.0.1", "claim_id": "applicability-2", "verdict": "OK",
     "reason": "The Japanese says two short lines naming no breaking change do not show that nothing breaks, and that the page's compatibility section says compatibility cannot be determined. Matches the English and cited lines L9 and L10. Register is です/ます, unlike the other basis strings (see global_notes)."},
    {"update_id": "aidlc-release-v2.11.5", "claim_id": "how-to-use-4", "verdict": "OK",
     "reason": "Facts (unit pin refused with the files and the owner's next step; 'push main first' when main holds an unpushed landing) match cited lines L56 and the claim. The merge, resolve, publish, pin order is labelled the analysis's reading, as in the English."},
    {"update_id": "aidlc-release-v2.11.5", "claim_id": "how-to-use-5", "verdict": "OK",
     "reason": "Facts (workspace-sync rejects a flag or word it does not accept by name; such calls used to start a real sync) match the claim and L-line r54. The advice to stop making the call is labelled the analysis's advice, not a CHANGELOG statement, as in the English."},
    {"update_id": "aidlc-release-v2.11.5", "claim_id": "how-to-use-6", "verdict": "OK",
     "reason": "Facts (worktree purge, restore, list, info refuse an unread word; a purge used to delete every parked attempt for that slug) match the claim. The advice not to drop the word and to check first is labelled the analysis's reading, as in the English. Safety condition (destructive purge) is kept."},
    {"update_id": "aidlc-release-v2.8.1", "claim_id": "security-considerations-3", "verdict": "OK",
     "reason": "FEAT-004 pass 2 (JA-132). Read against the 2.11.3 section of the pinned CHANGELOG (line 16): native aidlc 2.11.2 or earlier has the Bun Brotli decoder with CVE-2026-111497 built in, CISA lists it as exploited, aidlc update replaces it. The Japanese states the same facts and labels the conclusion (a pinned 2.8.1 install is such a build, prefer an update without a version) as the analysis's reasoning, not tested. The claim cites no evidence reference because the 2.11.3 section is not analyzed on this page."},
    {"update_id": "aidlc-release-v2.11.2", "claim_id": "how-to-use-13", "verdict": "OK",
     "reason": "FEAT-004 pass 2 (JA-195). The CHANGELOG line (r89, L89) says the CI job sets the environment in the shared settings.json and answers keep current; it names no secrets. The Japanese says the same and labels the caution about secrets in a committed file as the analysis's reasoning."},
    {"update_id": "aidlc-release-v2.7.0", "claim_id": "how-to-use-13", "verdict": "OK",
     "reason": "FEAT-004 pass 2 (JA-121). The CHANGELOG line (r1, L6) says to replace the complete dist/<harness>/ tree in one operation; it says nothing about edited files or backups. The Japanese says the same and labels the caution as the analysis's reasoning."},
]


def build():
    pairs = json.loads(DRAFTS.read_text(encoding="utf-8"))["pairs"]
    before = json.loads(subprocess.run(["git", "-C", str(ROOT), "show", "%s:docs/evidence/phase-1.1/content-quality-hardening/candidates/basis-ja-drafts.json" % BASELINE_COMMIT],
                                       capture_output=True, text=True, check=True).stdout)["pairs"]
    assert len(pairs) == len(before) == 120 and all(a["en"] == b["en"] for a, b in zip(pairs, before))
    use = uses_of({p["en"] for p in pairs})
    cand = candidate_ja()
    items = []
    for i, (p, b) in enumerate(zip(pairs, before)):
        e_c = cand.get(p["en"], {}).get("en", set()) - {p["en"]}
        j_c = cand.get(p["en"], {}).get("ja", set()) - {p["ja"]}
        m = mech(next(iter(e_c)) if e_c else p["en"], next(iter(j_c)) if j_c else p["ja"])
        if i in REVIEWED:
            verdict, reason = REVIEWED[i]
        elif i in SPACING:
            verdict, reason = "FIXED", "Meaning matched the English and the cited line. Typographic defect only: a stray space after 'は' before 'この分析の' was removed (comma added)."
        else:
            verdict, reason = "OK", generic_reason(p["en"], p["ja"], m, use.get(p["en"], []))
        changed = p["ja"] != b["ja"]
        in_cand = sorted(j_c)
        en_cand = sorted(e_c)
        if in_cand:
            assert len(in_cand) == 1 and i in ROUND_FIX_MEANING, "unreviewed difference between draft and candidate Japanese for string %d" % i
            reason += " " + ROUND_FIX_NOTE + ROUND_FIX_MEANING[i]
        if e_c and i not in REVIEWED and i not in ROUND_FIX_MEANING:
            reason += " The candidate English differs from the approved English only by an earlier review round's wording (e.g. 'changelog' to 'CHANGELOG', an internal role term replaced by 'this analysis'); the Japanese was compared with the candidate English."
        in_use = p["en"] in cand
        if not in_use:
            reason += " NOTE: no candidate claim carries this basis any more."
        items.append({"index": i, "shown_in_candidates": in_use, "en_in_candidate": en_cand[0] if en_cand else None, "ja_in_candidate": in_cand[0] if in_cand else None, "verdict": verdict, "reason": reason, "ja_changed": changed, "ja_before": b["ja"] if changed else None,
                      "claims": [{k: u[k] for k in ("update_id", "claim_id", "kind")} for u in use.get(p["en"], [])],
                      "cited_lines": sorted({"%s L%d-L%d" % (r["ref_id"], r["line_start"], r["line_end"]) for u in use.get(p["en"], []) for r in u["refs"] if r["line_start"]}),
                      "mechanical": m})
    return {
        "schema": "adp-phase1.1-basis-ja-review/v1", "task": "FEAT-004",
        "review_kind": "IMPLEMENTER_REVIEW", "independent_review": "NOT_DONE: a separate fresh reviewer runs later; this file is not an independent verification",
        "human_verified": False, "method": "Each string was read against the English basis, its claim, the cited CHANGELOG line at the pinned commit, and the applicability, "
        "condition and safety limits. Absence of unmarked English was not used as a pass criterion. The 'mechanical' block (code tokens, hedge families) is a safety net, not the verdict.",
        "source_scope": UPSTREAM_CHECKED,
        "global_notes": [
            "Register: the 120 basis strings use the plain form (である) while claim text in the same records uses です/ます. A reader sees both on one page. Not changed here (a uniform rewrite of 120 strings is a style decision). Human decision.",
            "Internal role names ('integration agent', 'analyst', 'the AI') were replaced by 'this analysis' in the candidate English by review round 4 (S-1) for most strings; string 44 ('the integration reading') still has one. The Japanese says 'この分析' throughout. Whether to keep or drop the signal that two analysis agents agreed (strings 59, 60) is a human wording decision; the earlier round removed it.",
            "The English basis is approved text. Nothing here edits it; only the candidates' basis_i18n.ja was changed."],
        "counts": {"total": len(items), **{v: sum(1 for x in items if x["verdict"] == v) for v in ("OK", "FIXED", "ESCALATE")},
                   "ja_changed": sum(1 for x in items if x["ja_changed"]), "shown_in_candidates": sum(1 for x in items if x["shown_in_candidates"]), "claim_level_reanalysis": 0},
        "reanalysis_note": "No claim was re-analysed from the source. Where the meaning differed (strings 0, 6 and 86; strings 104 to 111 only had a spacing defect) the Japanese basis was corrected to the English and the cited line; the claims themselves were not rewritten.",
        "additional_strings": ADDITIONAL, "items": items}


def write():
    write_evidence(OUT, json.dumps(build(), ensure_ascii=False, indent=1) + "\n")
    print("wrote", OUT.relative_to(ROOT))


def check():
    d = json.loads(OUT.read_text(encoding="utf-8"))
    pairs = json.loads(DRAFTS.read_text(encoding="utf-8"))["pairs"]
    errs = []
    if len(d["items"]) != len(pairs) or len(pairs) != 120:
        errs.append("item count %d vs drafts %d" % (len(d["items"]), len(pairs)))
    for it, p in zip(d["items"], pairs):
        if it["verdict"] not in ("OK", "FIXED", "ESCALATE") or len(it["reason"]) < 40:
            errs.append("string %d: bad verdict or reason" % it["index"])
        if it["ja_changed"] != (it["ja_before"] is not None) or (it["ja_changed"] and it["ja_before"] == p["ja"]):
            errs.append("string %d: ja_changed inconsistent" % it["index"])
        if it["verdict"] == "FIXED" and not it["ja_changed"]:
            errs.append("string %d: FIXED without a changed Japanese" % it["index"])
        if m_bad(it["mechanical"]) and it["verdict"] == "OK":
            errs.append("string %d: OK with a mechanical warning %s" % (it["index"], it["mechanical"]))
        if it.get("ja_in_candidate") is not None and it["ja_in_candidate"] == p["ja"]:
            errs.append("string %d: ja_in_candidate equals the draft" % it["index"])
        if mech(it.get("en_in_candidate") or p["en"], it.get("ja_in_candidate") or p["ja"]) != it["mechanical"]:
            errs.append("string %d: mechanical block is stale against the drafts" % it["index"])
    if d.get("independent_review", "").startswith("NOT_DONE") is False or d.get("human_verified") is not False:
        errs.append("independence flags must stay NOT_DONE / false")
    if errs:
        print("\n".join(errs))
        return 1
    print("ok: %d strings, %s" % (len(d["items"]), d["counts"]))
    return 0


def m_bad(m):
    return bool(m["hedge_families_missing_in_ja"])


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "check"
    if cmd == "write":
        write()
    sys.exit(check() if cmd in ("check", "write") else 2)
