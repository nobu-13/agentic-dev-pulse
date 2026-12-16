#!/usr/bin/env python3
"""Writes docs/evidence/phase-1.1/content-quality-hardening-r7/finding-verdicts-530-r7.json and .md from the r6 verdicts plus the r7 dispositions.

Append-only: refuses to overwrite. No status is changed only to lower a count: every moved finding names the change or the measurement behind it.
Usage: python3 scripts/recovery_r7_verdicts.py
"""
import collections
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EV = ROOT / "docs" / "evidence" / "phase-1.1"
R6 = EV / "content-quality-hardening-r6" / "finding-verdicts-530-r6.json"
R7 = EV / "content-quality-hardening-r7"

SESSION = "r7 session (single agent, not independent)"
FIX = "FIXED_IN_CANDIDATE_R7"
AWAIT = "FIXED_AWAITING_INDEPENDENT_VERIFICATION"
RENDER = "ADDRESSED_BY_EXISTING_RENDERER_OR_GLOSSARY"
CAND = "ADDRESSED_BY_EXISTING_CANDIDATE_TEXT"
NODEF = "NO_DEFECT_FOUND_ON_RECHECK"
DEFER = "DEFERRED_WITH_GROUNDS"
HUMAN = "NEEDS_HUMAN"

TAG_FIX = ("Tag-only status statement now says what was checked (Releases lookup for the tag returned HTTP 404 on 2026-12-13, stored in external-checks-r7.json) and that the linked page "
           "is the tag's commit page; the CHANGELOG heading date is reported as a date the CHANGELOG does not call the publication date, instead of asserting it is not one. ")

# id: (state, rationale, [claim targets])
OV = {}


def put(ids, state, why, targets=()):
    for i in ids.split():
        OV[i] = (state, why, list(targets))


