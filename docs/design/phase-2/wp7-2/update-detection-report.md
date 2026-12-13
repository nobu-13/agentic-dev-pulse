# Update Detection Across RSS, Atom, HTML and GitHub (WP7.2 completion, Track C)

Status labels: VERIFIED (test or source), INFERENCE, UNKNOWN, NOT_EXECUTED. All data is synthetic. No real source, network or model was used.

## 1. Problem

Before this change a merged record had one content hash: the hash of the first member that has a body (`kiro_dedupe._make_record`, in practice the Atom entry). `kiro_dryrun._step11` compared that hash with `st["analysed"]` and nothing else. A substantive change that only the RSS summary or only the HTML body showed left the hash unchanged, so the run reported `NO_UPDATES` and the stored analysis was reused. The WP7.1 test `test_03_html_update_is_seen_by_the_manifest_and_reanalysed_when_all_copies_change` recorded this as a KNOWN LIMIT. (VERIFIED: source and test before the change)

## 2. Design

New module `src/adp/kiro_update_detect.py` (schema id `adp-kiro-observation/v1`). It is called from `kiro_dryrun._step11` through `_detect_updates`.

For every record, `observe` stores:

- per member source (`<source_id>|<kind>`): the normalized content hash (title plus markup free text, `Entry.content_sha256`), the analytic metadata (version, date, product, products, labels, url, anchor) with its hash, and the hash of the non analytic metadata (guid);
- record level analytic extras: the availability product of the fixtures and the digest of the approved scope entries of the member sources (Evidence Scope);
- the release status evidence (status, code, basis without `confirmed_at`) and its hash;
- the analysis input hash: the exact `(source_id, locator, text)` list that `build_input` receives, plus the availability product;
- the list of conflicting member pairs.

An observation holds hashes and short metadata only, never source text. (VERIFIED: `test_observation_holds_hashes_not_source_text`)

`revision_hash(observation)` covers everything that can change the analysis and nothing that cannot. It replaces the body hash as the record content hash of the run: plan candidates, gate records (`content_sha256`, `supersedes_content_sha256`), `st["analysed"]`, `st["seen"]` and the analysis store index all use it. The body hash stays visible in `source_metadata.kiro_body_sha256`. The inventory (`kiro_division`) still uses the body hash; it is not a change decision input. (VERIFIED: source)

Decision per record: `NEW` without an analysed hash, `UNCHANGED` when the analysed hash equals the revision hash, `CONTENT_UPDATE` otherwise. `detect(previous observation, current observation)` names the change classes and an action.

| Class | Detected when | Action |
|---|---|---|
| CONTENT_CHANGED | a member's normalized content hash changed (any source, not only Atom) | REANALYZE |
| METADATA_CHANGED_ANALYTIC | a member's version, date, product, products, labels, url or anchor changed; or the availability product or Evidence Scope digest changed | REANALYZE |
| METADATA_CHANGED_NONANALYTIC | the guid changed; at page level ETag or Last-Modified changed with equal bytes (step 8 `VALIDATORS_CHANGED_CONTENT_SAME`) | none |
| SOURCE_ADDED / SOURCE_REMOVED | the member source set of the record changed | REANALYZE |
| EVIDENCE_CHANGED | the release status evidence changed (status, code or basis) | REANALYZE |
| SOURCES_CONFLICT | two member texts differ and each carries a version, region or performance figure the other lacks | REVIEW |
| UNDECIDABLE | the analysis input hash changed and no class above explains it | REVIEW |
| FETCH_FAILED | run level: a collection step stopped on HTTP, transport, timeout or parse failure | run stops, nothing compared |
| INCOMPLETE_COLLECTION | run level: a budget or page limit ended the read before it was exhaustive | run stops, nothing compared |
| BASELINE_RECORDED | no previous observation (first run, or a legacy state) | none |

REVIEW stops the run at step 11 with `UPDATE_REVIEW_REQUIRED` before the Agents run (0 Agent A/B runs, no preview, the committed state and observations stay as they were). The pipeline never picks one of two contradicting sources as correct. (VERIFIED: `test_contradicting_bodies_go_to_review_and_no_source_is_chosen`, `test_contradiction_on_a_first_run_is_review_too`)

Metadata principle: fetched time, ETag, Last-Modified and guid never trigger reanalysis. Version, availability product, product classification, published date, Evidence Scope and release status evidence trigger reevaluation. A changed analysis input without an identified cause is REVIEW. (VERIFIED: parametrized tests in `tests/adp/test_adp_wp72_update_detect.py`)

FETCH_FAILED and INCOMPLETE_COLLECTION come from `stop_class(step, code, state_status)` and are reported in the evidence as `update_detection.run_class`. Such a run stops before step 11, so a failed fetch can never be read as SOURCE_REMOVED. Records absent from the current run are listed in `update_detection.removed_records` and are not deleted. (VERIFIED: `test_a_fetch_failure_is_never_read_as_source_removed`, `test_stop_class`)

