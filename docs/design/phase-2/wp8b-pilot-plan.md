# WP8-B pilot plan

Status: **DRAFT PLAN. NOT AN EXECUTION APPROVAL. NEITHER PILOT IS RUN NOW.** Writing this plan enables no source, sends no request, launches no agent and registers no Scheduled Task. A human decides separately, in writing, to start each pilot.

Audience: the human project owner. It replaces the earlier permission-first plan. The rule it follows is `collection-policy.md` (collect first, stop only for a known restriction). The scope of each source is in `source-classification.md`. The WP8-A implementation is described in `integration/wp8a-handoff.md`.

## 1. Principles

- Two pilots, in order. Pilot 1 verifies real collection only. Pilot 2 runs at most 1 analysis and at most 1 Draft PR, then a human reviews it. Pilot 2 starts only after a human has read the Pilot 1 result.
- The pilot does not depend on an individual permission, a reply to an inquiry, or an H-1 decision. The gate (`src/adp/permission_gate.py`) stops only for a known restriction (collection-policy section 1). An unconfirmed item is listed, never read as a grant, and never a stop reason by itself.
- The pilot is not limited to tags. The required sources are the Crew tags and release metadata and the changelog (feed or page). Tags alone give name and SHA only, which cannot support a technical article (section 8).
- Budgets in this plan are proposals for a human to set. Where a number below differs from the file, the human sets the number when starting the run.
- A real Agent launch, real GitHub calls and real HTTPS to Kiro sources are unverified. WP8-A tested them only with injected fakes. Pilot 1 is the first real test of the collection path, Pilot 2 of the agent and delivery path.
- A Draft PR on this repository can be public. Delivery discloses the analysis text. REDISTRIBUTE stays strict, so a Draft PR carries derived facts and quotes of at most 200 characters, never raw source text.
- Nothing in either pilot sets `GRANTED` for any permission state, and no document of the pilot says a permission was obtained.

## 2. Sources

Taken from the `classifications` map of `sources.json` (`source-classification.md`). Every Kiro source is `enabled: false` today. Enabling one is a reviewed edit of `sources.json` on the working branch by a human, not by this plan and not by an agent.

| Source | Scope | Role in the package | Method | Pilot use |
|---|---|---|---|---|
| `kiro-crew-git-tags` | IN_SCOPE | REQUIRED (crew), primary | GitHub REST API, tags of `kirodotdev/KiroCrew` | Pilots 1 and 2 |
| `kiro-crew-release-meta` | IN_SCOPE | AUXILIARY by `source_role_overrides` (Pilot 2 readiness decision), disabled for now | GitHub REST API, release metadata fields only, no bodies | Not read in Pilot 2. Not reading Releases never blocks a candidate or an article |
| `kiro-changelog-feed` | IN_SCOPE | AUXILIARY by `source_role_overrides` | Official feed, metadata only (the registered `feed.xml` URL is unverified, `feed.rss` and `feed.atom` were seen as links) | Pilots 1 and 2. Alternate path to the changelog |
| `kiro-changelog-page` | IN_SCOPE | AUXILIARY by `source_role_overrides` | Single HTML page, metadata only | Pilots 1 and 2. Alternate path to the changelog |
| `kiro-crew-git-files` | IN_SCOPE | REQUIRED for package `kiro` by `source_role_overrides` (registry entry stays AUXILIARY), primary | GitHub contents API, CHANGELOG.md and README.md (README stays collected) | Pilot 2 |
| `kiro-blog-feed` | IN_SCOPE | AUXILIARY | Official feed, metadata only | Not in the pilots |
| `kiro-crew-release-notes` | IN_SCOPE | AUXILIARY | Release bodies | Not in the pilots. Stays disabled |
| `kiro-docs`, `kiro-github-issues`, `kiro-github-other` | OUT_OF_SCOPE | none | not used | Refused by the gate (`SOURCE_OUT_OF_SCOPE`) even if enabled |

Known restriction check before enabling the two kiro.dev sources: enabling needs `prohibition_review` set from `OPEN` to `RESOLVED` in the classification by a human (registry validation refuses an enabled `OPEN` source). the AWS Site Terms robots clause is listed as Unconfirmed in `source-classification.md`. If a human finds that it applies to the endpoint, it is added to `known_prohibitions`, and the gate then refuses ACQUIRE for that source. That is the only reason to leave those two sources out. Then the changelog is not collected and the Crew sources alone give the run a partial result (section 8).

