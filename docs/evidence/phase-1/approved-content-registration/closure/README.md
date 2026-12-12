# Publication integrity closure (final pre-merge round)

Adds to `..` (approved content registration) without modifying its files. Start: `final-report.md`.

| File | Content |
|---|---|
| `final-report.md` | results of WP1 to WP6, residual risks, human steps before merge, GO / NO-GO |
| `contract-approval-record.md`, `contract-approval-comment.json` | the Publication State Contract v2 approval comment, checks, body hash, scope |
| `deployment-approval-integrity.md` | the `approval-check` deploy gate: change, binding, detection range, limits |
| `tamper-detection-results.json` | repository check (offline, live), shallow GitHub checkout, 41 test outcomes |
| `production-build-results.json`, `browser-acceptance-results.json` | closure re-run of the official build checks and the real-browser acceptance |
| `regression-results.md` | final regression |
| `independent-re-review.md`, `re-review-{1,2,3}-raw.md` | the three re-review rounds and their handling |
| `state.json` | state of this round (supersedes the `contract_decision` field of `../state.json`) |
| `artifact-sha256.txt` | SHA-256 of every file above, checked by `test_closure_evidence_artifact_hashes` |
