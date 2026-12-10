# Supplement: PENDING wording in the technical evidence audit report

Past reviewed text is not rewritten. The one cell that still said PENDING after the review ran was corrected in place, and this file records why. Labels: VERIFIED, REPORTED, INFERENCE, UNKNOWN, NOT_EXECUTED.

## What changed

| File | Before | After |
|---|---|---|
| `docs/design/phase-1/technical-evidence-audit/final-report.md`, section 1 table, WP10 row (line 23) | `Independent review PENDING (section 12)` | `Independent review APPROVED (section 12; correction recorded in ../technical-evidence-audit-r2/pending-wording-supplement.md)` |

Correction to an earlier version of this note, which said nothing else in that report was stale: a later independent review found that the NO-GO bullet in section 17 (about line 166) also still called the independent review pending. That bullet was edited too, to say the review is an AI (agent) review (APPROVED on reviewed commit `82ee9b7` for the first audit), not human approval. The WP10 row (line 23) now also states that it is an AI review. Section 12 of the same report already stated the review result (VERIFIED by reading both).

## What was reviewed

| Item | Value | Label |
|---|---|---|
| Reviewed commit | `82ee9b7a2031c7f9ab539b6cb390f63b535f6957` ("docs: add WP9 regression results, WP10 final report and PENDING resolution supplement", committed 2026-12-10T05:37:03Z) | REPORTED (stated in `final-report.md` section 12) |
| Review file | `.agents/tasks/task-phase1-technical-evidence-audit/2026-12-10-review-v1.md` (untracked task directory, not in the repository history) | VERIFIED (file read in this task) |
| Does the review file name a commit? | No. A search for `82ee9b7` and "reviewed commit" in the file finds nothing | VERIFIED |
| Consistency of the SHA | The file was last written at 2026-12-10 05:38:37 UTC, after `82ee9b7` (05:37:03) and before `6ea2974` (05:39:16, which only records the review result) | INFERENCE |
| Reviewer | A separate review agent, not the agent that wrote the audit | REPORTED |
| Verdict | **APPROVED** (stated in the review file) | VERIFIED (read) |
| Is this a human review? | No. It is an AI review. It does not replace the human approval | VERIFIED |

## Items the review raised and where they stand after this round (r2)

| # | Review item | Handling in r2 |
|---|---|---|
| 1 | `_is_internal` accepts schemeless strings such as `evil.example/x` in optional url fields | Fixed in `src/adp/urlcheck.py`, 37 new parametrized tests in `tests/adp/test_adp_https_urls.py`. Required fields were never affected |
| 2 | The immutability test skips silently in a shallow clone | `tests/adp/test_adp_technical_evidence_audit.py` now compares the working tree with `past-evidence-manifest.json` and warns, instead of skipping, when git history is missing |
| 3 | 51 FACT claims only mechanically checked | Semantic AI verification done, see `../technical-evidence-audit-r2/human-review.md` section 3 and `semantic-verification.json`. Still AI work, not human |
| 4 | Placeholders and the PENDING review result in `final-report.md` | The PENDING cell is corrected (above). The `<FINAL_HEAD_SHA>` placeholder was already filled in the reviewed report; the final SHA of r2 is in the delivery message (a commit cannot contain its own SHA) |

This supplement approves nothing and sets no `HUMAN_APPROVED`.
