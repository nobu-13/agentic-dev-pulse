# Risk register

Status: DESIGN_ONLY_NOT_APPROVED. L likelihood, I impact (H/M/L), INFERENCE unless stated.

| # | Risk | L | I | Mitigation | Owner |
|---|---|---|---|---|---|
| R1 | H-1 UNAPPROVED (no rights basis recorded); kiro.dev sources stay blocked (VERIFIED state) | H | H | Use KiroCrew GitHub sources first; ask the rights holder for written confirmation. Risk acceptance does not unblock a source | Human |
| R2 | Terms forbid automated access or AI use; Kiro terms URL is 404 (VERIFIED) | M | H | Read terms in a browser; stay disabled | Human |
| R3 | Feed or page structure unknown (UNKNOWN) | H | M | WP1 human action to inspect; adapter fixtures | WP3 |
| R4 | Changelog mixes products; misclassified division | M | M | unclassified bucket, source-declared rule | WP4 |
| R5 | Changing id logic alters AI-DLC ids | L | H | additive change, golden test | WP3 |
| R6 | Lifting synthetic-only guard enables accidental live fetch | M | H | gate code plus enabled flag false | WP2 |
| R7 | Race and index.json conflicts with AI-DLC task | M | M | offset schedule, rebase, abort on conflict | WP6 |
| R8 | 403/429 or IP block | M | M | stop, no retry, 1 request per run | WP6 |
| R9 | Prompt injection in changelog text | M | M | data wrapping, Agent B check, existing tests | WP5 |
| R10 | Agent insight presented as official fact | M | H | fact/insight typing, anchor gate | WP5 |
| R11 | RSS-only history claimed complete | M | M | COMPLETENESS NOT_ASSERTED | WP8 |
| R12 | Credit cost grows | L | M | session cap 3, NO_UPDATES early stop | Human |
| R13 | Page text read in WP1 covered only the first page (VERIFIED) so assumptions about older entries may be wrong | M | L | WP3 fixtures from human-supplied samples | WP3 |
| R14 | Package marked COMPLETE with uncovered divisions | L | H | existing check, test | WP4 |
