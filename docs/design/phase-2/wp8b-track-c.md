# WP8-B Track C: operations readiness

## C1 Product parameters applied by code

`python3 -m adp.cli scheduled-compose --package <p> --work <abs WORK> [--state-root S] [--request-budget N] [--out DIR]` (`src/adp/scheduled_params.py`)
reads the common `docs/ops/scheduled-tasks/run-prompt.md` (read only) and `docs/ops/scheduled-task-parameters/<p>.json` and returns the state root, the
arguments of `plan`, `analyze-prepare` and `kiro-run`, and the Agent A and Integration prompts with the package additions appended. `--out` writes them
outside the repository. The parameter file is validated first (package binding, `NOT_REGISTERED`, `<WORK>/<package>-*` state root, positive integer
budget, source-acquisition rule, arguments, additions). A given `--state-root` or `--request-budget` that differs is refused (exit 2). A package without a
parameter file (AI-DLC) gets the common prompt blocks byte for byte and no arguments. Nothing is registered, enabled or started. `run-prompt.md` and
`aidlc.json` are not changed.

### Runtime enforcement

`plan` and `analyze-prepare` (with `--scheduled-definition`), `kiro-run` and `deliver` of package kiro call `scheduled_params.enforce`: the state root must be
`<WORK>/kiro-state`, `plan` must carry the parameter `--request-budget`, other commands carry the same value or none, and `--composed DIR` (the `--out` of
`scheduled-compose`) must hold prompts equal to the composition, with the prompt additions. Otherwise exit 2 with `STATE_ROOT_MISMATCH`,
`REQUEST_BUDGET_MISMATCH`, `REQUEST_BUDGET_REQUIRED`, `PARAMS_NOT_COMPOSED` or `PROMPT_ADDITIONS_ABSENT` before any request. `--manual-run` is the explicit
manual mode (the Pilot script); `plan` and `analyze-prepare` without `--scheduled-definition` are manual runs as documented. `deliver` derives the state
root from `--state-dir <WORK>/kiro-state/runs` and is checked after the Kiro delivery contract. Package aidlc has no parameter file and is not affected.
`docs/ops/scheduled-tasks/kiro.json` (NOT_REGISTERED, disabled) carries the compose step in `run_parameters.product_parameters` (the top-level keys must equal aidlc.json): the step list of the common definition is
asserted equal to `run-prompt.md` by tests and stays unchanged.

## C2 Request classes

`--request-budget` (Pilot 1: 10) is the source-acquisition hard limit: no request to a Kiro source is sent once it is reached. It is not a limit on all
requests. `state_check` and `delivery` requests are counted apart, recorded after the fact and never stopped. The source budget origin is the `source_acquisition` count only (`kiro_net_state.open_run`); `state_check` and `delivery` requests are recorded separately and never reduce the room for source requests. `requests_total` is the reported sum of the three classes.
`kiro-run.json` gains `usage_report`: `source_acquisition_hard_limit`, `source_acquisition_requests`, `state_check_requests`, `delivery_requests`,
`agent_launches` (`kiro-run --agent-launches N`) and `credits` (`kiro-run --credits X`). Each is `NOT_MEASURED` unless measured, never 0 and never a
partial sum. The 14 report items and `kiro-report.txt` are unchanged; `CREDITS` shows `--credits` when given. Budget fixing (`BUDGET_CONFLICT`), the 403/429
stop and the cumulative count are reused as they were.

## C3 Hashes

The SHA-256 pins of `run-prompt.md` and the role prompts were replaced by property checks (`docs/design/phase-2/integration/test-contract-mapping.md`).
Artifact integrity hashes are kept.

## C4 GitHub path and Pilot 1 test-contract mapping

Decision: `docs/design/phase-2/wp8b-github-transport-decision.md` (GitHub API sources through `gh api`, general web through `NetTransport`).

| Contract | Test |
|---|---|
| The Pilot uses the GitHub path with an injected gh runner; `plan_client` and `run` are restored | `tests/adp/test_adp_wp8b_pilot1.py::test_the_pilot_hands_use_gh_to_plan_and_restores_the_hooks`, `test_complete_success_path` |
| gh calls are GET-only REST and carry no credential header | `test_the_gh_requests_are_get_only_rest_and_carry_no_credential_header` |
| Access-scope confirmation by the first 200/304; 403/404/429 stop at once | `test_access_scope_is_confirmed_by_the_first_200_and_denied_by_403_404_429`, `test_a_304_on_the_first_request_confirms_access_and_is_no_stop`, `test_403_and_429_stop_at_once_and_nothing_else_is_requested` |
| An observed redirect stops and is persisted (`REDIRECT_OBSERVED`) | `test_an_observed_redirect_stops_with_redirect_observed_and_is_persisted` |
| Budget bound: reserve 3 per invocation (at most 8 of 10) and a launch cap of 5 (`LAUNCH_CAP_REACHED`) | `test_budget_exhaustion_is_incomplete_and_never_expanded`, `test_launch_cap_defaults_to_five_and_stops_the_sixth_launch_as_incomplete`, `tests/adp/test_adp_github_source.py` |
| `--state-check` is refused in Pilot 1 (`STATE_CHECK_NOT_ALLOWED`) | `test_the_state_check_is_refused_in_pilot1_before_anything_happens`, `test_main_refuses_the_state_check_flag_in_pilot1` |
| Pre-run checks, re-run guard, redaction, token probe | the unchanged tests of the same file |

## Known items (not changed in this work)

- C2: the counter base of `requests_total` (recorded state_check and delivery requests reduce the room for source requests) is kept as it was.
- `publish_check`: the `GRANTED` handling is asymmetric between redistribution and other permissions, and a new article is not checked against the source `enabled` flag.
- B2: `approved_by` is recorded as given and is not verified against an identity.
- Pilot report `_judge`: a failure that coincides with budget exhaustion is reported first, with `BUDGET_EXHAUSTED` as secondary.
