# Remaining risks

State at the end of FEAT-006 (WP10 to WP13). Nothing here is hidden by a pass elsewhere.

| ID | Risk | Evidence | Needs |
|---|---|---|---|
| R1 | 527 of 530 findings have no detail on disk (audit reports `FINAL_REPORT_JA.md`, `adp-en-audit-2026-12-12.md` are not available). They stay UNVERIFIABLE, so most fixes cannot be linked to a finding | `remediation-matrix.json` | The two reports, then re-adjudication |
| R2 | Post-fix quality score is NOT_EXECUTED (before: JA 74.6, EN 82.1). Fixes are unaudited | no independent session yet | Independent audit sessions (placeholders `independent-review-*.md`) |
| R3 | 120 Japanese `basis_i18n` strings in the candidates are machine drafts, unverified | `candidates/basis-ja-drafts.json` | Human Japanese reviewer |
| R4 | 6 AWS impact class proposals are decisions about meaning | `article-revision-manifest.json` | Human review of each class |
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
