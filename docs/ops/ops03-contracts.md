# OPS-03 contracts

## Release identity (OPS-001)

### Problem

Metadata-only records have no `canonical_key` field. In the published state their `canonical_key` was `None`, so a
Release or Tag candidate for the same version of the same repository never matched and was planned `NEW`.

### Design

No new Release Identity identifier was introduced. The existing `canonical_key` is supplemented: `src/adp/identity.py`
derives it for Metadata-only records in the same form Release and Tag candidates use,
`https://github.com/<owner>/<repo>/releases/tag/<tag>`.

- A record with a non-empty `canonical_key` keeps it (origin `RECORD`).
- A `METADATA_ONLY` record derives it from `official_source.url` (origin `DERIVED_FROM_OFFICIAL_SOURCE`). Accepted:
  a release tag URL whose tag equals `version`, or a commit URL whose sha equals `commit_sha` when `version` is set
  (the key is then built from the version).
- Anything else (other host, tag mismatch, missing version, unparsable URL) raises `IdentityError(AMBIGUOUS_IDENTITY)`.
  `load_published` lets it propagate as `ValueError`; `load_remote_state` raises `RemoteStateError(IDENTITY_AMBIGUOUS)`.
  Both fail closed.
- Other records without a `canonical_key` keep the legacy behavior (`None`).
- The key contains host, owner, repo and tag, so the same version in another repository never collides, and `v1.0`
  never matches `v1.0.1`. No version is hard-coded.

`published_entry` keeps `{content_sha256, canonical_key}` for analyzed records. Metadata-only entries additionally
carry `record_kind`, `commit_sha` and `release_classification`, which the plan uses as evidence.

### Decision table (`plan.build_plan`, at the existing DUPLICATE_CANONICAL_KEY position)

Applies when the candidate is not published under its own `update_id` and its key is published. The order of the
other branches is unchanged.

| Published records with the key | Evidence | Decision | reason_code |
| --- | --- | --- | --- |
| more than one | not evaluated | PENDING | `AMBIGUOUS_IDENTITY` |
| one analyzed record | not evaluated | EXCLUDED | `DUPLICATE_CANONICAL_KEY` |
| one Metadata-only record | UNCHANGED | EXCLUDED | `DUPLICATE_CANONICAL_KEY` |
| one Metadata-only record | CHANGED | PENDING | `EVIDENCE_CHANGED_REVIEW_REQUIRED` |
| one Metadata-only record | UNDETERMINABLE | PENDING | `IDENTITY_EVIDENCE_UNDETERMINABLE` |
| one Metadata-only record | UNDETERMINABLE and a source outcome is not OK | PENDING | `IDENTITY_EVIDENCE_FETCH_FAILED` |

Approved content is never changed or promoted automatically, and a Metadata-only match is never preferred
unconditionally. A changed or unknown result is never `NEW`; a human decides.

Evidence (`identity.compare_metadata_only_evidence`) is the commit the version points to plus the release
classification (stable, prerelease, draft map to FORMAL_RELEASE, PRERELEASE, DRAFT). The commit is the tag
candidate's `commit_sha`, or for a release candidate the `commit_sha` of a tag candidate in the same collection with
the same `canonical_key`. `content_sha256` differences are ignored because candidate hashes and record hashes are
computed from different material. A missing commit is UNDETERMINABLE, never CHANGED or UNCHANGED.

Each such candidate carries `identity_match` (`matched_update_id`, `matched_record_kind`, `evidence_state`,
`evidence_reasons`), an additive optional field in `schemas/plan.schema.json`.

### NOT_PROVEN

- Whether a changed commit or a newly published Release means the Metadata-only record should be re-analyzed. The
  plan only stops and asks for review.
- Identity for Metadata-only records whose `official_source.url` is not a GitHub release tag or commit URL. These are
  rejected, not guessed.
- Renamed or transferred repositories: the key follows the URL recorded in the record and the candidate.
- Tag candidates for tags that were deleted and recreated with the same name and commit.
- Behavior against live GitHub data. Verification uses synthetic fixtures and the committed records only.

## Session limits (OPS-003)

Two limits exist and keep different values.

