# WP8-A handoff

Status: **WP8-A is implemented and connected, but disabled.** Source enablement is a separate human edit and has not happened. Real source fetching has not happened. The H-1 precondition is retired by `collection-policy.md` (collect first); that does not mean any permission was obtained or recorded.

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
| Kiro UI link | `src/adp/kiro_view_adapter.py` converts the delivered common-path record into the `adp.kiro_view.build_view` input (synthetic mode only). Chain test: `tests/adp/test_adp_wp8a_kiro_view.py`. The rendered Kiro page (`ADP_KIRO_VIEW` site build) is a manual preview step and was not driven from the CLI. The default site build is unchanged. No CLI subcommand writes a view. Manual preview procedure: see the next section. |
| Shipped package limits | `wp8b-pilot-plan.md` section 11: the shipped Kiro package yields `COLLECTION_PARTIAL` and `TITLE_VERSION_ONLY` BLOCK, so the package definition is a human decision before WP8-B can reach a Draft PR. The WP8-B pilot must pass `--request-budget 3`. |

## Manual Kiro UI preview (synthetic only)

No CLI subcommand writes a Kiro view. A preview is made by hand from a delivered synthetic record, as `tests/adp/test_adp_wp8a_kiro_view.py` does (the `chain` fixture and `test_the_view_is_written_only_outside_the_repository_and_is_always_synthetic`):

1. Build the entry: `adp.kiro_view_adapter.build_entry(record, analysis_input_bundle, package_cfg, candidate_source_ids, registry, now)`. The adapter refuses a record whose `source_url` host is not `example.invalid` (`SOURCE_HOST_NOT_SYNTHETIC`). It never rewrites a URL.
2. Evaluate the declared scope and build the view: `adp.kiro_view.evaluate_scope(declaration, prepare_report, registry, now)`, then `adp.kiro_view.build_view(evaluation, declaration, [entry], registry, now=now)`. The result is always `data_origin: SYNTHETIC`; `synthetic=False` raises `REAL_VIEW_NOT_SUPPORTED`.
3. Write it as JSON (`json.dumps(view, ensure_ascii=False, sort_keys=True)`) to a file **outside** the repository.
4. Build the preview site from `site/`: `ADP_PREVIEW_DEPLOY=1 ADP_SITE_DATA=preview-data/synthetic-v1 ADP_KIRO_VIEW=/abs/path/kiro-view.json npm run build`. Without `ADP_KIRO_VIEW` the build is unchanged (no Kiro pages).

The site accepts only a SYNTHETIC view whose every item `source.url` host is `example.invalid` and which carries no publication or review marker (`site/src/lib/product-view.ts`, `kiroSyntheticProblems`). A REAL view is not publishable (`REAL_VIEW_NOT_SUPPORTED`, `KIRO_REAL_VIEW_NOT_APPROVED_FOR_PUBLICATION`). Verified in a throwaway clone with the view generated from the E2E chain: the preview build outputs `kiro/index.html` and `ja/kiro/index.html` (42 `index.html` files); the build without `ADP_KIRO_VIEW` outputs 40 and no Kiro page.

## Preconditions for WP8-B wiring

- DNS rebinding and the total read time are handled in `src/adp/net_transport.py`: `https_opener` resolves the host once, checks the addresses and connects to the vetted IP (SNI and Host set to the name), and a total deadline bounds the whole read. Both are tested with injected sockets. A real connection to a source is still unverified.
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

## Collection-first round (branch `wp8a/collection-first`)

| Item | Result |
|---|---|
| Policy and classification | `collection-policy.md`, `source-classification.md`, `classifications` map in `sources.json`. The gate allows ACQUIRE, PROCESS and PUBLISH with `COLLECTABLE_PERMISSION_UNCONFIRMED` unless a known restriction applies. REDISTRIBUTE stays strict |
| Per division completion, roles | `kiro_pipeline` accepts `COLLECTION_PARTIAL` when every REQUIRED source is `OK`. `packages/kiro/package.json` has `source_role_overrides` for the two changelog sources (AUXILIARY) |
| Scope declaration | `kiro_scope` names only non-AUXILIARY sources of a division. A human-approved `packages/kiro/scope-declaration.json` is still needed before real publication |
| UI | Scope labels (In Scope, Out of Scope), `ui-source-labels.md`. The site accepts a REAL Kiro view only for records already published on `main` |
| Budget | One Run budget with request classes, `docs/ops/scheduled-task-parameters/kiro.json` |
| Title | Optional descriptive agent title, section T of `docs/ops/agentic-analysis-instructions.md` |
| Pilots | `wp8b-pilot-plan.md`: Pilot 1 real collection verification, Pilot 2 one analysis and one Draft PR. Not an execution approval. Neither is run |
| Mutation checks | First run 12 survivors, each answered by a new test. Final run 52 mutations: 52 killed, 0 survived. REAL view re-run 20 mutations: 20 killed, 0 survived. Removing the `prohibition_review` check fails 3 tests |