# ---- the 14 findings that were OPEN_FIXABLE_NOT_REACHED
put("JA-006", FIX, "Fixed in two places. Text: the first key point of v2.12.0 no longer restates 'is breaking for scripts' that the summary already opens with. Renderer guard: withoutRepeats also drops a point that is almost contained in the lead (site/src/lib/extract.ts, vitest r7-recovery). Measured on the r7 review build: render-check-r7.json JA-006 (phrase appears once in the featured card in JA and EN).", ["v2.12.0:quick_summary[0]"])
put("JA-010", AWAIT, "Renderer fix with tests. Undated (Tag-only) rows are ordered by version, highest first, after the dated rows, on the client (sortByDate in site/src/lib/view.ts) and in the static HTML (sortItems in site/src/lib/load.ts); the sort labels now say 'undated last'. Measured: render-check-r7.json JA-010 tag_rows run v2.6.18 down to v2.1.1. A tag-only version is not placed by date because no date is invented for it; the version sort option already exists.")
put("JA-012", AWAIT, "Title wrapping: Japanese article and page titles use word-break: auto-phrase and balanced wrapping (site/src/styles/global.css; the rule is present in the built CSS, render-check-r7.json JA-012). Tap targets: the WP7 rule gives .locator and .src-link min-height var(--tap) (2.75rem); pinned by vitest. Not measured in a browser (none in the sandbox): the pixel size of the targets and whether the collapsed mobile contents card still looks like an empty frame need a browser check by an independent reviewer.")
put("JA-023", FIX, "Items about the upstream repository's own CI (tag-on-merge, CodeBuild action, security scanners, trend report comment, PR head branch) now start with 'Upstream repository CI' and the repository name, which separates them from the user-facing items #109 and #177; the quick summary item for agent-driven setup is relabelled RECOMMENDED and no longer carries the unknown in the FACT line. Measured: render-check-r7.json JA-023.", ["v0.1.8:specific-changes-3..8", "v0.1.8:quick_summary[0..3]"])
put("JA-051", FIX, "The release form sentence moved from the applicability section to constraints (constraints-2). The spacing in 'ステージは従来どおり一度だけ' is already absent in the candidate text. Measured: render-check-r7.json JA-051.", ["v2.1.2:constraints-2"])
put("JA-070", RENDER, "Measured on the r7 review build (render-check-r7.json JA-070): the five tag-only titles differ, the status line reads '記録なし(タグのみで、リリース日がない)', and related updates are the nearest versions of the same package (v2.1.4, v2.1.6, v2.1.3).")
put("JA-134", FIX, "how-to-use-2 and the quick summary now say what the CHANGELOG says (projects configured by 2.8.0 work after the binary update alone) and what `aidlc config` adds; unknowns-3 names the one open point. The phrase 'CHANGELOGに書かれていません' is gone. Measured: render-check-r7.json JA-134.", ["v2.8.1:how-to-use-2", "v2.8.1:unknowns-3", "v2.8.1:quick_summary[2]"])
put("JA-181 JA-239", CAND, "The kana numerals and spaces before numerals named by the audit are not present in the candidate text. A scan of every Japanese page of the r7 review build finds no numeral word after a space (render-check-r7.json JA-181_JA-239 is empty), and tests/adp/test_adp_phase11_r7_closure.py scans the candidates. A space between Japanese text and a digit or version number is the site's consistent convention and was not changed.")
put("JA-304", FIX, "'Carry on with <work>, or not now?' is quoted and explained, 'questions that stay yours' is rephrased, and the commit sentence of specific-changes-32 no longer has two parentheses in a row. Measured: render-check-r7.json JA-304.", ["v2.12.0:specific-changes-10", "v2.12.0:specific-changes-13", "v2.12.0:specific-changes-32"])
put("EN-024", FIX, "The summary expands AI-DLC (AI-Driven Development Life Cycle, wording of the project README glossary entry), marks 'Codex OpenAI' as the CHANGELOG's spelling of OpenAI Codex, and a new unknown says the CHANGELOG does not define 'stage'. Defining the stage names would need a source beyond the pinned CHANGELOG.", ["v1.0.0:summary", "v1.0.0:specific-changes-2", "v1.0.0:unknowns-3"])
put("EN-109", RENDER, "The WP7 rule already gives .locator and .src-link min-height var(--tap) (2.75rem) and min-width; it is in the built CSS (render-check-r7.json EN-109) and now pinned by vitest. The 19 px measurement of the audit predates it. Not measured in a browser.")
put("EN-124", FIX, "The CodeBuild, evaluator CLI, trend report and evaluation framework items are prefixed 'Upstream repository CI and developer tooling'. Measured: render-check-r7.json EN-124.", ["v0.1.7:specific-changes-5", "v0.1.7:specific-changes-10"])
put("EN-126", FIX, "The CI items of v0.1.8 are prefixed 'Upstream repository CI' in the claims and the quick summary. Measured: render-check-r7.json EN-126.", ["v0.1.8:specific-changes-3..8"])

# ---- deferred findings that were re-examined and fixed
tag_ids = {"JA-067": "v2.1.5", "JA-078": "v2.1.6", "JA-083": "v2.1.7", "JA-096": "v2.2.0", "JA-109": "v2.6.18", "EN-100": "v2.1.7", "EN-176": "v2.1.2", "EN-182": "v2.1.3", "EN-186": "v2.1.4",
           "EN-190": "v2.1.5", "EN-195": "v2.1.6", "EN-200": "v2.1.7", "EN-205": "v2.2.0", "EN-209": "v2.3.0", "EN-214": "v2.6.18"}
for i, v in tag_ids.items():
    extra = {"v2.1.5": " The v2.1.5 and the other versions that had no tag-status reference (v2.1.1, v2.1.3) now carry e2 and a status claim.", "v2.1.7": " The 'existing behavior' badge (scope EXISTING_CONTEXT) is removed from the status claim.",
             "v2.6.18": " The internal phrase 'recorded as unknown' is gone."}.get(v, "")
    put(i, FIX, TAG_FIX + "Measured: render-check-r7.json tag_only_group." + extra, ["%s:tag status claim and publication date unknown" % v])
