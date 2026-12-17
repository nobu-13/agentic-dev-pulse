# WP8-B pilot plan

Status: **DRAFT. NOT APPROVED. NOT EXECUTED.** H-1, the WP8 Budget and source enablement are all **unapproved**. Writing this plan approves nothing. It is a design document, not evidence.

Audience: the human project owner. It extends `wp8-prep/pilot-run-plan.md` with the WP8-A implementation in place (`integration/wp8a-handoff.md`).

## 1. Principles

- The first pilot is **1 source and 1 analysis**. Nothing larger starts until a human reviews that result.
- Every claim below about a source basis is read from `sources.json`. Where the file says `UNCONFIRMED`, this plan says unconfirmed.
- A source without a confirmed public ToS, license or official-doc basis stays `enabled: false`.
- The Kiro inquiry reply is **not** a stop condition for the pilot on a source whose basis is already confirmed by a human. Silence from Kiro is **never** permission, and it never turns an unconfirmed source into a permitted one.
- The budgets in this plan are **proposals**. They are not approval to run anything now. No real source is accessed or enabled by this plan.
- If the tags alone cannot support a technically useful article, no article is forced. The run reports the missing information and the need for an additional source (see section 7).
- Even a Draft PR publishes information. Delivery is never performed for real without a confirmed PUBLISH permission (section 3).
- A real Agent launch, real GitHub calls and real HTTPS are unverified (WP8-A tested them only with injected fakes). The pilot is the first real test of each.

## 2. Source candidates and basis checks

State in `sources.json` today. All Kiro sources are disabled. "Agent-proposed" means a draft basis that no human has verified.

| Source | Kind | Acquire / Process / Publish in the file | Status | Basis check before enabling |
|---|---|---|---|---|
| `kiro-crew-git-tags` | GitHub API, required | GRANTED (service terms) / GRANTED (no restriction found, an inference) / same | ELIGIBLE, agent-proposed | Human reads GitHub API terms and confirms the repository is public. Confirm that "no restriction found" is accepted as the basis for facts-only metadata (tag name, SHA) |
| `kiro-crew-release-meta` | GitHub API, required | same as above | ELIGIBLE, agent-proposed | Same as above. Release body must not be read |
| `kiro-crew-git-files` | GitHub API, auxiliary | GRANTED (service terms) / GRANTED (license) / GRANTED (license) | ELIGIBLE, agent-proposed | Human confirms the Apache-2.0 LICENSE file and its scope (CHANGELOG.md, README.md only) |
| `kiro-changelog-feed` | Official feed, required | UNCONFIRMED all stages | CONDITIONAL | Public site terms, robots status and any feed terms must be found and read. Not confirmed today |
| `kiro-changelog-page` | Web page, required | UNCONFIRMED all stages | CONDITIONAL | Same as the feed |
| `kiro-blog-feed` | Official feed, auxiliary | UNCONFIRMED all stages | CONDITIONAL | Same as the feed |
| `kiro-crew-release-notes` | GitHub API, auxiliary | UNCONFIRMED all stages | CONDITIONAL | Release body license scope is unclear. Stays disabled |
| `kiro-docs` | Web page | NOT_GRANTED, out of MVP scope | EXCLUDED | None. Not a candidate |
| `kiro-github-issues` | GitHub API | NOT_GRANTED, out of MVP scope | EXCLUDED | None. No repository license, third-party content |
| `kiro-github-other` | GitHub API | NOT_GRANTED, out of MVP scope | EXCLUDED | None. No repository license |

The `source_id` values are those in `sources.json`. REDISTRIBUTE is `UNCONFIRMED` for every Kiro source, which is acceptable only because the plan never redistributes raw source text.

## 3. Stage judgement (ACQUIRE / PROCESS / PUBLISH / REDISTRIBUTE)

| Stage | Meaning in this pilot | Judgement |
|---|---|---|
| ACQUIRE | Read-only GET of the listed endpoint | Possible only for the three `kiro-crew-*` GitHub API sources, and only after a human verifies and enables one. Feeds and pages: not possible, basis unconfirmed |
| PROCESS | AI analysis by agents, no external LLM API, no model training | Same candidates as ACQUIRE. Needs the PROCESS state to be `GRANTED` after human verification |
| PUBLISH | AI-written summary, quote of at most 200 characters, permalink | Not decided in the pilot. The pilot output is a Draft PR only, and publication is a separate human decision (`wp8-prep/publication-readiness-checklist.md`) |
| REDISTRIBUTE | Raw source text in the public repo | Not done. Unconfirmed everywhere, so nothing is redistributed |

