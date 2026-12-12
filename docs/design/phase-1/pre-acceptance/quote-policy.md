# Quote volume policy (project standard)

Status: IMPLEMENTED_PENDING_HUMAN_REVIEW. Labels: VERIFIED, INFERENCE, UNKNOWN, NOT_EXECUTED.

**Update (content quality, prompt v3):** the character limits below are unchanged. New sections 1 to 3 add the four-way distinction of what a record may contain, the commit pinning rules and per-version line numbers. The section "Commit SHA: not available" further down is **superseded** for prompt v3 records (kept as history for the v1 and v2 records already committed).

## 1. Four kinds of statement (prompt v3)

| Kind | Stored as | Counts against the quote limits | Needs |
|---|---|---|---|
| Direct quote | `evidence_references[]` item with `reference_type: QUOTE` and `excerpt` | yes (200 per quote, 1,500 per record) | a verbatim fragment of one fetched line |
| Reference link | item with `reference_type: LINK`, no `excerpt`, a permalink to `path#Lstart-Lend` at the pinned commit, `range_sha256` | no (no source text is stored) | the range was fetched into the analysis bundle and its hash recorded at analysis time; otherwise the output is rejected (`REF_UNVERIFIED`). A link by itself never counts as support |
| Own summary based on the source | claim of kind `FACT` | not a quote (project text, 1,000 characters) | `evidence_refs` to quotes and/or verified reference links |
| AI technical consideration | claim of kind `INFERENCE` with `basis` | not a quote | stated as an inference, never as the source's statement |

A reference link lets a record carry a condition or exception without enlarging the quoted text. It does not lift the rule that long upstream text is not reproduced or translated wholesale.

## 2. Commit pinning (prompt v3)

- A git-hosted primary source is read with `?ref=<commit SHA>`. For a release the commit is the one its tag points to (tags source, tag to commit). Nothing is read from a moving branch.
- Every git-hosted evidence reference carries `source_kind` `GIT_FILE`, `repo`, `path`, `source_commit_sha`, `blob_sha`, `line_start`, `line_end`, and a `url` that is the permalink `https://github.com/<repo>/blob/<commit>/<path>#L<start>[-L<end>]`. A quote also keeps `source_line_sha256`, a reference link `range_sha256`. The Gate (`evidence.pinning`, BLOCK) rejects a reference whose permalink disagrees with its commit, path and lines, or whose blob differs from the `source_references` entry of the same file and commit.
- `source_references[]` of a file carries `commit_sha`, `blob_sha`, `path`; the tag and release sources carry `tag_commit_sha`.
- A source without a commit (Release metadata, a future official blog or page) keeps `url`, `retrieved_at` and `content_sha256` (`source_kind` `RELEASE_META`, `TAG_META` or `WEB`). The design leaves room for other repositories and packages: the pin is per file and per commit, not per package.
- The tag commit of a release is VERIFIED against the tags source at read time. If the tag cannot be resolved, the CHANGELOG is not used and the analysis can only be `INSUFFICIENT_SOURCES`.

## 3. Line numbers belong to the version's own commit

The section of an older version sits at a different line in the CHANGELOG of a later commit. Line numbers, line hashes and permalinks are therefore computed from the file **at the commit of the analyzed version**, never shifted from another commit. For AI-DLC the v2.11.4 section starts at line 4 at `61fdb122428d86b56b7e8d598787095f2c97d3e1` and about 100 lines lower at `30d674ed196c7051222130ce344bf513c82eff2b` (v2.11.5). `adp.cli verify-refs` re-checks stored references against the files at their pinned commits (read only) and reports `MATCH`, `LINE_SHIFTED` (with the correct line), `HASH_MISMATCH`, `QUOTE_NOT_IN_LINE` or `NO_PIN`.

### Historical statements (as written before prompt v3)

**These numbers are a self-imposed project standard. They are not a legally safe limit.** Staying below them does not make a quotation lawful, and exceeding them is not by itself unlawful. Whether a given quotation is acceptable depends on the source license and policy (see `sources.json` `project_policy` and `publication_permission`), which a human decides. The numbers only keep the stored text small and the claim-to-evidence link easy to check.

## Rules (enforced by `adp.agentic.validate_analysis_output`)

| Rule | Value | Enforced as |
|---|---|---|
| Characters per quote | at most 200 (`quote_limit_chars`) | schema `maxLength` and a validator error |
| Characters of all quotes in one record | at most 1,500 (`RECORD_QUOTE_BUDGET`) | validator error `quotes total N chars, over the 1500 char record budget` |
| Unused quote | not stored | validator error `quote eN is not cited by any claim` |
| Duplicate quote text | not stored twice | validator error `eN repeats the quote of eM` |
| Quote must be verbatim in the bundle line | yes | existing check |

"Per record in principle" is implemented as a hard check. If a real case needs more, a reviewer changes `RECORD_QUOTE_BUDGET` in a reviewed pull request; the validator never relaxes it by itself.

## What is kept to trace a claim to its evidence

The quote text is short; the trail to the source stays. Each `evidence_references` item in a record keeps, where the data exists:

| Field | Meaning |
|---|---|
| `locator` | `CHANGELOG.md:section-line-N` (N counts from the section heading) |
| `file_line` | line number in `CHANGELOG.md` at the time of reading (v1/v2 records: relative to the file as read at that time, which for v2.11.4 was the v2.11.5 commit file; prompt v3 records: relative to the version's own commit) |
| `source_line_sha256` | SHA-256 of the whole upstream line (the line itself is not stored) |
| `quote_sha256` | SHA-256 of the stored quote |
| `source_id`, `source_content_sha256`, `url` | which registered source, hash of the file content read, URL |

**Commit SHA: not available (SUPERSEDED for prompt v3 by section 2; true for the committed v1/v2 records).** The CHANGELOG is read through the GitHub contents API on the default branch, which gives no pinned commit. The record therefore carries the file content hash instead. UNKNOWN whether the file changed after the read; `source_content_sha256` detects that on a re-read. The tag commit of the release is a separate eligible source (`aidlc-tags`) and is listed in the review table where it was read.

## How claims were handled when the budget forced cuts

A claim keeps its quote only when a short fragment (at most 200 characters, usually under 150) still supports it. A claim that needed more text than the budget allowed was shortened to what the fragment shows, or turned into UNKNOWN. The count of claims before and after is in `docs/evidence/phase-1/pre-acceptance/aidlc-final/README.md`.

## Not covered

The records and site data also contain agent-written ja/en sentences (not quotes). Those follow the existing 1,000 character text limit and are not covered by this policy.

## Standing statements (operational readiness check)

1. The limits above (200 characters per quote, 1,500 per record) are a **project self-standard**. A character count does not show that a quotation is appropriate. Quote only what a claim needs, cite the source (`url`, `source_id`, `locator`), and do not reproduce or translate a source wholesale.
2. Old inputs: option C (the three `analysis-input` bundles replaced by `docs/evidence/phase-1/quality-integration/input-retention-manifest.json`) is **kept as the project policy**. It is **not a formally approved decision**: no human approval record exists or is created by this document. The removed bundles remain in Git history and in earlier clones, and history is not rewritten.
3. New bundles stay outside git (`analyze-prepare` writes them to a temp directory), so this situation does not repeat.