## 3. Stages

| Stage | In the pilots | Rule |
|---|---|---|
| ACQUIRE | Read-only GET of the endpoints above | Allowed with code `COLLECTABLE_PERMISSION_UNCONFIRMED` unless a known restriction applies |
| PROCESS | AI analysis by agents, no external LLM API, no training | Same rule. Pilot 2 only |
| PUBLISH | Derived summary, quote of at most 200 characters, link to the source | Same rule. A Draft PR is a publication of that text |
| REDISTRIBUTE | Raw source text | Strict. Not done. The Kiro view calls this check for quoted anchors, so a real Kiro page needs a valid record |

## 4. Request Budget

One budget per Run. The first process stores it in the Kiro Run State. A later process cannot change it (`BUDGET_CONFLICT`, exit 2). The number is the SOURCE-ACQUISITION hard limit: no request to a Kiro source is sent once it is reached. It is not a limit on all requests. On the GitHub (`gh api`) path of WP8-B (now also the normal path of `plan`, `analyze-prepare` and `kiro-run`) the budget contract of `wp8b-github-transport-decision.md` applies instead: launches capped per command by `--launch-cap` (Pilot 1: 5; Pilot 2 proposal: 8 in all), the HTTP stop threshold is the request budget, and no strict hard upper bound on HTTP requests is guaranteed. `state_check` and `delivery` requests are counted apart (recorded after the fact, never stopped, and they do not use up the source budget: the source count starts from `source_acquisition` alone, and the 20 of Pilot 2 stays 20 however many `state_check` requests the Run recorded; `requests_total` is only the reporting sum of the measured classes), and agent launches and credits are separate figures in `kiro-run.json` `usage_report`. An unmeasured class is `NOT_MEASURED`, never 0 (`docs/ops/scheduled-task-parameters/kiro.json`).

| Pilot | Budget | Expected use |
|---|---|---|
| Pilot 1 | `--request-budget 10` | Tags 1 to 2 requests, release metadata 1 to 2, changelog feed 1, changelog page 1: 4 to 6 requests, 4 spare for a second page or a redirect. `kiro-crew-git-files` adds 2 and is left out unless the human adds it |
| Pilot 2 | `--request-budget 20`, `--launch-cap` 3 for `plan` and 5 for `kiro-run` (8 gh launches in all) | `plan`: CHANGELOG.md, README.md, Tags page 1 = 3 launches. `kiro-run` with one analysis target: the same 3 plus the commit-pinned CHANGELOG.md = 4 launches (measured offline: 7 launches, `requests_total` 7). A separate `analyze-prepare` would add 4 more (11 in all, still within 20, over the 8 launch proposal): `kiro-run` already writes the bundle and the target sidecar, so it is not needed. Own-repository reads of `plan` and `analyze-prepare` (`state_check`), and at most 1 delivery (`delivery`, a handful of `gh api` calls) |

Pilot 2 needs a new Run state root, so its number is not constrained by Pilot 1. Serial requests, at least 1 s apart. No automatic retry. HTTP 403 or 429 stops the source until a human clears it.

## 5. AI usage cap

Kiro credit pricing is not known to this repository, and the usage display may not be readable by the run. So the cap has two parts.

| Item | Cap |
|---|---|
| Credits | A human sets a ceiling before Pilot 2 and reads it from the usage display. **No code enforces a Credits ceiling**: `kiro-run --credits X` only records a value the caller measured (`usage_report.credits`, report item `CREDITS`), otherwise `NOT_MEASURED`. The human watches the ceiling |
| Agent launch count (surrogate) | At most 3 launches: Agent A, Agent B, Integration Agent, once each, for 1 analysis. A fourth launch, or any relaunch, is a stop. Code enforces only the analysis target cap (`MAX_ANALYSES`, the session cap); the launches themselves are made by the Scheduled Task or the human, and `--agent-launches N` only records the count. Distinct from Credits |
| Analyses | 1 at most. The cap of a run is the `session.session_cap` of the definition passed to `plan` and `kiro-run` (3 in `docs/ops/scheduled-tasks/kiro.json`, which must equal the plan cap). Pilot 2 uses a copy of that file outside the repository with `session_cap` 1 (`--manual-run`), so that `kiro-run` builds one bundle (4 launches) and not three (6) |
| Draft PRs | 1 at most. None if the result is NO_UPDATES |
| Pilot 1 | 0 agent launches |

## 6. Exact commands