`permission_gate` must return `PERMITTED` for each stage in use. Any other result is a stop. In particular, delivering a Draft PR is itself a disclosure, so the PUBLISH permission must be confirmed before any real delivery. Without it, only the DRY_RUN delivery plan is produced.

## 4. Recommended order

1. `kiro-crew-git-tags`. One request lists tags. Facts only, smallest scope. This is the first pilot source.
2. `kiro-crew-release-meta`. Same API family, metadata only.
3. `kiro-crew-git-files`. Two files, Apache-2.0, needs the license check.
4. `kiro-changelog-feed`, `kiro-changelog-page`, `kiro-blog-feed`. Only after a human finds and records a public basis. Until then they stay disabled, and the plan does not move past step 3.
5. `kiro-crew-release-notes`. Only after its release-body scope is resolved.
6. `kiro-docs`, `kiro-github-issues`, `kiro-github-other`. Excluded.

Each step needs its own human decision. A step never starts because the previous one succeeded.

## 5. Request Budget

Budget values are proposals for the human to set. The code stops on exhaustion (`net_transport.Budget`, `kiro_backfill.validate_budget`).

| Item | Proposal |
|---|---|
| First pilot (`kiro-crew-git-tags`) | 3 requests maximum for the run: 1 expected (one page of tags), 2 spare for a second page or a redirect |
| Per run cap | 10 requests, serial, at least 1 s apart |
| Per source per day | 20 requests |
| Retries | None automatic. 403 or 429 stops the source until a human clears it |

`--request-budget` defaults to **10** (`kiro_cli.DEFAULT_REQUEST_BUDGET`, the per run cap), not to the 3 proposed for the first pilot. The WP8-B pilot must pass `--request-budget 3` explicitly to `plan`, `analyze-prepare` and `kiro-run`, always with the same `--state-root`, or the 3 request cap is not enforced by the code. A run that omits it can send up to 10 requests.

## 6. AI usage and credit estimates

These are **estimates**, not measurements. No real Agent run has happened, and Kiro credit pricing is not known to this repository.

| Item | Estimate |
|---|---|
| Agents per analysis | 3 runs (Agent A, Agent B, Integration) |
| First pilot | 1 analysis, so 3 agent runs. Credit cost: unknown, to be measured and recorded by the human after the run |
| Cap per daily run | 3 analyses (9 agent runs), 1 Draft PR, as in the production flow |
| Ceiling for the pilot | A human sets a credit ceiling before the run. If the usage display exceeds it, stop |

## 7. Counts and frequency

| Item | Value |
|---|---|
| Sources in the first pilot | 1 |
| Analyses in the first pilot | 1 |
| Draft PRs in the first pilot | at most 1 (none if the result is NO_UPDATES) |
| Runs | One manual run, human present. No Scheduled Task. `kiro.json` stays `NOT_REGISTERED` |
| Next runs | One manual run per decision. A daily schedule is a separate approval after at least 3 reviewed manual runs |

If the single analysis finds that tags (name and SHA only) are not enough for a technically useful article, the result is `NO_UPDATES` or an explicit insufficiency report. The report states what is missing and that an additional source (for example `kiro-crew-release-meta`) would be needed. The run does not pad the article, does not widen the source on its own and does not retry.

Summary of the proposed first pilot (a proposal, not an execution approval):

| Item | Proposal |
|---|---|
| Source | 1: `kiro-crew-git-tags` |
| API requests | 3 at most |
| Analyses | 1 at most |
| Agents | Agent A, Agent B and Integration, once each |
| Draft PR | 1 at most, only with confirmed PUBLISH permission |
| Retries | none automatic |
| Runs | one manual run |
| Usage basis | public ToS, license or official document, confirmed by a human per source |
| Credits | human-set ceiling. Measurable only if the usage display shows it, else recorded as `NOT_MEASURED` |

## 8. Stop conditions