put("JA-022", FIX, "The quick summary item for agent-driven setup is RECOMMENDED and says to check what replaces the manual steps; the unknown about scope and details is its own UNKNOWN item instead of sitting inside the FACT line. quick_summary lives in source_metadata.analysis of the candidate record, so r6's ground ('outside the candidate record') was wrong.", ["v0.1.8:quick_summary[0..1]"])
put("JA-125", FIX, "'確実な手順' is replaced by '必要な作業' in the v2.7.0 summary.", ["v2.7.0:summary.ja"])
put("EN-071", FIX, "The first quick summary item names the steps that apply from 2.6.124 and says the other items depend on the starting release; the three REQUIRED items that are not tied to 2.6.124 start 'Depending on your starting release'.", ["v2.7.0:quick_summary[0,2,4,5]"])
put("JA-153", FIX, "The bullet is split: the unverifiable-review note is its own item and the new commands are listed with full names (`aidlc attest resolve`, `aidlc attest anchor`, intent archive and unarchive, `aidlc engine orchestrate wait`).", ["v2.9.0:quick_summary[4,7]"])
put("JA-193", FIX, "New claim for CHANGELOG L44 (LINK reference with range hash computed from the pinned file); the guide item is in the same register as the page.", ["v2.11.1:specific-changes-34", "v2.11.1:specific-changes-32"])
put("JA-232", FIX, "The summary item names the open known gap (merge question can say a stage passed review cleanly with a finding open) and asks for a look at the open findings; label RECOMMENDED instead of NONE.", ["v2.11.3:quick_summary[5]"])
put("JA-238", FIX, "The item says what each of the three changes is: no hard links (exFAT), arguments passed as typed on Windows, keeping the models counts as an answer.", ["v2.11.3:quick_summary[6]"])
put("JA-243", FIX, "New claims for CHANGELOG L57 and L59 (LINK references hashed from the pinned file).", ["v2.11.3:specific-changes-41", "v2.11.3:specific-changes-42"])
put("JA-248 EN-157", FIX, "The catch-all item is RECOMMENDED and no longer says the CHANGELOG gives no separate step: it names the conditions it does give (rule files of an existing project are kept and need editing, earlier knowledge-base files are read at the next knowledge sync) and points to the detailed items.", ["v2.11.4:quick_summary[5]"])
put("JA-250", FIX, "The first item adds what `--harness kiro` does on a Kiro CLI (V2) project (asks, and with --yes switches `.kiro` in place; `aidlc/` and open work kept; `--harness kiro-v2` switches back), from CHANGELOG L12 which claim reference r3 covers.", ["v2.11.4:quick_summary[0]"])
put("JA-258", FIX, "New claims for CHANGELOG L107 and L118. L113 (printed version string) stays a recorded MINOR disposition.", ["v2.11.4:specific-changes-69", "v2.11.4:specific-changes-70"])
put("JA-259", FIX, "constraints-1 now states only the CHANGELOG's own figures from measured runs; the generalisation question stays in unknowns-1 only.", ["v2.11.4:constraints-1"])
put("EN-218", FIX, "The scripts bullet names the two further breaking items of the CHANGELOG (system package install held on finished work in unattended runs, `infra` plan with 15 stages) and cites compatibility-10 and compatibility-11.", ["v2.11.4:quick_summary[1]"])
put("JA-266", FIX, "'開発者' as the agent role is explained at first use ('コードを書く役割のエージェント(developer)') and later uses say 'developer エージェント'.", ["v2.11.5:specific-changes-18", "v2.11.5:specific-changes-47"])
put("JA-273", FIX, "New claims for CHANGELOG L70 and L79 (the Codex CLI manual copy now saves the project's own .codex files before copying).", ["v2.11.5:specific-changes-49", "v2.11.5:specific-changes-50"])
put("JA-277 EN-163", FIX, "use-cases-1 now cites only r59 (L56-L57); r20 (L46, a working-alone checkpoint) is removed.", ["v2.11.5:use-cases-1"])
put("JA-281", FIX, "unknowns-1 is shortened to what is actually unknown (which release each change landed in).", ["v2.11.5:unknowns-1"])
put("JA-298", FIX, "The summary item says what delete removes (folder, place in the list, the code the Bolts were building) and that the deletion stays in your copy until committed and pushed (CHANGELOG L28, reference r8). Bolt is explained with the verified glossary wording.", ["v2.12.0:quick_summary[6]"])
put("JA-306", FIX, "New claims for CHANGELOG L88, L89 and L102.", ["v2.12.0:specific-changes-52", "v2.12.0:specific-changes-53", "v2.12.0:specific-changes-54"])
put("EN-031", FIX, "'on the listed harnesses' is replaced by the five harnesses of security-considerations-2, with the note that commands changing the AI-DLC install still ask.", ["v2.11.0:quick_summary[6]"])
put("EN-142", FIX, "The quick summary item links how-to-use-4 and how-to-use-6 as well.", ["v2.11.2:quick_summary[2]"])
put("EN-045", FIX, "The two bug-fix behaviours moved from Constraints to the specific changes.", ["v2.11.2:specific-changes-53 (was constraints-4)", "v2.11.2:specific-changes-54 (was constraints-5)"])
put("EN-170", FIX, "The Plan Approval security note cites the 2.7.1 line of the same pinned CHANGELOG (LINK reference hashed from the pinned file, line 27) and tells anyone who set AIDLC_DISABLE_PLAN_APPROVAL_GUARD=1 to check it is not still set.", ["v2.8.0:security-considerations-2"])
put("EN-171", FIX, "The method statement is removed from the unknowns of v2.8.2; the analysis method is stated in the methodology section.", ["v2.8.2:unknowns-2"])
put("JA-032", FIX, "The name-only inference (applicability-2) and the duplicate inference (constraints-2) are removed; use-cases-1 is an UNKNOWN that says the CHANGELOG gives no use case.", ["v1.0.0:applicability-2", "v1.0.0:constraints-2", "v1.0.0:use-cases-1"])
put("EN-219", DEFER, "Partly fixed in r7: the L8 reference of v2.11.4 specific-changes-1 is listed once. Still open: most references are links without a quotation. The page already says so under each item and the quote policy allows quotes of at most 25 words; adding quotes for the headline claims (L8, L12, L137-L146) is a content decision for the reviewer, not a defect of a reference. The duplicated contents list is the desktop and the mobile variant (one is hidden by CSS).", ["v2.11.4:specific-changes-1"])
put("EN-151 EN-154", FIX, "Kept after support check, not removed: the statements rest on CHANGELOG lines that ARE among the candidate references (EN-151: specific-changes-34 reference r35 is L75; EN-154: use-cases-1 reference r70 is L84). ref-verification-r7.json shows the pinned file lines contain the quoted phrases and the range hashes match. EN-151 also now appears in the quick summary item (kiro-cli --v3 for --harness kiro-ide, --v2 for --harness kiro). EN-154 was reworded to follow L84 ('shows what the documents already answer ... to confirm or change; what no document says is still asked') instead of 'asks only'.", ["v2.11.3:specific-changes-34", "v2.11.3:quick_summary", "v2.11.4:use-cases-1"])
put("JA-278", NODEF, "ref-verification-r7.json recomputes range_sha256 of all 671 CHANGELOG references of the effective candidates with the documented definition (non-blank stripped lines joined by LF, range-sha256-definition.md); r1 of v2.11.5 matches. The auditor's mismatch comes from counting blank line L7. No change needed.")
put("EN-156", CAND, "In the measured r7 review build the line sits in a code element on the quick summary (render-check-r7.json EN-156: code element present, no literal '- **' text).")
put("JA-199 JA-293", RENDER, "The legend already reads 'with a quoted excerpt where one is recorded' / '引用抜粋がある場合は併記' and the per-claim text says it is a link without quotation. Measured: render-check-r7.json JA-199_JA-293.")
put("JA-241 JA-292", RENDER, "The analysis status card already separates 'Unknown impact claims' (AWS section) from 'Unknown items (all sections)'. Measured: render-check-r7.json JA-241_JA-292 (v2.11.3: 1 and 4; v2.12.0: 1 and 5).")
put("EN-129 EN-167", AWAIT, "Renderer text: the quick summary help now says the header counts cover only the key points and the technical analysis has its own counts (site/src/lib/i18n.ts; vitest r7-recovery). Measured: render-check-r7.json EN-129_EN-167.")