| Limit | Owner | Value | Meaning |
| --- | --- | --- | --- |
| `max_updates_per_session` | `packages/<id>/package.json` | 5 | System limit. `AG.prepare` refuses a larger selection. |
| `session_cap` | `docs/ops/scheduled-tasks/<id>.json` (`session.session_cap`) | 3 | Per-run analysis limit of the Scheduled Task. |

Neither file is changed. `adp.limits.effective_session_cap(system_max, session_cap=None)` returns
`(effective, source)`: the session cap with source `SCHEDULED_SESSION_CAP` when one is given, otherwise the system
max with source `SYSTEM_MAX`. A session cap that is not an integer >= 1 (booleans and strings included) or is above the
system max raises `ValueError`. It is never clamped silently.

- `plan` and `analyze-prepare` accept `--session-cap N`. The scheduled process passes the definition value, for
  example `analyze-prepare --latest-stable 3 --session-cap 3` on the manual path. The scheduled path does not use
  `--latest-stable` (see Target integrity below).
- `analyze-prepare` with `--session-cap` exits 2 before collecting anything when the number of `--select` values
  exceeds the effective cap. `--latest-stable N` is an upper bound only and is not pre-checked: `agentic.prepare`
  checks the chosen set after collection and exits 2 when it is larger than the effective cap. No `analysis-input`
  is written in either case. Without `--session-cap` the system max applies.
- The cap rejects, it never truncates. For example `--latest-stable 3 --session-cap 1` with 3 stable candidates
  exits 2 (there is no silent clamp to 1). Lower `--latest-stable` or use `--select` to choose the set.
  A `--latest-stable` value larger than the cap exits 2 only if more candidates than the cap are actually chosen.
- `plan-summary.json` keeps every existing key. `session_cap` stays the system max and is a legacy alias of
  `system_max_updates_per_session`. Additive keys: `system_max_updates_per_session`, `session_cap_requested`,
  `effective_session_cap`, `effective_session_cap_source`, `to_process_over_effective_cap`.
- `plan.json` records `limits.effective_session_cap` (additive, optional). `plan` itself does not truncate
  `to_process`: it lists every NEW/CONTENT_UPDATE candidate, and `to_process_over_effective_cap` tells how many
  exceed the cap. The cap is applied at selection (`analyze-prepare`).
- `analyze-prepare --session-cap` also passes the effective cap to `agentic.prepare`, which checks the chosen set
  (not only the requested count). Repeated `--select` values count once.
- Scheduled path (A). `plan` and `analyze-prepare` accept `--scheduled-definition docs/ops/scheduled-tasks/<package>.json`.
  The code then reads `session.session_cap` from that file (`limits.cap_from_definition`). A missing or unreadable file, a
  definition of another package, a missing, non-integer, boolean, below 1 or above-system-max value exits 2. There is no
  fallback to the system max. A `--session-cap` that differs from the definition value exits 2. Without
  `--scheduled-definition` the run is a manual run: `--session-cap` if given, otherwise the system max (5), as before.
  `run-prompt.md` and the scheduled-tasks README now pass the flag on `plan`, `run-state-decide` and `analyze-prepare` (OPS Hotfix),
  so the cap of 3 is code-enforced on the scheduled path.
- Run set (A). With a session cap, `plan.json` still lists every candidate (`counts.to_process`) and adds
  `limits.effective_session_cap`, `limits.effective_session_cap_source`, `limits.this_run` (at most the cap, newest stable
  release first) and `limits.carried_over` (the other NEW/CONTENT_UPDATE ids, left for a later run). `analyze-prepare` writes
  the chosen set as `this_run` and the unchosen ones as `carried_over`. `plan-summary.json` repeats both lists.
- Independent check (D). `plan.verify_plan` and `run-state-decide` recompute the limits from the candidates: cap an integer
  between 1 and the system max, `this_run` within the cap and made of NEW/CONTENT_UPDATE ids, every such id in `this_run` or
  `carried_over`, no duplicates. `run-state-decide --scheduled-definition` also requires the plan cap to equal the
  definition cap with source `SCHEDULED_SESSION_CAP` and an explicit `this_run`, and exits 2 (`PLAN_LIMITS_INVALID`) on a
  missing, altered or inconsistent value, so no decision file is written. `this_run` candidates are the only ones decided
  for analysis; carried-over ones become `SKIP_NOT_PLANNED` (`CARRIED_OVER_SESSION_CAP`). ANALYZE and RESUME items share
  the same cap, so a resumed item uses one of the run's slots. More analysis bundles than the cap exits 2
  (`SESSION_CAP_EXCEEDED`). Limits of this check: it reads the plan and bundle hashes, not the number of agent runs
  that actually happen later, and a plan without `limits.this_run` under no expected cap (manual run) is not checked.