Stop and do not retry until a human clears the cause:

- HTTP 403 or 429.
- A gate result other than `PERMITTED` for any stage.
- Request budget exceeded, or unexpected extra paths in a delivery (`FAILED_READBACK`).
- Incomplete collection, prompt generation mismatch (`ANALYSIS_PROMPT_GENERATION_STALE`, `RESUME_PROMPT_GENERATION_MISMATCH`), or an agent that fails to launch.
- An unverified FACT, a ja/en mismatch, Quality REVIEW or BLOCK, or an artifact hash mismatch.
- An objection from a rights holder or a terms change.
- An open Kiro `adp/` Draft PR (carry-over, no new delivery).
- The credit ceiling is reached, or credits cannot be measured and the human has set no other limit.
- The PUBLISH permission is not confirmed at the point of delivery.

A reply to the Kiro inquiry is not on this list. A missing reply is not on it either, and it grants nothing: silence is never treated as a granted permission. The basis is still checked per source from public terms, licenses and official documents.

## 9. JA/EN human review procedure

1. Open the Draft PR. Read the English and Japanese text side by side.
2. Check each FACT against the pinned source permalink. A FACT that cannot be checked is removed or marked as inference.
3. Check that the JA and EN texts say the same thing, that no quote exceeds 200 characters and that no raw source text is present.
4. Check that no claim exceeds the source (no invented dates, versions or intent).
5. Record the result in the PR as approve, request changes or reject. Only a human merge approves the content. Agents never mark `HUMAN_APPROVED`.

## 10. Production integration and recovery

Integration:

- Run `python3 -m adp.cli plan --package kiro ... --state-root <kiro-*> [--request-budget N]` and then `python3 -m adp.cli kiro-run ... --mode DRY_RUN` (implemented in `src/adp/kiro_cli.py`, DRY_RUN is the default) by hand first and read the plan.
- Request accounting scope. The "3 API requests" cap and the cumulative `--request-budget` count Kiro registry-source requests only (the ones sent through the hardened transport). `plan --repo <owner/repo>` also reads this repository's published state and open PRs with `gh`; those reads are not registry sources, the transport refuses such endpoints, and they are outside the cap. They do happen in the pilot only if `--repo` is passed (the pilot DRY_RUN may omit it and use `--data-dir`); the budget does not count them.
- Other commands. `analyze-prepare --package kiro` is connected to the common CLI through the same metered transport as `plan` and `kiro-run`. It requires `--state-root` (exit 2 without it), accepts `--request-budget`, refuses with exit 1 and `PERMISSION_REFUSED` (no client, request or file) while no Kiro source is enabled or PROCESS is not `PERMITTED`, counts its requests in the same state file as `plan` and `kiro-run`, persists a 403/429 stop and then exits 1. It writes only the local `analysis-input/` files and the state root; it makes no remote write, so DRY_RUN remains the only delivery mode it can lead to. Pass `--request-budget 3` for the pilot (see section 5). `handoff-refetch --package kiro` without the offline `--files-dir` is still refused with exit 2 and a pointer to `kiro-run`, so no Kiro request is sent through `gh` outside the budget and the persisted stop.
- Generic Scheduled Task prompt. Step 5 of `docs/ops/scheduled-tasks/run-prompt.md` does not pass `--state-root`, so `plan --package kiro` and `analyze-prepare --package kiro` exit 2 there. That is intended: Kiro is `NOT_REGISTERED` and runs through the Kiro definition and `kiro-run`. The Scheduled Task definitions and `.github` are not changed.
- DRY_RUN is not offline and not free of state writes. With a source enabled, `plan` and the bundle stage of `kiro-run` (also in DRY_RUN) send metered GET requests to `api.github.com` through the hardened transport (Permission Gate ACQUIRE per request, cumulative budget, persisted 403/429 stop). They write no remote state (no push, no PR, no branch), but they do write the local Kiro run state under `--state-root`: `requests_total`, a 403/429 stop with Retry-After, and `PENDING` to `IN_PROGRESS`. A saved stop refuses `plan` and `kiro-run` before any request. The one-time human acknowledgement of a stop (state `INTERRUPTED`) is consumed by whichever of `plan` or `kiro-run` runs first, including a DRY_RUN. With every source `enabled: false` (the shipped state) no request is sent and no state is written.
- The cumulative budget (`--request-budget`, default 10) counts `plan` and `kiro-run` requests together for one state root. It never resets by itself; a human passes a larger value to continue.
- `API_REQUESTS` in the kiro-run report is always `NOT_MEASURED`: the `plan` requests are made by another process, so `kiro-run` cannot state the total. `kiro-run.json` holds `requests_in_bundle_stage` and the cumulative `requests_total`.
- `--mode EXECUTE` is refused while the sources are `enabled: false`. Enabling the one source is a separate human decision and a separate edit of `sources.json` with its approval record. This plan enables nothing.
- The pipeline writes only the Kiro run state and a Draft PR. Default AI-DLC runs are unchanged.
- Delivery execution is new in WP8-B and unverified. The first delivery is watched by a human. `adp.cli deliver --package kiro --execute` is tested from the CLI down to the remote boundary with a simulated remote (`tests/adp/test_adp_wp8a_deliver_cli.py`: PUBLISH permission, `--expect-dual`, plan binding, Delivery Gate, Candidate Gate, then the remote call). A real `gh api` write to GitHub is **unverified**.

