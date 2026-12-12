# Analysis input design (WP2)

Status: IMPLEMENTED_PENDING_HUMAN_REVIEW. Labels: VERIFIED, INFERENCE, UNKNOWN, NOT_EXECUTED.

## Problem

The first version of `analyze-prepare` read at most 60 non-blank lines of the version's CHANGELOG section and cut each line to 200 characters. Sections of 100 to 144 lines were analyzed only in part, and a cut could remove a negation or a condition (see `docs/evidence/phase-1/quality-integration/input-retention-review.md`).

## Options compared

| Option | Meaning preserved | Credit and context use | Risk | Verdict |
|---|---|---|---|---|
| A. Whole small section in the temp area | Full | One pass, low | Fails for large sections | Use for sections within one chunk |
| B. Split large sections at headings, then bullets | Full per chunk. Cross-chunk links need a merge | One read per chunk, bounded by the budget | A chunk analyzed alone can miss context | Use for sections over one chunk |
| C. Merge the chunk findings in one integration step | Restores cross-chunk context | Small extra cost (the agent already holds the findings) | Agent could skip it | Use, and make it a required, validated field |
| D. Raise the fixed line cap | Still cuts | Unbounded growth | Same mid-line problem | Rejected |

Chosen: A for small sections, B for large ones, C always when more than one chunk is analyzed.

## Implementation (`src/adp/agentic.py`)

- Constants: `MAX_CHUNK_CHARS` 6000, `MAX_INPUT_CHARS` 30000, `MAX_CHUNKS` 8 (the input cap is kept and expressed in characters and chunks).
- `build_chunks(lines)`: non-blank lines become units. A heading is a unit. A bullet and its indented continuation lines are one unit. A unit is never divided, so a line is never cut and a negation on a continuation line stays with its bullet. Units are grouped into heading blocks. Blocks are packed into chunks up to `MAX_CHUNK_CHARS`. A block larger than a chunk is packed unit by unit at bullet boundaries. A single unit larger than a chunk becomes its own chunk.
- Budget: chunks are taken in document order while the chunk count and total characters stay within the caps. The rest is reported as `unanalyzed_ranges` with reason `INPUT_BUDGET`. Nothing is analyzed silently.
- Bundle: `changelog_section` holds `found`, `section_range` (first and last line in the file), `analyzed_range`, `unanalyzed_ranges`, `split`, `constraints` and `chunks[{chunk_id, heading, first_line, last_line, char_count, lines[{ref_id, locator, text}]}]`. Lines hold whole text, so the bundle exists only in a temp directory outside git.
- Evidence: every line has a `ref_id`. The output quotes a verbatim fragment of at most `quote_limit_chars` (200). Quotes are what reaches the record. The old per-line excerpt in `evidence_candidates` remains only for the metadata refs `e1` and `e2`.

## Output and validation

- The output must contain `coverage.chunks[{chunk_id, status ANALYZED|UNANALYZED, reason}]` for every chunk of the bundle. An omitted chunk, an unknown chunk or an UNANALYZED chunk without a reason is rejected.
- With more than one analyzed chunk, `coverage.integration {performed true, chunks[...]}` is required and must list exactly the analyzed chunks.
- Merged record: `source_metadata.changelog_coverage` keeps section range, analyzed range, unanalyzed ranges, split, per-chunk status, whether integration ran, and the constraints. No CHANGELOG text.

## Recorded for each analysis

| Item | Field |
|---|---|
| Section range | `section_range` |
| Analyzed range | `analyzed_range` |
| Unanalyzed range | `unanalyzed_ranges` (budget) and chunks declared UNANALYZED |
| Split or not | `split` |
| Constraints | `constraints` |

## Limits (UNKNOWN or accepted)

- The characters budget is a proxy for model context and credit use. The real token cost is UNKNOWN.
- Bundle `input_sha256` covers the whole bundle, including line text. The record keeps only the hash.
- Lines in a code fence or table are treated as text units. Very long single lines stay whole and may use a chunk alone.
- Existing committed bundles (prompt v1) remain valid for the Gate because their output does not require coverage (`chunks` absent).

## Update for prompt v3 (content quality, run 1)

The bundle is now commit-pinned: `changelog_section` carries `commit_sha`, `blob_sha`, `path`, `repo`; the line numbers (`file_line`) are those of the file at the release's own commit; `url` is the commit permalink. `provenance.pin_status` is `UNPINNED` when the tag commit cannot be resolved, and the CHANGELOG is then not used (`found` false). Every line has a `unit_id` (an indivisible bullet with its continuation lines) and `unit_kind` (`head` or `item`) so that coverage can be checked. `supplements[]` and `source_catalog` are described in `functional/agentic-analysis.md` section 6. A version is read at its own commit because its section sits at different lines at later commits (AI-DLC v2.11.4: line 4 at its own commit, about 100 lines lower at the v2.11.5 commit).
