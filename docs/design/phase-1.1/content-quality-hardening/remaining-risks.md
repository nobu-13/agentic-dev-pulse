# Remaining risks

State after independent review round 2 (see `independent-review-response-r2.md`; round 1: `independent-review-response-r1.md`). Earlier text: end of FEAT-006 (WP10 to WP13). Nothing here is hidden by a pass elsewhere.

| ID | Risk | Evidence | Needs |
|---|---|---|---|
| R1 | 527 of 530 findings have no detail on disk (audit reports `FINAL_REPORT_JA.md`, `adp-en-audit-2026-12-12.md` are not available). They stay UNVERIFIABLE, so most fixes cannot be linked to a finding | `remediation-matrix.json` | The two reports, then re-adjudication |
| R2 | Post-fix quality score is NOT_EXECUTED (before: JA 74.6, EN 82.1). Round 1 scored EN 48 official / 45 candidate and JA 58 / 49. Round 2 scored the round 1 state: EN 18 official / 70 candidate, JA 34 / 71 (target 95 each), all NEEDS_CHANGES. The round 2 fixes are not re-scored and no score is claimed | `independent-review-*-r2.md`, `independent-review-response-r2.md` | A third independent session on the round 2 state, and approval of the candidates before the official pages can improve |
| R3 | 120 Japanese `basis_i18n` strings in the candidates are machine drafts, unverified | `candidates/basis-ja-drafts.json` | Human Japanese reviewer |
| R4 | 5 AWS impact class proposals (v2.1.5 withdrawn in round 1) are decisions about meaning | `article-revision-manifest.json` | Human review of each class |
| R5 | Candidates are not registered. No Approval Manifest or registry entry exists. Published site is unchanged | `registered: false` | Candidate approval process (human) |
| R6 | Template and renderer changes (WP5 fallback marking, WP6 wording, WP7 UI) are in code on this branch. They change reader-visible text on every article once deployed | state.json WP9 note | Human approval before release |
| R7 | `PHASE11_RULES` are not enforced by the Publication Gate. Wiring them needs a new generator contract generation and gate version, which changes verdicts of approved records | `quality.py` | Human decision, new generation |
| R8 | **PR #18 is incompatible**: `evidence_guard` rejects every file under `docs/evidence/phase-1.1/` (3 failing tests in a trial merge) | `phase2-compatibility.md` | Human decision on A, B or C |
| R9 | Tap targets: 230 hits at 768 px and wider (`Home` link 36 px wide, Featured title link 29 px high) against the project's 44 px rule | `browser-acceptance.md` | Template change approval |
| R10 | Consent banner: kept. It covers bottom-edge controls in the first viewport on every page when analytics is on. Removal is not verified safe | `analytics-privacy-report.md`, banner run C | Human decision (also legal view for visitors in Japan and overseas) |
| R11 | Real Google tag and GA admin settings (Enhanced measurement, outbound click `link_url`) not observed | analytics report | GA admin checklist before setting `PUBLIC_GA_MEASUREMENT_ID` |
| R12 | Only Chrome 151 headless was used. Safari, Firefox, real phones, screen readers, contrast: NOT_EXECUTED | `browser-acceptance.md` | Manual QA |
| R13 | Language residue scan finds prose of a given shape only. 0 unmarked is relative to that scan (192 found before, 276 claimed by the audit under an unknown method) | `bilingual-semantic-report.md` | Independent JA reader |
| R14 | Safety-condition review is evidence collection. 167 of 170 trigger lines are cited, semantic correctness of the conditions in JA and EN is not judged | `safety-review.md` | Human reader |
| R15 | `aidlc-release-notes` stays disabled (permission UNCONFIRMED). Coverage gap for v2.8.0, v2.8.1, v2.8.2, v2.10.0 unchanged | `source-coverage-report.md` | Human decision |
| R16 | GitHub Pages sitemap and robots design exists only as a design (WP7); nothing generates a sitemap | `ui/wp7-ui-hardening.md` | Human decision |
| R17 | The real Scheduled Task prompt in Kiro Web may carry the same stale note that was fixed in the repository copy | `scheduled-task-compatibility.md` | Human check of the real task |
| R18 | CI on GitHub (Node 22) has not run for this branch; local run used Node 24 | `regression-results.md` | Orchestrator push and CI |
| R19 | `approval-check --live` not run; only the committed comment evidence copy was checked | `regression/approval-check.log` | Deploy workflow or human |
| R20 | Pytest skipped count is 1 now, 2 at baseline. Not investigated | `regression-results.md` | Check which skip changed |
| R21 | 745 of 906 FACT claims cite a pinned reference link without a quoted excerpt. The FACT legend no longer promises a quote, but a reader still opens a long CHANGELOG line to check a claim | EN review O-H3, JA review P-10 | Source license check, then a decision to add quotes (new evidence in new revisions) |
| R22 | Product jargon (HUMAN_TURN, ledger, engine, receipt, wave, divider, unit refusal and others) is not defined on article pages. Articles link to the package glossary, which has 18 verified terms (round 2 added Claim, Board, Fence, Lead's project, Space, Walking skeleton) and none of these | EN review O-M3, JA review P-04, C-06 | Human-approved glossary entries with official sources |
| R23 | Quick Summary and group Unknown items differ in v2.8.0; dense 6 to 8 sentence claims (v2.11.x, v2.12.0) and v2.1.6 action labels are unchanged | EN review O-L7, O-M4, O-M5 | Re-analysis or a human rewrite |
| R24 | The relation between the six-value claim label and the three-value page badge is not explained on the page | EN review C-L1 | Design decision |
| R25 | Japanese register (です・ます vs だ・である), Unit naming and repeated top and card sentences are not unified | JA review P-08 | Japanese reader |
| R26 | Round 1 and round 2 titles, sentence replacements and Japanese edits are machine drafted. The renderer fixes were re-checked in real Chrome in round 2 (0 overflow, 0 console errors, 0 tap target hits at 7 widths); the candidate text was not read by a person | `independent-review-response-r2.md`, `browser-acceptance.md` | Human review of candidate text |
| R27 | "According to / Per the CHANGELOG" opens about 128 fact lines; v2.11.4 prose shows the literal `- **Integration branch**: <name>` line in code spans; AIDA is not expanded by the source | EN review r2 items 23, 26, 30 | A reader decision (style), no source expansion exists |
| R28 | The range hash definition (blank lines dropped) is documented, but the v2.11.5 r1 reference still differs from a plain LF join by design. A reader who does not read `range-sha256-definition.md` will see a mismatch | `range-sha256-definition.md`, `ja-013-reproduction-r2.json` | Optional: show the definition next to evidence links on the site (design decision) |
| R29 | Canonical and hreflang are written only when `ADP_SITE_URL` is a non-local origin. A forgotten variable gives noindex pages with no canonical links, not wrong ones. The official deploy workflow sets it, tested by `round2-review.test.ts` | `.github/workflows/deploy-pages.yml` | Keep the workflow variable when the Pages URL changes |
| R30 | Consent banner covers a control in the first viewport (457 of 581 loads with analytics on). Recorded in rounds 0 and 2, not changed | `browser-acceptance.md` | Human decision |
