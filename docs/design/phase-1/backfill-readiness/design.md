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

## 8. WP3: remaining analysis-quality issues (FEAT-003)

Problem (REPORTED by the previous pilot): v2.12.0 had 9 of 68 FACT claims that reproduced more than 200 consecutive source characters. The 200 character figure is a project standard, not a legal safe standard.

Changes. All are non-blocking review signals; no existing gate, validator rule or quote cap was weakened, and the Dual-Agent architecture and Integration findings are unchanged.

| Issue | Change | Where |
|---|---|---|
| Long verbatim runs | Instructions require own-wording explanations and commit-pinned reference links, and forbid omitting an important change for lack of quote budget. The existing flag `VERBATIM_RUN_OVER_QUOTE_LIMIT` and the 200 and 1,500 character caps stay. | `docs/ops/agentic-analysis-instructions.md` item 10 |
| Range counted as analysis | `reference_correspondence` checks, for each unit credited only by a reference range, whether a claim citing the range shares a number, version, code token, identifier or two content words with the unit. `correspondence_flags` raises `REFERENCE_UNIT_WITHOUT_CLAIM` (HIGH units named first). `semantic_coverage` returns cited units minus units without a matching claim. | `src/adp/coverage.py` |
| Unanalyzed important changes | `coverage_report` gains `review_first` (HIGH not analyzed, HIGH unmapped, HIGH minor). Existing `IMPORTANT_UNIT_*` flags are unchanged. | `src/adp/coverage.py` |
| MINOR without a reason | `minor_reason_flags` raises `MINOR_REASON_WEAK` for a generic, under 15 character or ja equals en reason. The validator already requires a reason. | `src/adp/coverage.py` |
| ja/en meaning agreement | `semantic_parity_flags` compares versions, numbers, code or command tokens (placeholders normalized), exit codes and exception markers between ja and en. Negations, conditions, hedging and FACT/INFERENCE/UNKNOWN cues stay with `parity_flags`. It compares tokens, not length or similarity, so it does not optimize the 73.0 percent proxy. | `src/adp/quality.py`, `coverage.semantic_parity_warnings` |

Surfacing. The new flags show as warnings in `agent-check` (`src/adp/workspace.py`). They are deliberately not added to `agentic.quality_flags`: that function is re-run over committed evidence, and adding flags would change the recorded results and hashes of past evidence, which must stay byte-identical (VERIFIED: doing so failed three existing evidence tests, so it was not done). Adding them to the recorded quality flags is an open decision for a later feature (NOT_EXECUTED).

Limits (INFERENCE). Correspondence is lexical; a claim can match words and still be wrong, and a paraphrase with different vocabulary can be flagged. The checks reduce apparent coverage inflation. They do not prove that a claim is true or that ja and en mean the same. Measured effect on a real run: NOT_MEASURED.

Tests: `tests/adp/test_adp_analysis_quality_wp3.py` (14 tests). `python3 -m pytest -q` passes (VERIFIED, see the task state).

## 9. Historical Inventory refresh (FEAT-003)

Command (VERIFIED, run from the repository root): `PYTHONPATH=src python3 -m adp.cli inventory --repo awslabs/aidlc-workflows --out-dir /projects/sandbox/adp-backfill-work/inventory`. Official source `awslabs/aidlc-workflows` only, existing terms and scope unchanged. Release Notes bodies are not read (`release_notes_body_used: false`, the Releases `body` field is never requested into the snapshot). Prereleases and drafts are excluded from the scope; the scope is all formal Releases, formal tag-only candidates (explicit class `TAG_ONLY_FORMAL_CANDIDATE`) and Metadata-only.

Why the work dir. `/tmp` is cleared between commands in this sandbox, so the full snapshot is kept in `/projects/sandbox/adp-backfill-work/` (outside the git repository). Later features reuse it. Raw snapshot is not committed.

Result (VERIFIED, snapshot status COMPLETE: every page of Releases and Tags read, no page cap hit, no failed request, `problems` empty):

| Item | Count |
|---|---|
| Total distinct versions | 110 (100 Releases listed, 110 tags listed) |
| Formal Releases | 24 |
| Tag-only (formal candidate) | 10 (0 tag-only UNKNOWN) |
| Analyzable (formal or tag-only with a CHANGELOG section) | 27 |
| Metadata-only | 7 (v0.1.0 to v0.1.6, no usable CHANGELOG section) |
| Prerelease (excluded) | 76 |
| Draft | 0 (lower bound, the run was unauthenticated: NOT_MEASURED beyond that) |
| Unretrievable | 0 (no version lacked a tag or commit; no fetch failure was treated as nonexistence) |

The candidate set (34 = 24 + 10) and the analyzable and Metadata-only split (27 and 7) equal the previous pilot. Latest formal version v2.12.0 (a278ff752ef0). Dates exist only for versions with a Release; tag-only dates are UNKNOWN.