Recovery:

- Set the source back to `enabled: false` and close the Draft PR. Nothing is deleted and no history is rewritten.
- A stopped run resumes from its run state. A prompt generation mismatch re-targets the analysis into a new directory and keeps the old ones.
- A bad published record is handled by the rollback plan (`wp8-prep/rollback-plan.md`) and a correction PR.

## 11. The shipped Kiro package cannot yield a publishable candidate (human decision first)

State of current `main` and of this branch, proven by `tests/adp/test_adp_kiro_flow_e2e.py::test_the_shipped_kiro_package_cannot_produce_a_publishable_candidate_but_a_review_state_is_still_a_diagnostic_artifact`:

- With the shipped `packages/kiro/package.json`, the package state is **always `COLLECTION_PARTIAL`**. The divisions `ide`, `cli`, `web` and `powers` are `required_for_package` and have no source, so the package can never be `COMPLETE`, whichever source a human enables.
- A raw Kiro title such as `kiro v1.1.0 (stable)` (no display name in the shipped package) is **BLOCKed by the Quality Gate with `TITLE_VERSION_ONLY`**.
- Therefore **no publishable Kiro candidate can be produced with the shipped configuration**, and a Draft PR from the shipped configuration is refused by the Gates (Quality and Candidate). The Gate decisions are production code and are not relaxed.
- The happy-path tests (`tests/adp/test_adp_kiro_flow_e2e.py`, `test_adp_wp8a_*`) pass only because they run on a **temp copy** of the package (`tests/adp/kiro_flow_fx.py::synthetic_packages_dir`) that marks the source-less divisions as not required and sets `display_name` to "Kiro Crew". The shipped `packages/kiro/` is not changed. A passing synthetic E2E is not evidence that the shipped configuration can publish.
- The Kiro UI input (`adp.kiro_view_adapter`, `tests/adp/test_adp_wp8a_kiro_view.py`) has a second limit of the same kind: a scope declaration must name every source of a division and every named source must be `OK`. The shipped `crew` division includes the disabled `kiro-crew-release-notes`, which is not allowed as analysis input, so no valid declaration exists for it. The test moves that source to `package_wide_source_ids` in a temp copy.

**The package definition is a human decision, and WP8-B cannot reach a Draft PR before it is made.** The owner has to decide, in a reviewed change to `packages/kiro/`, which divisions are required for a package whose only source is the Kiro Crew repository, what the `display_name` is, and how `kiro-crew-release-notes` is treated. Until then the pilot can end at `COLLECTION_PARTIAL` or `BLOCK`, which is the correct result, and it must not be worked around by editing the Gates or the test fixtures. This plan does not make that decision.

## 12. Approval status

| Item | Status |
|---|---|
| H-1 | UNAPPROVED |
| WP8 Budget | UNAPPROVED |
| Source enablement | UNAPPROVED. All 10 Kiro sources are `enabled: false` |
| Real Agent launch, real GitHub, real HTTPS | UNVERIFIED |
| Scheduled Task registration | NOT_REGISTERED |
