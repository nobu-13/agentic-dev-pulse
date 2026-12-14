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
  example `analyze-prepare --latest-stable 3 --session-cap 3`.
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
- `plan.json` `limits.effective_session_cap` is informational evidence. No later stage reads or enforces it.
- `IdentityError` from the local published-state load stops `run`, `plan`, `analyze-prepare` and the other agentic
  commands with exit 2 and the reason code on stderr, as the remote path does with `IDENTITY_AMBIGUOUS`.

Manual procedure: Metadata-only record plus later analyzed record on one `canonical_key` (human decision, no
automation). When a release has a Metadata-only record and a later analyzed record is approved for the same
`canonical_key`, `pub_keys` holds two published update_ids for that key. A tag candidate with a different update_id
then stays PENDING `AMBIGUOUS_IDENTITY` on every run. This is fail-closed and nothing is published wrongly. To
resolve it, a human reviews the pair, decides which record is authoritative, and retires or supersedes the other
Metadata-only record through the normal reviewed change process (a committed edit to the records, not a tool
action). Until then the PENDING entry is expected and can be ignored after the review is complete. No code
resolves this automatically.

Residual risks (not fixed here):

- The cap is opt-in. A Scheduled Task run that omits `--session-cap` is held only to the system max (5, not 3).
  The task definitions and `run-prompt.md` are out of scope for this work package, so the Scheduled Task prompt must
  pass `--session-cap` (value of `session.session_cap`) until they are updated.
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