- `analyze-prepare` writes `plan.json` `limits.effective_session_cap` for the chosen set; `run-state-decide` reads it.
- Target integrity (OPS-004.4). `--latest-stable` picks only stable releases, so it could differ from the ids that
  `run-state-decide` approved (non-stable ids in `this_run`, or a newer stable release that appears after the plan).
  On the scheduled path `analyze-prepare` therefore requires `--run-decision <run-decision.json>` together with
  `--scheduled-definition` and rejects `--latest-stable` (exit 2). `RUNS.validate_decision` checks the decision
  (schema, package, outcome AI_ANALYSIS_NEEDED, unique ids, `analyze_or_resume` equal to the items that need AI,
  cap equal to the definition cap, at most cap ids, ANALYZE and RESUME disjoint, content hashes). Without `--select`
  the targets are the ANALYZE ids; `--select` must name ids of `analyze_or_resume` (RESUME ids included). `agentic.prepare`
  receives the approved content hashes and raises before writing any bundle when a target is no longer a
  NEW/CONTENT_UPDATE candidate or its content hash changed. No other candidate is substituted. `run-state-decide`
  also records `plan_sha256` and rejects duplicate candidate ids (`DUPLICATE_CANDIDATE`).
  `run-targets-verify --decision --plan --scheduled-definition --analyze-dir [--resume-root]` runs before any role
  starts: exit 0 ok, 1 on an extra or missing bundle, a different content hash, a decision of another plan or more
  targets than the cap, 2 on an invalid decision or unreadable input. The manual path is unchanged.
- `IdentityError` from the local published-state load stops `run`, `plan`, `analyze-prepare` and the other agentic
  commands with exit 2 and the reason code on stderr, as the remote path does with `IDENTITY_AMBIGUOUS`.

Metadata-only record plus a later analyzed record on one `canonical_key`. `pub_keys` then holds two published
update_ids for that key (compared with owner and repository names case-insensitive, tag case-sensitive). A tag candidate
with a different update_id stays PENDING `AMBIGUOUS_IDENTITY` on every run. Nothing is analyzed, promoted or published
automatically, and existing update_ids and approved content are not changed. No retire, withdraw or supersede mechanism
exists for a Metadata-only record (`supersedes_content_sha256` chains versions of one update_id only), so there is no
supported way to resolve the pair and none is documented. The PENDING entry does not create work (`to_process` stays 0 and
the outcome is not UPDATES) and persists until a content lifecycle feature exists. That feature is out of scope here.

An unreadable Metadata-only record (for example an `official_source.url` that is not a release tag or commit URL) stops the
whole load with `AMBIGUOUS_IDENTITY` (exit 2). This is kept on purpose. The record's identity is unknown, so skipping it
would let the matching Release look unpublished and be classified NEW. Scoping the stop to one candidate cannot be done
safely without knowing which candidate the record belongs to. A published record whose own `canonical_key` disagrees
with its `official_source.url` (tag URL form) is rejected the same way.

Residual risks (not fixed here):

- The cap is enforced on the scheduled path only through `--scheduled-definition`, which `run-prompt.md` now passes. A run
  that omits the flag is a manual run, held only to the system max (5). A manual run can always choose the manual path.
- `IDENTITY_EVIDENCE_FETCH_FAILED` is chosen when a REQUIRED source is not OK or a source that supplied the
  candidate is not OK. Optional sources that failed do not count.
- A release candidate whose tag is absent from the collected tags (for example beyond `--max-pages`) has no commit
  evidence and stays PENDING `IDENTITY_EVIDENCE_UNDETERMINABLE` on every run. It is never NEW. This was not checked
  against a real run (no network use in this work); raise `--max-pages` or review the PENDING entry.

