# Quote volume policy (project standard)

Status: IMPLEMENTED_PENDING_HUMAN_REVIEW. Labels: VERIFIED, INFERENCE, UNKNOWN, NOT_EXECUTED.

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
| `file_line` | line number in `CHANGELOG.md` at the time of reading |
| `source_line_sha256` | SHA-256 of the whole upstream line (the line itself is not stored) |
| `quote_sha256` | SHA-256 of the stored quote |
| `source_id`, `source_content_sha256`, `url` | which registered source, hash of the file content read, URL |

**Commit SHA: not available.** The CHANGELOG is read through the GitHub contents API on the default branch, which gives no pinned commit. The record therefore carries the file content hash instead. UNKNOWN whether the file changed after the read; `source_content_sha256` detects that on a re-read. The tag commit of the release is a separate eligible source (`aidlc-tags`) and is listed in the review table where it was read.

## How claims were handled when the budget forced cuts

A claim keeps its quote only when a short fragment (at most 200 characters, usually under 150) still supports it. A claim that needed more text than the budget allowed was shortened to what the fragment shows, or turned into UNKNOWN. The count of claims before and after is in `docs/evidence/phase-1/pre-acceptance/aidlc-final/README.md`.

## Not covered

The records and site data also contain agent-written ja/en sentences (not quotes). Those follow the existing 1,000 character text limit and are not covered by this policy.

## Standing statements (operational readiness check)

1. The limits above (200 characters per quote, 1,500 per record) are a **project self-standard**. A character count does not show that a quotation is appropriate. Quote only what a claim needs, cite the source (`url`, `source_id`, `locator`), and do not reproduce or translate a source wholesale.
2. Old inputs: option C (the three `analysis-input` bundles replaced by `docs/evidence/phase-1/quality-integration/input-retention-manifest.json`) is **kept as the project policy**. It is **not a formally approved decision**: no human approval record exists or is created by this document. The removed bundles remain in Git history and in earlier clones, and history is not rewritten.
3. New bundles stay outside git (`analyze-prepare` writes them to a temp directory), so this situation does not repeat.