# ---- deferred findings that stay deferred, with concrete grounds
LONG = {"JA-183": ("v2.11.0", 62, 19, 12), "JA-187": ("v2.11.1", 75, 31, 18), "JA-214": ("v2.11.2", 94, 48, 15), "JA-255": ("v2.11.4", 128, 69, 21), "JA-279": ("v2.11.5", 88, 55, 28), "JA-301": ("v2.12.0", 103, 60, 27)}
for i, (v, n, over300, over500) in LONG.items():
    put(i, DEFER, "Dense claims: %s has %d claims, %d longer than 300 characters (English) and %d longer than 500. Splitting each into one change per claim needs a line range, a reference and a re-linked quick summary per fragment, changes the FACT counts shown in the header, and the prompt contract asks for an independent A/B and integration review of new claims, which is not possible without a sub-agent tool. r7 added only claims for single CHANGELOG lines that had none. A human should decide the counting policy before a split." % (v, n, over300, over500))
put("JA-028", DEFER, "The explanations asked for (what AIDLC v2 alpha, the traceability matrix and the Design Reviewer are) are not in the pinned CHANGELOG lines and no other approved source is registered for them; the PR-number links need a renderer decision on issue URLs. The naming part (Codex OpenAI / OpenAI Codex) was fixed under EN-024.")
put("JA-237", DEFER, "The terms (Guard Policy, gate, pin, claim, landing, side-by-side) are not all in the verified package glossary, which has 8 VERIFIED_OFFICIAL entries observed at 2.12.0 with validity for older versions UNVERIFIED. New glossary entries must be verbatim official quotes approved by a human; the dense sentences are the same split question as JA-255.")
put("JA-242", DEFER, "The 'CHANGELOG の記述:' lead-in is the attribution pattern of 70+ claims of v2.11.3 and removing it needs a rewrite of each claim; QUOTE references for the headline claims need a decision which lines (the quote policy caps a quote at 25 words). The page already states that most references are links without a quotation.")
put("JA-261", DEFER, "The repeated facts are the same item seen from different sections (specific changes, how to use, compatibility, security) by design of the record format; consolidating them removes the per-section reading path and changes claim IDs referenced by the quick summary. A human should decide whether the sections stay independent.")
put("EN-009", HUMAN, "The two feed targets are entries of the Kiro source registry (packages/kiro/sources.json). external-checks-r7.json confirms both URLs return HTTP 404 today. Changing or dropping a registry entry is a reviewed registry change that needs a human decision; the internal ids (H-1, sources.json, NOT_COVERED) are already gone from the page, and the 'synthetic data' wording is the accurate description of what the collection test used.")