`<WORK>` is a scratch directory outside the repository. `<OWNER/NAME>` is this repository. Arguments are those of `docs/ops/scheduled-task-parameters/kiro.json`. Run from a clean clone of the working branch with the Runtime Gate and CI of `TARGET_SHA` passing.

Pilot 1, collection verification (no agent, no remote write):

```
python3 -m adp.cli plan --package kiro --out <WORK>/plan --repo <OWNER/NAME> --data-dir data \
  --scheduled-definition docs/ops/scheduled-tasks/kiro.json \
  --state-root <WORK>/kiro-state --request-budget 10
python3 -m adp.cli kiro-run --plan <WORK>/plan/plan.json --state-root <WORK>/kiro-state \
  --scheduled-definition docs/ops/scheduled-tasks/kiro.json --mode DRY_RUN --out <WORK>/kiro-out
```

Read `<WORK>/kiro-out/kiro-run.json`: `request_scopes` (measured and NOT_MEASURED classes, `recorded_total`), the per division completion (`COLLECTION_PARTIAL` is expected, because `ide`, `cli`, `web` and `powers` have no source), and each source `OK`, `FAILED` or `LIMITED`. A human then records the result and decides whether Pilot 2 starts.

Pilot 2, one analysis and one Draft PR (after a human go and only after the sources are enabled by the reviewed change). The target is not pinned: `plan` chooses the latest useful update by the existing candidate rules (session cap 1, so at most one), and `kiro-run` analyzes exactly the plan's `this_run`. If upstream changed in between (the candidate is no longer NEW, or its content hash differs) `kiro-run` stops (`BUNDLE_BUILD_FAILED`) and nothing is analyzed. A tag that appears after the plan does not change the target. Each long command runs as a foreground call with the tool timeout set to 1800000 ms and wrapped in `timeout 1800`, never in the background. `<DEF1>` is a copy of `docs/ops/scheduled-tasks/kiro.json` outside the repository with `session.session_cap` 1; the repository file is not changed:

```
python3 -m adp.cli plan --package kiro --out <WORK>/plan --repo <OWNER/NAME> --data-dir data \
  --scheduled-definition <DEF1> --manual-run \
  --state-root <WORK>/kiro-state --request-budget 20 --launch-cap 3
python3 -m adp.cli kiro-run --plan <WORK>/plan/plan.json --state-root <WORK>/kiro-state \
  --scheduled-definition <DEF1> --manual-run --mode DRY_RUN --out <WORK>/kiro-out --launch-cap 5
```

Check `kiro-run.json` (`analyses` is the one `this_run` id of `<WORK>/plan/plan.json` (`<TARGET>`, for example `kiro-tag-v0.16.1`), `usage_report.source_acquisition_requests`) and that `<WORK>/kiro-out/analyze/analysis-input/<TARGET>.json` has `provenance.pin_status` `PINNED` and `release_classification.classification` `TAG_ONLY` (no GA, no release date is asserted). `plan` skips a stable tag that has no CHANGELOG section (`CHANGELOG_SECTION_NOT_FOUND`, `candidate_rules.stable_evidence`; re-evaluated on every plan, never recorded), so the newest tag with a section is chosen. If the pinned CHANGELOG still has no section for the version, the bundle is INSUFFICIENT_SOURCES and no article is written. `analyze-prepare --run-decision <WORK>/kiro-out/kiro-run-decision.json --select <TARGET> --launch-cap 4` works too but repeats the collection and is not needed for the Kiro delivery (the target sidecar is in `kiro-out/analyze`).

Then Agent A, Agent B and the Integration Agent run once each as in `docs/ops/scheduled-tasks/kiro.json` steps 7 to 13 (validation, Quality Gate, Candidate Gate). Delivery is a dry run first, then `deliver --package kiro --out <dir> --repo <OWNER/NAME> --expect-dual --state-keys-plan <WORK>/kiro-out/kiro-plan.json --state-dir <WORK>/kiro-state/runs --execute` only after the Delivery Gate and a human go. Budget absent after the first command means the stored one.

`--mode EXECUTE` of `kiro-run` is refused while a source it needs is `enabled: false`, and enabling is the human edit of section 2.

## 7. Stop conditions

Stop and do not retry until a human clears the cause:

