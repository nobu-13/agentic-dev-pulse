# Backfill readiness: evaluation criteria and the Metadata-only contract (WP1, WP2)

Labels: VERIFIED, REPORTED, INFERENCE, UNKNOWN, NOT_EXECUTED, NOT_MEASURED. Nothing is published. `HUMAN_APPROVED` is not set. The Quality Gate and the Publication Gate for analyzed records are unchanged.

## 1. Two operating modes, two sets of priorities (WP1)

### 1.1 Initial Historical Backfill

Priorities, highest first:

1. Coverage and completeness of the target versions.
2. Factual accuracy.
3. Usefulness of the technical analysis.
4. Evidence quality.
5. Semantic consistency between ja and en.

Initial run time, credits and the number of human reviews are recorded for every run. They are not a NO-GO reason on their own. A run is judged NO-GO only through priorities 1 to 5 (or through a safety boundary). Recording these numbers is a requirement; whether they were measured is stated per run (NOT_MEASURED when absent).

### 1.2 Incremental Update (after official publication)

Priorities, highest first:

1. Accuracy.
2. Update detection rate.
3. Freshness.
4. Human operating effort.
5. Credits.
6. Run time.

Operating rules (design requirements, NOT_EXECUTED here):

- `NO_UPDATES` means no AI analysis runs at all.
- A published version whose input is unchanged is not analyzed again (existing duplicate-analysis key: version + commit + input hash).
- A version that already has an open delivery PR is not opened twice (existing `dedupe.open_pr` rule).
- Only new or changed versions are processed.
- A run that fails can be stopped and resumed (existing backfill state machine: PENDING, IN_PROGRESS, PREPARED, DONE, FAILED, SKIPPED).
- The criteria are evaluated from 14 days of measured operation after official publication. Until then every Incremental Update figure is NOT_MEASURED (INFERENCE: no measurement exists before publication).

## 2. Release classification (WP2)

Implemented in `src/adp/metadata_only.py` (`release_class`). The mapping is from inventory snapshot facts only; the inventory classification strings are unchanged (VERIFIED by `tests/adp/test_adp_tag_only.py`).

| Class | Meaning | Inventory source |
|---|---|---|
| FORMAL_RELEASE | A published, non-draft, non-prerelease GitHub Release exists | `FORMAL_RELEASE` |
| TAG_ONLY | A tag exists and no GitHub Release exists | `TAG_ONLY_FORMAL_CANDIDATE`, `TAG_ONLY_UNKNOWN` |
| PRERELEASE | Release marked prerelease, or a prerelease-suffixed tag | `PRERELEASE` |
| DRAFT | A draft Release | `DRAFT` |
| UNKNOWN | Anything not recognized | any other value |

Tag-only rules:

- It must not look like a formal Release. The record states `github_release_exists: false`, and a record that claims a Release for a TAG_ONLY version or a Release-metadata date is rejected (`TAG_ONLY_RELEASE_CLAIMED`, `TAG_ONLY_RELEASE_DATE`).
- No GitHub Release exists even when a CHANGELOG entry corroborates the version. CHANGELOG corroboration is a separate fact and does not change the class.
- An unknown date stays unknown. `published_date` is `{state: UNKNOWN, value: null, source: UNKNOWN}`; a value with state UNKNOWN is rejected (`DATE_GUESSED`). The builder copies a date only from Release metadata, never from a CHANGELOG heading.

## 3. Metadata-only record kind (WP2)

A separate contract, not a variant of the analyzed record. Schema: `schemas/metadata-only-record.schema.json` (`additionalProperties: false`). Code: `src/adp/metadata_only.py`.

Fields: `version`, `release_classification`, `github_release_exists`, `published_date` (CONFIRMED with value and source, or explicit UNKNOWN), `commit_sha`, `official_source` (source_id, https url), `analysis_state` (always `NOT_ANALYZED`), `reason_not_analyzable` (code, detail), `review_status`, `content_sha256` (publication hash).

