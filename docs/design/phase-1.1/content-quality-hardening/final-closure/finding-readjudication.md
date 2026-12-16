# Finding re-adjudication and shared fixes (final closure WP5 and WP6)

Evidence (new files, append-only, in `docs/evidence/phase-1.1/content-quality-hardening-r2/`): `finding-verdicts-530-r2.json` and `.md` (one row per finding), `open-classification-r2.json`, `aws-impact-evidence-r2.json`, `basis-ja-desumasu-candidates-r2.json`. Generator: `scripts/phase1_1_final_closure_adjudicate.py`. Reviewer inputs: `reviewer-brief-r2.md`. The review of the Japanese strings and of the re-adjudication is **implementer-reviewed only**; no separate reviewer ran.

## Result

| r2 verdict | Count | Meaning |
|---|---|---|
| FIXED_RECHECKED | 54 | 53 code fixes and 1 docs fix, re-derived from stored measurements and the repository (regression test and files exist). No fresh audit has run, so VERIFIED_FIXED is not used |
| FIXED_IN_CANDIDATE_RECHECKED | 111 | defect gone from the candidate review build, candidate record present and REVIEW_REQUIRED |
| HUMAN_DECISION_REQUIRED | 19 | 18 need text outside the enabled CHANGELOG source, 1 is the cookie consent banner. No source was activated |
| OPEN | 346 | unchanged count. Each row keeps its measured reason, a root-cause group and a priority score |

The OPEN count did not move because no measurement shows an OPEN defect gone. Moving rows out of OPEN by relabeling is not done. The 165 fixed rows each carry an `independent_verification` block. 55 of them pass only through a stored probe result that was not re-measured, and that is said in the row.

Evidence tiers of all 530 rows: TEXT_ONLY 42 (judged from the finding text only, no anchor), WORDING_ONLY 117, UPSTREAM_CHECKED 243, PROBE_OR_CODE 128. The set of "44 read by the implementer" in the request could not be matched to a stored field. The audit originals are not on disk, so no row could be re-measured against the audit text (NOT_EXECUTED).

## OPEN by root cause

| Group | Count | Cause | Shared fix | State |
|---|---|---|---|---|
| G10_UNCLASSIFIED_NEEDS_TRIAGE | 81 | Category could not be assigned by keyword rules | Triaged only by severity and evidence tier here; the audit text is needed for a finer cause | OPEN_INPUT_GAP_NEEDS_AUDIT_TEXT |
| G1_GLOSSARY | 39 | Terms used without a first-use definition | Bilingual glossary with verified official sources (4 entries added, katakana readings, 17 desu/masu translations), reader overview, term box | FIX_IMPLEMENTED_AWAITING_REAUDIT |
| G2_RENDERER_STRUCTURE | 24 | Claim structure: duplicates or many changes in one claim | Renderer already splits long claims into a lead and a list (earlier rounds); this round adds the standalone overview and the scope note. Candidate text for the rest is claim-level work | PARTIAL_SHARED_FIX_AWAITING_REAUDIT |
| G3_JA_REGISTER_AND_PARITY | 14 | Japanese wording: register and EN/JA parity | 120+ basis strings and glossary translations moved to desu/masu as REVIEW_REQUIRED candidates; parity needs the separate reviewer | FIX_IMPLEMENTED_AWAITING_REAUDIT |
| G4_CLAIM_CONTENT_CONDITIONS | 66 | A condition, limit or safety caveat is missing from a claim | No shared code fix. Needs claim-level reanalysis from the pinned CHANGELOG, then human approval of a new revision | OPEN_NEEDS_CLAIM_REANALYSIS |
| G5_CLAIM_CONTENT_OMISSION | 33 | Source content is not reflected in the analysis | No shared code fix. Needs claim-level reanalysis (within CHANGELOG at the pinned commit) | OPEN_NEEDS_CLAIM_REANALYSIS |
| G6_CLAIM_CONTENT_WORDING | 52 | Ambiguous wording or a wrong fact/inference label | No shared code fix. Claim-level wording or label change in a new revision | OPEN_NEEDS_CLAIM_REANALYSIS |
| G7_EVIDENCE_AND_STATUS_LABELS | 25 | Evidence labels, status lines and metadata-only pages | Renderer already changed in earlier rounds; remaining markers are listed per finding | OPEN_REMAINING_MARKER |
| G8_AWS_CLASSIFICATION | 2 | AWS impact class | Evidence and change candidates for the AWS impact decisions are organized in aws-impact-evidence-r2.json; class changes need a human | OPEN_HUMAN_DECISION_ON_CANDIDATE |
| G9_SITE_UI_UNASSIGNED | 10 | Site-specific layout, 404, sort order, links | No shared fix; each item has its own reason and none was assigned to a feature | OPEN_NO_OWNER_SITE_CHANGE |

Priority score = severity weight x 10 + 5 for Japanese pages + recurrence of the same category in the same version (max 5) + 4 when a shared fix exists. `top_priority` per group lists the first 15 IDs.

## Shared fixes made

1. Glossary (G1). `reading_ja` (katakana reading, status REVIEW_REQUIRED, never a definition) on 21 entries, validated by `src/adp/glossary.py`. Four official terms added as verbatim opening sentences from `docs/guide/glossary.md` at `a278ff752ef0` (Directive, Engine, Sensor, Worktree), chosen because the approved articles use them and the glossary did not define them. English quotes and hashes are unchanged. The 17 existing Japanese translations moved from plain form to desu/masu, and the Japanese for Engine and Sensor uses 決定論的 as an existing test requires.
2. Standalone reading (G2). Every analysed article now opens with the verified official one-line definition of the product (`data-section="product-overview"`) and states what the analysis does not read (`data-source-scope-note`). The 18 findings that need other sources are answered inside the current scope this way; the sources stay disabled.
3. Japanese register (G3). `src/adp/ja_register.py` detects plain-form sentence endings and converts them conservatively. 126 of 127 basis strings have a desu/masu candidate (the 127th was already polite). The registered candidate records are unchanged.
4. Renderer. The structure splitting for long claims already existed (earlier rounds). No further change was made for G2 beyond the items above, so those 24 stay OPEN as PARTIAL_SHARED_FIX_AWAITING_REAUDIT.

Test changes: `site/tests/round6-review.test.ts` expected 11 opening-only quotes and now expects 15 because four entries were added (comment in the test). No assertion was weakened. Approved Japanese claim text (34 records) still contains plain-form sentences; those records are not changed and a new revision needs human approval.

## Not done

Claim-level reanalysis for G4 to G6 (about 151 rows) needs a model run and human approval of new revisions. The real Google tag for GA4 is unverified. Cookie consent method, source activation and official sitemap publication are human decisions. The three undecided AWS impact items are organized in `aws-impact-evidence-r2.json`; the choice stays with a person.
