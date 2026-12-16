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

## Preconditions for WP8-B wiring

- `https_opener` resolves the host, checks the addresses, then lets `HTTPSConnection` resolve the name again. A hostile name can answer with a public address first and a private one second (DNS rebinding). Before `https_opener` is bound to a registered source, it must connect to the vetted IP (with SNI and Host set to the name) or the wiring review must accept the risk explicitly. The per-socket timeout also does not bound total read time, so a total deadline must be added in the same review.
- `kiro_pipeline` re-targets a stale candidate to a new `content_sha256` (the target hash) and keeps the real article hash in `kiro_origin_content_sha256`. Anything that publishes or verifies against the real article hash in the WP8-B delivery wiring must read the origin field, not the target hash.

## Unverified

- A real Agent launch (Agent A, Agent B, Integration) has not been run. Only the failure behavior is tested.
- Real GitHub calls and real HTTPS requests have not been made. Tests use an injected opener and a socket guard.
- Delivery is planned only, never executed.

## Not approved

- H-1.
- WP8 Budget.
- Source enablement and real source fetching. Kiro stays `NOT_REGISTERED` and `enabled: false`.

The next step is the pilot described in `wp8b-pilot-plan.md`, which needs human approval first.
