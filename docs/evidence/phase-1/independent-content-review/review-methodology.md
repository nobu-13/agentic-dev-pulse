# Review methodology

## 1. Reviewer and model (WP: execution conditions)

| Item | Value | Label |
|---|---|---|
| Lead reviewer | Kiro agent in a new Kiro Web session, Vibe mode (Autonomous OFF) | REPORTED (platform) |
| Lead reviewer model | Claude Opus 5.5 (selected by the human) | REPORTED (platform session context); the exact model build is UNKNOWN |
| Per-version reviewers | Kiro `general-task-execution` sub-agents started by the lead reviewer, one per batch | REPORTED |
| Sub-agent model | UNKNOWN (not reported by the platform) | UNKNOWN |
| Models of the analysis agents (A, B, Integration) | UNKNOWN (records say `model.name` UNKNOWN) | REPORTED |
| Model-level independence from the analysis agents | **NOT GUARANTEED.** Both the analysis and this review ran as Kiro agents; choosing Claude does not prove a different model or training lineage. | INFERENCE |
| Process independence | The reviewers read only the reviewer input files built from the record and the pinned CHANGELOG. They were told not to read earlier review packages, Quality Gate results, integration flags, `quality_flags`, agent outputs or any other AI review. No other AI review result was used. | REPORTED (instructions in `tooling/REVIEWER-INSTRUCTIONS.md.txt`); compliance by sub-agents is attested by them, not technically enforced |

## 2. Approved sources and request limits (WP1)

Only the three enabled sources of the formal Source Registry (`sources.json`) were used, inside their `use_scope`:

| Source | Endpoint | Fields kept | Requests |
|---|---|---|---|
| `aidlc-release-meta` | `GET repos/awslabs/aidlc-workflows/releases?per_page=100` pages 1-2 | tag_name, name, published_at, created_at, prerelease, draft, html_url (filtered by `--jq`; the body is never read or stored) | 4 (2 pages, read twice because the first scratch copy was lost) |
| `aidlc-tags` | `GET repos/awslabs/aidlc-workflows/tags?per_page=100` pages 1-2 | name, commit.sha | 4 (same reason) |
| `aidlc-git-files` | `GET repos/awslabs/aidlc-workflows/contents/CHANGELOG.md?ref=<pinned commit>` | decoded file, blob SHA | 34, in two runs of 17 (RUN-A: 17 formal releases; RUN-B: 10 Tag-only + 7 Metadata-only) |

Serial requests, at least 1 s apart, through the authenticated `gh` client, each run below the 30-request cap of the
registry. No 403/429 occurred. No Release Notes body, README, raw.githubusercontent.com or other file was used. The raw
API responses and CHANGELOG copies were kept in a scratch folder outside the repository and are not committed. Log:
`tooling/request-log.txt` (the first 4 metadata requests went to a scratch `/tmp` that did not persist and are not in the log).

Inventory completeness (VERIFIED): 100 releases (page 2 empty) and 110 tags (page 2 has 10). The 10 Tag-only versions
(v2.1.1 to v2.1.7, v2.2.0, v2.3.0, v2.6.18) have tags and no release in the full list.

## 3. Deterministic checks done by the reviewer (VERIFIED)

For each of the 34 candidates (script `tooling/integrity.py.txt`):
- the record file sha256 equals the review package; `content_sha256` equals the index Record Hash; the Review Digest
  recomputed with `adp.publish_check.review_digest` equals the index; `review_status` is REVIEW_REQUIRED; no
  `HUMAN_APPROVED` string in the record;
- the pinned commit equals the live tag commit; GitHub Release presence and `published_at` match the live metadata.

All 34: pass. No mismatch between the Human Review Package and the records, so no candidate was put on hold.

For the 27 analyzed candidates (script `tooling/evidence_check.py.txt`):
- the input manifest file sha256 equals the package; the re-fetched CHANGELOG blob SHA, raw file sha256 and the section
  sha256 (project convention `pinning.range_sha256`) equal the manifest; the section heading names the version and the
  next heading is another version;
- every evidence reference (664 in total; 657 CHANGELOG line references) cites lines that exist, lie inside the
  version's section, contain the excerpt, match `source_line_sha256`, and have a permalink pinned to the commit and line;
  no claim cites a missing ref; no FACT lacks evidence. The only non-line references are 7 `e2` TAG_META references in
  Tag-only records (v2.1.2, v2.1.4, v2.1.6, v2.1.7, v2.2.0, v2.3.0, v2.6.18).

All 27: pass. These checks prove that evidence exists and is pinned. They do not prove that it supports the claim; that
was judged claim by claim (section 4).

For the 7 Metadata-only candidates (script `tooling/metadata_only.py.txt`): version, commit, release, date, URL and
the not-analyzable reason were checked against the live sources, and the reviewer looked for the version's section in
the later pinned CHANGELOGs already fetched.

Additional reviewer checks: a ja/en comparison of code spans and numbers for all 1,147 claims plus QS, titles and
summaries (`tooling/jaen_tokens.py.txt`); a scan for AWS service names that the article uses but the section does not;
a scan for internal pipeline words in reader text; a date scan for Tag-only articles.

## 4. Claim-by-claim review (WP2 to WP7)

