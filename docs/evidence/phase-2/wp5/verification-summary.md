# WP5 verification summary

Status: IMPLEMENTED_PENDING_REVIEW. Baseline commit a21aeea. Synthetic data only, no network, no model call.

| Item | Result |
|---|---|
| Full suite before | 2178 passed, 2 skipped, 789 subtests |
| Full suite after | 2239 passed, 2 skipped, 789 subtests, 61 new tests, 0 regressions |
| Strict evidence guard | 177 passed |
| Unanchored fact | every SOURCE_FACT of stub A, stub B and Integration fails when anchors are removed or missing |
| AI-DLC golden | `agentic.py`, `analysis.py`, `dual.py` blob shas, both prompt documents, and a golden bundle and record sha256 are pinned and identical |
| Unsupported specifics | version, region, performance figure, feature term and URL checks tested (positive and negative) |
| JA/EN consistency | tested with 7 divergence cases plus the shared-data view |
| Injection | synthetic hostile text flagged, not obeyed; 9 tampered output shapes rejected |

Quote limit, automatic: each quote at most 200 characters; quote verbatim in the named source; no analysis text with a verbatim run over 200 characters; 1500 character total and no duplicate; a quote covering most of a long source is flagged.
Quote limit, human review (status NOT_PERFORMED): essential-part judgment, aggregation of several quotes, closeness of paraphrase or translation, fairness under the source terms, any legal conclusion. 200 characters is an operating standard, not a safe harbor.

Carry-over: `report_matches_plan` rejects a source listed in more than one division (`REPORT_SOURCE_IN_MULTIPLE_DIVISIONS`), with a regression test in `tests/adp/test_adp_wp5_carryover.py`. WP4 evidence is unedited.

Residual risks: see the JSON file. Not executed: independent review, site build, real source access, any model call.
