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