- HTTP 403 or 429.
- A gate refusal: `KNOWN_PROHIBITION`, `SOURCE_OUT_OF_SCOPE`, `SOURCE_DISABLED`, `ROBOTS_DISALLOWED`, `STATE_NOT_GRANTED`, `EVIDENCE_REVOKED`. `COLLECTABLE_PERMISSION_UNCONFIRMED` is not a stop.
- `BUDGET_CONFLICT`, request budget exhausted, or unexpected extra paths in a delivery (`FAILED_READBACK`).
- A required source `FAILED`, disabled or `INCOMPLETE` (`INCOMPLETE_COLLECTION`). For package `kiro` (`per_update_publishability` `EVIDENCE_BASED`) a `LIMITED` scope of a source that was read OK (for example one Tags page) is not a stop: Package and Division coverage stay `COLLECTION_PARTIAL`, and each article is judged by its own evidence (pinned CHANGELOG section, Quality Gate, Candidate Gate).
- Prompt generation mismatch (`ANALYSIS_PROMPT_GENERATION_STALE`, `RESUME_PROMPT_GENERATION_MISMATCH`), or an agent that fails to launch.
- A fourth agent launch, or the human credit ceiling is reached.
- An unverified FACT, a ja/en mismatch, Quality BLOCK (no Draft PR), or an artifact hash mismatch. Quality **REVIEW is not a stop**: it follows the Phase 1.1 rule (PASS: Draft PR possible; REVIEW: Draft PR possible with the stated reason codes in the PR body, for example `completeness.partial` for a LIMITED tags page; BLOCK: no Draft PR). A missing required evidence, an unmet PUBLISH condition or a serious quality problem is never downgraded to REVIEW. The Human Gate (merge) decides.
- An open Kiro `adp/` Draft PR (carry-over, no new delivery).
- A rights holder objection or a terms change.

An unconfirmed permission, a missing reply to an inquiry, and the absence of any individual permission are not stop conditions.

## 8. Insufficient information

If the collected information cannot support a technically useful article (for example only tag names and SHAs), the run reports `INSUFFICIENT_SOURCES` with what is missing, and the title section T rule applies: no article is forced and no title is invented. The run does not pad the text, widen the source on its own or retry. Pilot 2 then ends at NO_UPDATES or the insufficiency report, which is a normal end.

## 8a. Scope and PUBLISH: basis from the existing records (not a permission)

