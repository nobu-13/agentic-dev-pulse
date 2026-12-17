# WP8-A handoff

Status: **WP8-A is implemented and connected, but disabled.** H-1, the WP8 Budget and source enablement remain **unapproved**. Real source fetching has not happened.

## What was implemented

| Step | Result |
|---|---|
| Real Transport | `src/adp/net_transport.py` (new). Opener injected, so tests use no socket. It is not wired to any registered source. `https_opener` imports `socket` lazily. Endpoints are bound to the registry: every endpoint passed to `NetTransport` must be one of the registry source's own `endpoints` (https URLs, compared by scheme, host and path), otherwise `CONFIG_INVALID`. WP8-B should pass no endpoints of its own beyond that set. `http.client.HTTPException` from the opener becomes `NetError("NETWORK")`. |
| Permission Gate enforcement | ACQUIRE is re-checked through `permission_gate` before every request, redirect hop and page. The budget is taken before the opener call. 403 and 429 set a persistent stop with resume info. Downstream Kiro stages check PROCESS, PUBLISH and REDISTRIBUTE through the gate. |
| Connection to Decision and Run State | `src/adp/kiro_pipeline.py` (new, `python3 -m adp.kiro_pipeline`). Explicit path, `DRY_RUN` by default, EXECUTE refused while a Kiro source is disabled. `cli.py`, `run_state.py` and `agentic.py` are unchanged. |
| Prompt generation | `kiro_dryrun.PROMPT_GENERATION` carries the `generator_contracts` generation. A stale generation stops with `ANALYSIS_PROMPT_GENERATION_STALE` and re-targets the candidate. |
| Agent contract, gates, synthetic E2E | Tests only: `tests/adp/test_adp_wp8a_e2e.py`, `tests/adp/test_adp_wp8a_agent_contract.py`, `tests/adp/test_adp_wp8a_pipeline.py`. |

## Final integration, review round 5

| Requirement | Result |
|---|---|
| `analyze-prepare --package kiro` connected to the common CLI | Done. Uses the metered `TransportClient` and the Kiro run state under `--state-root` (required), `--request-budget` (default 10), PROCESS Permission Gate (exit 1 `PERMISSION_REFUSED` before any client or file, which is the shipped state), persisted 403/429 stop. AI-DLC `analyze-prepare` is unchanged (same code path, same output). |
| `cli._deliver --execute` for Kiro, end to end | Tested in `tests/adp/test_adp_wp8a_deliver_cli.py` down to the `GhApiRemote` construction boundary with a `SimulatedRemote`. A real remote write is **unverified**. |
| Kiro UI link | `src/adp/kiro_view_adapter.py` converts the delivered common-path record into the `adp.kiro_view.build_view` input (synthetic mode only). Chain test: `tests/adp/test_adp_wp8a_kiro_view.py`. The rendered Kiro page (`ADP_KIRO_VIEW` site build) is a manual preview step and was not driven from the CLI. The default site build is unchanged. No CLI subcommand writes a view. |
| Shipped package limits | `wp8b-pilot-plan.md` section 11: the shipped Kiro package yields `COLLECTION_PARTIAL` and `TITLE_VERSION_ONLY` BLOCK, so the package definition is a human decision before WP8-B can reach a Draft PR. The WP8-B pilot must pass `--request-budget 3`. |

## Preconditions for WP8-B wiring

- `https_opener` resolves the host, checks the addresses, then lets `HTTPSConnection` resolve the name again. A hostile name can answer with a public address first and a private one second (DNS rebinding). Before `https_opener` is bound to a registered source, it must connect to the vetted IP (with SNI and Host set to the name) or the wiring review must accept the risk explicitly. The per-socket timeout also does not bound total read time, so a total deadline must be added in the same review.
- `kiro_pipeline` re-targets a stale candidate to a new `content_sha256` (the target hash) and keeps the real article hash in `kiro_origin_content_sha256`. Anything that publishes or verifies against the real article hash in the WP8-B delivery wiring must read the origin field, not the target hash.

## Unverified

- A real Agent launch (Agent A, Agent B, Integration) has not been run. Only the failure behavior is tested.
- Real GitHub calls and real HTTPS requests have not been made. Tests use an injected opener and a socket guard.
- Delivery is planned only, never executed against a real remote. `deliver --execute` is exercised only against a simulated remote.
- The rendered Kiro page for a view built from a real record has not been built or reviewed in a browser.

## Not approved

- H-1.
- WP8 Budget.
- Source enablement and real source fetching. Kiro stays `NOT_REGISTERED` and `enabled: false`.

The next step is the pilot described in `wp8b-pilot-plan.md`, which needs human approval first.
