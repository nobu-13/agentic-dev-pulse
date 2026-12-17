# WP8-B Track C: operations readiness

## C1 Product parameters applied by code

`python3 -m adp.cli scheduled-compose --package <p> --work <abs WORK> [--state-root S] [--request-budget N] [--out DIR]` (`src/adp/scheduled_params.py`)
reads the common `docs/ops/scheduled-tasks/run-prompt.md` (read only) and `docs/ops/scheduled-task-parameters/<p>.json` and returns the state root, the
arguments of `plan`, `analyze-prepare` and `kiro-run`, and the Agent A and Integration prompts with the package additions appended. `--out` writes them
outside the repository. The parameter file is validated first (package binding, `NOT_REGISTERED`, `<WORK>/<package>-*` state root, positive integer
budget, source-acquisition rule, arguments, additions). A given `--state-root` or `--request-budget` that differs is refused (exit 2). A package without a
parameter file (AI-DLC) gets the common prompt blocks byte for byte and no arguments. Nothing is registered, enabled or started. `run-prompt.md` and
`aidlc.json` are not changed.

## C2 Request classes

`--request-budget` (Pilot 1: 10) is the source-acquisition hard limit: no request to a Kiro source is sent once it is reached. It is not a limit on all
requests. `state_check` and `delivery` requests are counted apart, recorded after the fact and never stopped. The existing behaviour is kept: the transport
starts its source count from the recorded `requests_total`, so recorded state_check and delivery requests reduce the room left for source requests.
`kiro-run.json` gains `usage_report`: `source_acquisition_hard_limit`, `source_acquisition_requests`, `state_check_requests`, `delivery_requests`,
`agent_launches` (`kiro-run --agent-launches N`) and `credits` (`kiro-run --credits X`). Each is `NOT_MEASURED` unless measured, never 0 and never a
partial sum. The 14 report items and `kiro-report.txt` are unchanged; `CREDITS` shows `--credits` when given. Budget fixing (`BUDGET_CONFLICT`), the 403/429
stop and the cumulative count are reused as they were.

## C3 Hashes

The SHA-256 pins of `run-prompt.md` and the role prompts were replaced by property checks (`docs/design/phase-2/integration/test-contract-mapping.md`).
Artifact integrity hashes are kept.