### Idempotency and Agent runs

- No update: every decision is `UNCHANGED`, `update_outcome` is `NO_UPDATES`, and the stub Agents A and B run 0 times (counted with a monkeypatched `stub_agent`). (VERIFIED: `test_rss_only_change_rerun_is_idempotent_with_zero_agent_runs`, `test_validator_only_change_is_nonanalytic_and_runs_no_agent`)
- Rerun after an update: the second run is `NO_UPDATES` and `st["analysed"]` is unchanged. (VERIFIED: same test)
- Observations are committed only by a COMPLETE run (`_commit`), like `seen` and `analysed`.

### Legacy state

A state written before this change has an analysed body hash and no observation. When the analysed hash equals the record's body hash the record is `UNCHANGED`, gets `BASELINE_RECORDED`, and the revision hash replaces the body hash at commit (analysed and store index). Nothing else is migrated. A change that only RSS or HTML showed between the legacy run and the first run with this code is not detectable (INFERENCE: there is no per source hash to compare with). After the baseline, an RSS only change is detected. (VERIFIED: `test_legacy_state_without_observations_records_a_baseline_and_is_not_reanalysed`)

## 3. Stub integration fix needed for reanalysis

An update present in two copies (RSS and Atom) stopped at step 13 with `QUOTE_DUPLICATED`: `kiro_analysis.integrate` kept one anchor per (source, quote), so one verbatim sentence from two copies became two anchors. With Track C an RSS only change is reanalysed, so the same failure would have hit every such record. `integrate` now keeps one anchor per normalized quote; the first anchor's source contains the quote, so the citation stays verbatim. No passing analysis changed (all 3519 earlier tests still pass). (VERIFIED: full suite)

## 4. Changed test expectations (no test deleted or skipped)

| Test | Before | After | Reason |
|---|---|---|---|
| `test_adp_wp72_e2e.py::test_03_html_update_is_seen_by_the_manifest_and_reanalysed_when_all_copies_change` | HTML only change: `NO_UPDATES`, all decisions `UNCHANGED` (KNOWN LIMIT) | `UPDATES_FOUND`, one `CONTENT_UPDATE`, class `CONTENT_CHANGED` from `syn-page-c|html`; the run with all copies changed is still analysed | Track C requirement: an HTML only body change is not NO_UPDATES |
| `test_adp_wp72_e2e.py::test_03b_update_in_two_of_three_copies_stops_safely_in_integration` | RSS plus Atom change: `REFUSED` at step 13 `ANALYSIS_INVALID` (QUOTE_DUPLICATED) | `COMPLETED`, `UPDATES_FOUND`, one `CONTENT_UPDATE` from `syn-feed-a|rss` and `syn-feed-b|atom`, final anchors have no duplicate quote | the stub integration fix of section 3; test name kept for traceability |
| `test_adp_extensibility.py::ALLOWED_KIRO` | no entry for `kiro_update_detect.py` | entry added | the new module carries the Kiro name; additive allow list entry, same as Track E |

## 5. Verification

- New tests: `tests/adp/test_adp_wp72_update_detect.py` (32 tests): RSS only, HTML only, rerun idempotency, conflict on later and first run, short summary is not a conflict, validator only change, six analytic and content member changes, guid change, availability product, Evidence Scope, evidence change, source added and removed, undecidable input, baseline, run level classes, fetch failure, legacy migration, step 8 page report.
- Ad hoc mutation check (not added to the registered harness file, which is append-only evidence): 13 mutations over `kiro_update_detect.py`, `kiro_dryrun.py` and `kiro_revision_compat.py`, 13 killed. Mutations for Track C: revision hash replaced by the body hash, conflict test disabled, undecidable test disabled, evidence comparison disabled, analytic metadata comparison disabled, revision hash using non analytic metadata, REVIEW stop disabled.
- Full Python suite and counts: see the FEAT-004 findings and the commit message.

## 6. Limits

- The conflict test is a heuristic (INFERENCE). It compares versions, regions and performance figures only. Contradictions in prose (negation, different wording of the same fact) are not detected (UNKNOWN). A summary that says less than the body is not a conflict by design.
- An analytic change of a member that has no text change (for example a label added only in RSS) causes reanalysis even when the analysis would not change. This favours reevaluation over a missed change (INFERENCE).
- GitHub records are covered through the same observation (their member kind is `github`; file evidence folds into the text, see github-e2e-report.md). Real GitHub data is NOT_EXECUTED.
- Real RSS, Atom and HTML sources are NOT_EXECUTED (H-1 UNAPPROVED).