- One reviewer input file per analyzed version, built from the record and the pinned CHANGELOG section with line
  numbers (`tooling/build_inputs.py.txt`). The input files hold the full section text and are therefore **not committed**
  (project policy: no full reproduction).
- Every FACT (905), every INFERENCE and UNKNOWN (242), every Quick Summary item, the title and the summary, in ja and en,
  were checked against the section. Sampling was not used for the verdicts.
- FACT verdicts: SUPPORTED, PARTIALLY_SUPPORTED, UNSUPPORTED, CONTRADICTED, UNVERIFIABLE (definitions in the instructions).
  String match was not accepted as support.
- INFERENCE/UNKNOWN verdicts: OK, FACT_PRESENTED_AS_INFERENCE, INFERENCE_SHOULD_BE_FACT, OVERREACH, UNKNOWN_ACTUALLY_KNOWN, UNKNOWN_SPECULATIVE.
- Section mapping used for WP6 (from `site/src/components/DetailPage.astro`): Technical Analysis = specific_changes,
  use_cases, how_to_use, applicability, security_considerations; AWS Developer Impact = aws_developer_impact;
  Compatibility = compatibility, constraints, unknowns; Recommended Actions = how_to_use plus the Quick Summary
  `action_needed` flags; Evidence = evidence references.

Batches (state in `review-state.json`):

| Batch | Versions |
|---|---|
| B01 | v0.1.7, v0.1.8, v1.0.0, v1.0.1 |
| B02 | v2.1.1, v2.1.2, v2.1.3, v2.1.4 |
| B03 | v2.1.5, v2.1.6, v2.1.7 |
| B04 | v2.2.0, v2.3.0, v2.6.18 |
| B05 | v2.7.0, v2.8.0, v2.8.1, v2.8.2 |
| B06 | v2.9.0, v2.10.0 |
| B07 to B13 | v2.11.0, v2.11.1, v2.11.2, v2.11.3, v2.11.4, v2.11.5, v2.12.0 (one each; 60 to 126 claims) |
| M01 | v0.1.0 to v0.1.6 (Metadata-only, lead reviewer) |

A checkpoint with 25 candidates was committed and pushed before the large versions were started.

## 5. Lead-reviewer verification of the sub-agent results

- Every CRITICAL and HIGH finding was re-checked by the lead reviewer against the cited lines (v2.11.5-F01 against L52
  and L100; v2.12.0-F01 against L125 and L127; v2.1.4-F01 against L7, L9, L12). All three confirmed.
- 12 FACT claims graded SUPPORTED were drawn at random (seed 20261211) from all 27 versions and re-checked by the lead
  reviewer. 12 of 12 agreed; one (v2.11.1 `specific-changes-19`) carries an ambiguity that both the source and the
  article share ("a plugin dropped from 2.11.0"), which the ja text resolves as 「配置した」. That is noted here, not
  turned into a finding.
- The ja/en code-span check found exactly one strong divergence among all claims (v2.12.0 `compatibility-8`), which the
  per-version reviewer had already found independently.
- Calibration: v2.1.4 was changed from REVISION_REQUIRED to NOT_RECOMMENDED because F01 recommends a safety-guard bypass
  (`AIDLC_SKIP_ARTIFACT_GUARD=1`) that does not achieve the stated aim (rule: dangerous technical recommendation).
  The score was not changed.
- Score scale consistency across sub-agents is INFERENCE: the same instructions and deduction guide were used, and the
  totals were checked to equal the category sums, but different reviewers may weigh LOW findings differently by 1 to 2 points.

## 6. Rubric (WP9)

Analyzed: accuracy 30, evidence 25, coverage 15, usefulness 15, ja/en 10, readability 5.
Metadata-only: version/tag/commit 30, release class and date 25, official source 25, reason accuracy 15, display clarity 5.
Bands: 95-100 EXCELLENT, 90-94 PASS, 80-89 MINOR_REVISION_REQUIRED, 70-79 MAJOR_REVISION_REQUIRED, 69 or less FAIL.
Publication: NOT_RECOMMENDED for a serious factual error, evidence mismatch, wrong release class or dangerous advice;
REVISION_REQUIRED for any mandatory finding; otherwise RECOMMENDED.

## 7. What was not done (NOT_EXECUTED)

- No AI-DLC command was run; behavior is judged from the CHANGELOG wording only.
- Linked issues and PRs, Release Notes bodies, README and docs were not read (not approved as evidence).
- The site UI rendering of the articles was not inspected; the review is of the record content.
- No article, record, prompt, gate, registry or UI was changed. No re-analysis was run.

## 8. How to resume

1. Check `review-state.json`; every candidate there has a status and an artifact path.
2. For a pending analyzed candidate: re-fetch the CHANGELOG at the pinned commit through the approved endpoint, run
   `integrity.py`, `evidence_check.py`, `build_inputs.py`, give one reviewer `REVIEWER-INSTRUCTIONS.md` and the input file,
   then run `aggregate.py`, `render.py` and `scorecard.py` (all in `tooling/`, saved as `.txt`; scratch paths are at the top of each script).
3. If any record changes, its Record Hash or Review Digest will no longer match the version file: that candidate's review is stale and must be redone.