It generates no changes, summary, technical analysis or AWS impact. Two independent defences:

1. The schema forbids unknown fields.
2. `validate_record` rejects, at any nesting depth, any key from a deny list of analysis fields (`summary`, `changes`, `claims`, `aws_impact`, `quick_summary`, and others) with `ANALYSIS_CONTENT_PRESENT`, and rejects `analysis_state` values other than NOT_ANALYZED (`TREATED_AS_ANALYZED`).

The only text shown for it is fixed, non-AI wording in ja and en (`FIXED_TEXT`, plus `TAG_ONLY_TEXT` for tag-only). It never describes the contents of the version.

The record is never accepted by the analyzed-record paths: `record.validate_record` rejects its `schema_version` (VERIFIED by test). `gate.run_gate` and `publish_check.check_published` are not edited.

Backfill: `backfill.metadata_candidate` now also writes `record_kind`, `release_classification`, `analysis_state: NOT_ANALYZED`, `github_release_exists` and `reason_not_analyzable`. `publishable` stays false and `human_approval` stays NOT_GRANTED. Metadata-only items complete without any AI analysis (existing behavior, VERIFIED by existing backfill tests).

## 4. Gate and Publication rules for Metadata-only (separate functions)

`gate_check(rec, registry)`: contract valid; source known, `ELIGIBLE`, `publication_permission` GRANTED; official URL is https and on an official host (`github.com`), without credentials; a reason is present (schema).

`publication_check(rec, human_review, registry)`: all gate conditions, plus `review_status` PUBLISHED, an APPROVED `human_review` marker with reviewer and time, and `reviewed_content_sha256` equal to the record's publication hash. Any edit after review changes the hash and fails with `STALE_REVIEW`; an edit without a new hash fails with `CONTENT_HASH`.

Not done: wiring `publication_check` into `publish-check` on a real data directory. Real publication is not authorized, and `check_published` still rejects such a record by its record schema (fail closed). Wiring needs its own task and human decision (NOT_EXECUTED).

## 5. UI (minimal)

Existing design system and components only; no AI-DLC-specific branch (VERIFIED: markers depend on `record_kind` and `release_classification`, not on a package).

- `site/src/lib/release.ts`: `releaseMarkers`.
- `Badges.astro`: a Tag-only badge (`data-badge="tag-only"`, "Tag-only (no GitHub Release)") and a Metadata-only badge (`data-badge="metadata-only"`), next to the existing analysis-state badge (NOT_ANALYZED, "Not analyzed").
- `UpdateCard.astro`, `DetailPage.astro`: pass the two fields.
- `PackageDetailPage.astro` Release Timeline: each entry carries the markers and shows "Unknown" for a missing date.
- `validate.ts`: rejects invalid `record_kind` or `release_classification` values at load.
- Fields are optional, so existing data renders unchanged.

## 6. Verification

- `python3 -m pytest -q`: see the commit log and the result recorded in the task state (VERIFIED at commit time).
- `tests/adp/test_adp_metadata_only.py`: contract, analysis-field rejection, unknown date, tag-only, gate and publication rules, site shape, backfill candidate.
- `tests/adp/test_adp_tag_only.py`: tag-only classification from a snapshot, inventory strings unchanged, analyzed gates still BLOCK and locked.
- `site/tests/metadata-only.test.ts`: markers, loader, rendered timeline, card and detail pages (ja and en).
- `npm test`, `npm run build`, `npx astro check` (VERIFIED: 312 tests passed, build and check clean).

## 7. Open decisions for a human

- Whether Metadata-only entries are published at all, and the wording of the fixed text.
- Whether a dated CHANGELOG entry is enough to treat the ten tag-only versions as candidates for analysis (see `dual-agent-optimization/publication-targets.md`).
- Whether and when to wire `publication_check` into `publish-check`.