def main():
    out_json = R7 / "finding-verdicts-530-r7.json"
    out_md = R7 / "finding-verdicts-530-r7.md"
    if out_json.exists() or out_md.exists():
        print("refusing to overwrite r7 verdicts", file=sys.stderr)
        return 2
    d = json.loads(R6.read_text(encoding="utf-8"))
    rows = {r["original_id"]: r for r in d["findings"]}
    missing = [i for i in OV if i not in rows]
    if missing:
        raise SystemExit("unknown finding ids: %s" % missing)
    # every OPEN_FIXABLE_NOT_REACHED and every DEFERRED_WITH_GROUNDS of r6 must be dispositioned
    must = [i for i, r in rows.items() if r["final_state"] in ("OPEN_FIXABLE_NOT_REACHED", "DEFERRED_WITH_GROUNDS")]
    undisposed = [i for i in must if i not in OV]
    if undisposed:
        raise SystemExit("not dispositioned: %s" % undisposed)
    out_rows = []
    moves = collections.Counter()
    for i in sorted(rows, key=lambda k: (k[:2], int(k[3:]))):
        r = dict(rows[i])
        r["r6_state"] = r["final_state"]
        if i in OV:
            state, why, targets = OV[i]
            r["final_state"] = state
            r["rationale"] = why
            if targets:
                r["claim_targets"] = targets
            r["verified_by"] = SESSION
            r["independently_verified"] = False
            moves["%s -> %s" % (r["r6_state"], state)] += 1
        out_rows.append(r)
    counts = collections.Counter(r["final_state"] for r in out_rows)
    doc = {
        "schema": "adp-phase1.1-final-closure-verdicts/v3", "revision": "r7", "findings_total": len(out_rows), "findings": out_rows,
        "final_state_counts": dict(sorted(counts.items())), "moves_from_r6": dict(sorted(moves.items())), "independently_verified_count": 0,
        "state_meaning": {
            "FIXED_IN_CANDIDATE_R7": "candidate text revised in candidates-r7; record schema valid, all CHANGELOG references re-verified against the pinned file (ref-verification-r7.json); same-session check only; candidates stay REVIEW_REQUIRED and unapproved",
            "FIXED_AWAITING_INDEPENDENT_VERIFICATION": "renderer, CSS or UI text change with vitest and a measurement on the r7 review build; needs an independent re-audit (and a browser measurement where the rationale says so)",
            "ADDRESSED_BY_EXISTING_RENDERER_OR_GLOSSARY": "the renderer or glossary already resolves the point; measured on the r7 review build",
            "ADDRESSED_BY_EXISTING_CANDIDATE_TEXT": "the candidate text already resolves the point; measured or scanned",
            "NO_DEFECT_FOUND_ON_RECHECK": "a script recheck found no defect in the item",
            "DEFERRED_WITH_GROUNDS": "not fixed with current approved sources and a single session; the concrete ground is given per finding",
            "NEEDS_HUMAN": "a human decision or approval is required",
            "FIXED_IN_CANDIDATE_RECHECKED / FIXED_IN_REPO_RECHECKED / FIXED_IN_CANDIDATE_R6 / ADDRESSED_BY_EXISTING_*": "unchanged from r6",
        },
        "limits": [
            "No sub-agent tool: nothing is independently verified (independently_verified_count 0). Same-session edits are not an independent check.",
            "No browser in the sandbox: pixel sizes and visual impressions are not measured; measurements are static HTML and built CSS (render-check-r7.json).",
            "Candidates in candidates-r7 are new, unregistered, unapproved files. Approved data/ records, Phase 0/1 evidence and registered evidence are untouched.",
            "The Quality Gate (analyze-ingest) was not re-run on r7 candidates; record validation, section and reference consistency, and reference re-verification were.",
        ],
    }
    out_json.write_text(json.dumps(doc, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    md = ["# Final states of the 530 findings (r7)", "", "Append-only. Source: r6 verdicts plus the r7 dispositions. Nothing is independently verified.", "", "| State | Count |", "|---|---|"]
    for k, v in sorted(counts.items()):
        md.append("| %s | %d |" % (k, v))
    md += ["", "## Moves from r6", ""] + ["- %s: %d" % (k, v) for k, v in sorted(moves.items())]
    md += ["", "## Limits", ""] + ["- " + x for x in doc["limits"]]
    md += ["", "## Findings that changed in r7", ""]
    for r in out_rows:
        if r["original_id"] in OV:
            md.append("- %s (%s): %s. %s" % (r["original_id"], r.get("version") or "site-wide", r["final_state"], r["rationale"]))
    out_md.write_text("\n".join(md) + "\n", encoding="utf-8")
    print(json.dumps(doc["final_state_counts"], indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