Scope: the initial public scope is the Crew division only. `ide`, `cli`, `web` and `powers` are `NO_SOURCE` (`NOT_COVERED`), and nothing on the site says that Kiro as a whole is covered (`whole_product_coverage` false). Update 2026-12-19 (owner decision, [approval comment](https://github.com/nobu-13/agentic-dev-pulse/pull/18#issuecomment-7860922052) by nobu-13, start HEAD 64875d09): the owner enabled `kiro-crew-git-tags` and `kiro-crew-git-files`, approved the Crew-only Scope Policy (`packages/kiro/scope-policy.json`) and the matching Scope Declaration (`packages/kiro/scope-declaration.json`, generated from the policy), and accepted the publication policy below for these two sources. `kiro-crew-release-meta` (Releases) and every other Kiro source stay disabled, and Releases are excluded from the approved scope. `packages/kiro/scope-policy.proposal.json` stays as the earlier proposal (not read by the pipeline). The owner decision is not a formal permission from GitHub or the source owner and does not override applicable restrictions. `redistribution_permission` stays `UNCONFIRMED`. `scripts/wp8b_pilot1.py` now refuses with `PRODUCTION_KIRO_ENABLED` (expected: Pilot 1 needs all Kiro sources disabled in `sources.json`).

Intended publication: public, non-personal technical information; technical research, analysis and education; original Japanese and English articles, free of charge; no copied source text, no full translation, no personal data; sources and licenses respected.

From `docs/ops/wp8b-pilot1-terms-check.md` sections 5 and 6 (FACT = quoted records, INFERENCE = reading, not legal advice):

- FACT: ToS section D.8 says the Terms do not restrict lawful access to or use of the contents of public repositories by third parties, unless set forth otherwise. Section H (API Terms) forbids abuse, excessive requests, token sharing and spam or the sale of personal information. AUP section 7 lists research and archiving as allowed uses of information from the Service, forbids spamming and selling personal information, and requires Privacy Statement compliance for personal data. The Apache-2.0 License applies to the repository files (`CHANGELOG.md`, `README.md`), not to API metadata or Release bodies.
- INFERENCE: no quoted text forbids an original analysis article built from public technical facts without personal data. Section 7 can be read as an example list or as a closed list; the text alone does not decide it.
- UNKNOWN: whether publishing an article is covered by AUP section 7. The registry permission records are agent-proposed and not verified by a human. **No explicit prohibition found is not a formal permission**; nothing here sets a permission to `GRANTED`.

## 9. Human review of the Draft PR (Pilot 2)

1. Open the Draft PR. Read the English and Japanese text side by side.
2. Check each FACT against the pinned source permalink. A FACT that cannot be checked is removed or marked as inference.
3. Check that JA and EN say the same, that no quote exceeds 200 characters, that no raw source text is present and that the title names the change, not only a version.
4. Check that no claim exceeds the source.
5. Record approve, request changes or reject in the PR. Only a human merge approves the content. Agents never mark `HUMAN_APPROVED`. The Draft PR can be public, so check it as a disclosure before delivery.

## 10. Recovery

- Set every enabled Kiro source back to `enabled: false` and close the Draft PR. Nothing is deleted and no history is rewritten.
- A stopped run resumes from its run state under `<WORK>/kiro-state`. A 403 or 429 stop needs the human acknowledgement (`INTERRUPTED`) on a later day. A prompt generation mismatch re-targets the analysis into a new directory and keeps the old ones.
- A bad published record is handled by `wp8-prep/rollback-plan.md` and a correction PR.
- A bad Pilot 1 result is discarded by deleting `<WORK>`. No repository state was written.

## 11. State of the shipped Kiro package

- Collection by division: with `source_role_overrides` (`kiro-changelog-feed` and `kiro-changelog-page` are AUXILIARY), the package can reach `COLLECTION_PARTIAL` with every REQUIRED source `OK`, and a run whose only fresh divisions are collected ends as `NO_UPDATES` (`NO_UPDATES_IN_COLLECTED_DIVISIONS`) or goes on to analysis. The divisions `ide`, `cli`, `web`, `powers` have no source, so the package is never `COMPLETE`. That is stated, not worked around. `COLLECTION_PARTIAL` is coverage state only: with `per_update_publishability: EVIDENCE_BASED` (package `kiro`) it does not by itself make an individual update unpublishable. Each update still passes the existing Quality, Candidate, Delivery and Human Gates, and nothing unverified is inferred.
- Display name: `Kiro`. A title that is only a version is BLOCKed (`TITLE_VERSION_ONLY`). The agent title (section T) is optional and descriptive.
- Scope declaration: the Kiro view needs a human-approved `packages/kiro/scope-declaration.json` before real publication. This plan does not write it. A `crew` declaration may omit the disabled `kiro-crew-release-notes`.
- Real view: the site accepts a REAL Kiro view only for records already published on `main` and bound by digest. A Draft PR is not published, so a Pilot 2 result appears on the site only after the human merge and a separate view change.

## 12. Status

| Item | Status |
|---|---|
| This plan | Not an execution approval |
| Pilot 1 | Not run |
| Pilot 2 | Not run |
| Source enablement | Done by the owner on 2026-12-19 for `kiro-crew-git-tags` and `kiro-crew-git-files` only (approval comment PR 18 issuecomment-7860922052). The other 8 Kiro sources, including `kiro-crew-release-meta`, are `enabled: false` |
| Real Agent launch, real GitHub, real HTTPS to Kiro | Unverified |
| Scheduled Task registration | `NOT_REGISTERED` |
| Scope declaration for the Kiro view | Crew only, approved by the owner on 2026-12-19 (`packages/kiro/scope-declaration.json`); whole-product coverage is not claimed |
| Draft PR delivery | Can be public. Real remote write unverified |

## Addendum: GitHub path (WP8-B)

The Crew sources of Pilot 1 are read through `gh api` (`GitHubSourceClient`), not through direct HTTPS; see `wp8b-github-transport-decision.md`. The statements above about direct HTTPS describe the first attempt, which ended in an HTTP 403 whose cause is still UNKNOWN. The re-run command is in `docs/ops/kiro-operations-runbook.md` section 8a.

## Unverified

- A real Agent launch (Agent A, Agent B, Integration) has not been run.
- Real GitHub calls and real HTTPS requests to Kiro sources have not been made. Tests use an injected opener and a socket guard.
- Delivery is exercised only against a simulated remote (`tests/adp/test_adp_wp8a_deliver_cli.py`).
- The rendered Kiro page for a view built from a real record has not been reviewed in a browser against real data.
- Whether the registered `feed.xml` endpoints exist is unverified.