## Aggregation contract (OPS-005)

`adp.aggregation.build_aggregation(collection, plan)` writes the additive key `aggregation` (and `aggregation_check`,
`OK` or a list of error codes) to `plan-summary.json`. Plan decisions, their order and `counts` are unchanged.

Both axes cover the same population: all collected candidates. They are two views of that population and are never
added together.

| Axis | Classes | Population | Exclusivity | Sum check |
| --- | --- | --- | --- | --- |
| `by_kind` | release, tag, file | all candidates | each candidate in one class, no duplicate `update_id`, no unknown class | classes sum to the population |
| `by_decision` | NEW, CONTENT_UPDATE, UNCHANGED, PENDING, EXCLUDED | all candidates | same | classes sum to the population and equal `plan.counts` |

Also reported: a `cross` table (kind x decision), `reason_codes` of EXCLUDED and PENDING (sums to excluded plus
pending), and `to_process` = NEW + CONTENT_UPDATE.

`verify_aggregation(agg, plan)` recomputes from the numbers (duplicate `update_id` is recomputed from
`plan.candidates`; the stored `exclusive` flag is informational only) and returns `(code, detail)` pairs:
`AGG_POPULATION_MISMATCH`, `AGG_NOT_EXCLUSIVE`, `AGG_SUM_MISMATCH`, `AGG_COUNTS_DISAGREE_WITH_PLAN`,
`AGG_CROSS_MISMATCH`.

### NOT_VERIFIABLE

Comparison with the Day 1 `plan.json` is NOT_VERIFIABLE: that file is unavailable, so no figure from it is asserted
here or in tests. Verification uses synthetic fixtures only.

## Target repository check (OPS-002)

`scheduled-check` reads the fetch URL (`git remote get-url origin`) and every push URL (`git remote get-url --push --all
origin`) itself, with `url.<base>.insteadOf` and `pushInsteadOf` already applied, and requires each one to be the tracker
repository. Without a configured pushurl git pushes to the fetch URL, which is then the one checked. One foreign push URL
among several fails. `--origin-url` is only an assertion that must equal the real fetch URL. An unreadable origin or push
URL, several fetch URLs, or a `--repo-dir` that is not a git work tree is a failure, never a pass. Messages never print the
URLs. A pass proves the configuration of the checked clone only, not the credentials or the remote server. Unit tests use
throwaway repositories. In an environment whose origin is an internal gateway URL the check reports `FAILED_REPO_MISMATCH`
by design.

## Trust boundary and read-only policy (WP-OPS-05.3)

The trust model, the gateway isolation profile, the Read Gate, the Write Gate and the Trust Provenance manifest are described in
[`trust-boundary.md`](trust-boundary.md). Contract points that the scheduled documents (`run-prompt.md`, `aidlc.json`,
`kiro.json`, `README.md`) now share:

- Under `DELIVERY_MODE: DRY_RUN` and under any provisional or unattested gateway path, `READ_ONLY_POLICY` applies: no Git
  push, no GitHub API POST, PUT, PATCH or DELETE, no Issue, Pull Request, comment or review creation or update, no branch
  creation or deletion, no workflow change or dispatch, no GitHub Integration direct operation, and none of these by a
  sub-agent.
- It is a policy, not a platform permission. `READ_ONLY_PERMISSION` cannot be guaranteed because the GitHub App has read and
  write permission. Application code enforces the policy only on `adp.cli` paths (`GhApiClient` accepts GET only through
  `adapters.read_only_runner`, `GhApiRemote` refuses writes without a passed Write Gate). Nothing outside `adp.cli`
  (an agent using `gh`, `git` or the GitHub Integration directly) is stopped by code.
- Post-run GET checks only detect observable changes. They are not proof that no remote write happened.
- A failure never opens, creates or updates an Issue, comment or review. `adp.oplog.render_failure_issue` only renders the
  failure report (the name is kept for compatibility). The report goes into `<WORK>/failure-report.md`, the run log and the
  final report. A human may open an Issue by hand.
- `trust.check_contract_documents` checks these rules on the real documents and is covered by
  `tests/adp/test_adp_ops053_contract.py`.