Recorded: snapshot SHA-256 `4bb07d976a7f1cc4528866f8fbf90075d6294684a93aba0b76eac6341a4b283b`, fetched at `2026-12-11T00:18:42Z` (sandbox system clock, REPORTED as given). Minimal summary without source bodies: `docs/evidence/phase-1/backfill-readiness/inventory/inventory-summary.json` (counts, hash, timestamp, per-candidate version, class, commit, date, CHANGELOG state, analyzable flag).

## 10. WP6: instruction revisions during the backfill and the same-instructions rule

The human instruction requires every analysis to use the final instructions. `docs/ops/agentic-analysis-instructions.md` changed three times after the baseline `8fe8137` (`git log -p 8fe8137..HEAD -- docs/ops/agentic-analysis-instructions.md`, VERIFIED):

| sha256 prefix | commit | diff summary |
|---|---|---|
| `665828375454` | `8fe8137` | baseline |
| `43f0d17ef407` | `981d5f5` | Adds section M rules 10 to 13 (own-wording explanations and commit-pinned reference links, reference range is not semantic coverage, MINOR needs a concrete reason, ja/en agree in meaning) and a note that the new flags are non-blocking. |
| `95de5d2281ba` | `5c47282` | Rule 9 only: tells the agent that `agent-check` prints `VERBATIM_RUN_OVER_QUOTE_LIMIT` warnings and to rewrite those claims until none remain. |
| `e77c86c9da5e` | `d42393c` | Rule 5 of the agent rules only: scheme strings such as `http://` inside code spans count as URLs and are rejected, so describe a scheme in words. |

Tooling. `scripts/backfill_batch.py` now records the instruction sha256 of every role workspace (A, B, Integration, revisions) in the batch manifest (`instructions.roles`, full sha256) and in `PROGRESS.md` (work copy and `docs/evidence/phase-1/backfill-readiness/backfill/PROGRESS.md`, 12 character prefixes). `prepare` rebuilds the A and B workspaces of a version when their instructions are stale, only if neither workspace has output, no run is registered and no revision request exists. The old root stays next to the new one as `workspace-stale-<sha12>`, the rebuild goes through `dual-workspace`, so `WORKSPACE.json` hashes and the workspace audit stay valid. A workspace that has output is never touched. `integrate` and `finish` refuse a version whose A, B and Integration workspaces hold different instructions, unless `--accept-instruction-mix` is given; the accepted mix is recorded in the manifest. Batch 2 (v2.11.2, v2.11.1, v2.11.0) had `95de5d2281ba` workspaces and no agent output, and was rebuilt with `e77c86c9da5e` before any agent ran.

Recorded use per version (VERIFIED from the workspace files):

| version | A | B | Integration | revision |
|---|---|---|---|---|
| v2.12.0 (WP4) | `43f0d17ef407` | `43f0d17ef407` | `43f0d17ef407` | Integration rev 1: `95de5d2281ba` |
| v2.11.5 | `95de5d2281ba` | `95de5d2281ba` | `95de5d2281ba` | none |
| v2.11.4 | `95de5d2281ba` | `95de5d2281ba` | `95de5d2281ba` | none |
| v2.11.3 | `95de5d2281ba` | `95de5d2281ba` | `e77c86c9da5e` (workspace built after `d42393c`) | in progress |

Do earlier DONE versions conform to the final instructions (INFERENCE)? Yes, with the limits below.

- Section M rules 10 to 13 (the quality rules) exist from `43f0d17ef407` on, so all DONE versions were written under them. The two later edits add a hint about what `agent-check` prints (rule 9) and a hint about a URL rule that the validators already enforced (rule 5, `url_problems` in `dual-integration-prepare`). Neither changes what an analysis must contain.
- Mechanical check (VERIFIED, run with the current `agent-check`, which includes the URL rule): the final outputs of v2.12.0 (Integration revision 1), v2.11.5 and v2.11.4 report `ok: true`, no errors, no `VERBATIM_RUN_OVER_QUOTE_LIMIT` warning, only the non-blocking `SEMANTIC_PARITY` warning. Their A and B outputs also have `ok: true` with no URL error. The A, B and first Integration outputs of v2.12.0 do carry verbatim warnings, but they were superseded by the revision, which is what the rev 1 run under `95de5d2281ba` fixed.
- No DONE version is found non-conforming, so none needs re-analysis.
- Limit: this shows conformity to the checkable rules. Whether an agent would have written something different after reading the added hints is not measurable (NOT_MEASURED). v2.11.3 mixes A and B (`95de5d2281ba`) with an Integration run under `e77c86c9da5e`. By the same argument the mix is harmless, but `finish` refuses it until the orchestrator passes `--accept-instruction-mix`, which records it, or the version is re-analyzed.
