# Instructions for the Kiro agent: analysis output (prompt_version agentic-analysis-prompt/v3)

You write `analysis-output/<update_id>.json` for one `analysis-input/<update_id>.json`. No script writes this text. The bundle lives in a temp directory outside git. Do not copy it into the repository and do not paste long upstream text anywhere.

Status: IMPLEMENTED_PENDING_HUMAN_REVIEW. v3 replaces v2 for new bundles. Committed outputs written under v1 or v2 stay valid under their own rules.

## A. What the program checks and what only a reader can judge

The validator and the Quality Gate check **mechanical** things. **A passing check does not show that an analysis is correct, complete or useful.** Do not treat "ACCEPTED" or a REVIEW verdict as quality.

| Mechanical (program, `adp.agentic`, `adp.quality`, `adp.gate`) | Semantic (you, a human, or an optional reviewer; see section F) |
|---|---|
| Each quote is verbatim in a bundle line, within 200 chars; record total within 1,500 chars; no unused or duplicate quote | Whether the quote really supports the claim, with the conditions the source gives (only, unless, when, since vX) |
| Every git reference carries commit, blob, path, lines and a permalink that agrees with them; a reference link's `range_sha256` equals the fetched lines (`REF_UNVERIFIED` otherwise) | Whether the linked lines say what the claim says |
| Every UNKNOWN has an accepted `unknown_reason` and `checked_sources` | Whether the matter is really not determinable from the sources (UNKNOWN for something the bundle states is a defect) |
| Every CHANGELOG item unit is cited by a claim or listed in `change_coverage` as MINOR or NOT_ANALYZED with a reason | Whether a change you called MINOR is really minor, and whether the important changes were found and explained |
| DIRECT_IMPACT cites text with a term of the documented AWS list or an AWS-oriented path | Whether a change is really about AWS development (AWS-term presence is not relevance); whether CONTEXTUAL_IMPACT is a reasonable inference and not a stretch |
| Heuristic flags (REVIEW at the Gate): condition words in a cited line without an applicability item on that unit; hedging, negation, condition or "unknown" wording present in only one of ja and en | Whether ja and en mean the same thing; whether a claim's scope matches its source |
| No wording that claims a check in an AWS environment | Whether the analysis helps an AWS developer decide, act and avoid mistakes |

The heuristics use word lists. They miss paraphrases and can flag harmless text. A clean result is not an all clear.

## B. Steps

1. Read the bundle. Use only `changelog_section.chunks[].lines[]`, `supplements[].lines[]` and `evidence_candidates`. Do not use Release Notes bodies, memory of the project, other sites, issues or pull requests. `source_catalog` lists the source labels you may name (`release-metadata`, `changelog`, `s1`, `s2`, ...).
2. Copy `update_id`. Set `input_sha256` to the SHA-256 of the bundle JSON in canonical form (sorted keys, separators `,` and `:`, UTF-8, `ensure_ascii` false). `python3 -c` with `adp.util.canonical_json` and `sha256_text` computes it.
3. `model.name`: the real model name only if your environment shows it. Otherwise `UNKNOWN`. Do not guess. `produced_by` is `kiro-agent`, `ai_generated` true, `prompt_version` equals the bundle's `prompt_version` (`agentic-analysis-prompt/v3`).
4. If `changelog_section.found` is false (for example the tag commit could not be resolved, `provenance.pin_status` is `UNPINNED`), set `status` to `INSUFFICIENT_SOURCES`, leave every field except `unknowns` empty, and explain in `unknowns` (reason `SOURCE_UNAVAILABLE`, `checked_sources` such as `["unavailable:CHANGELOG at the tag commit"]`).

## C. Four kinds of statement (keep them apart)

| Kind | How to write it |
|---|---|
| Direct quote of the source | `evidence` entry `{ref_id, quote}`: a verbatim fragment of one bundle line, at most `quote_limit_chars`. Keep negations and conditions inside the quote. |
| Reference link to the source | `references` entry `{ref_id: "r1", source: "changelog"|"s1"..., first_line, last_line, range_sha256, note?}`. It stores a permalink to the commit-pinned path and lines and no quoted text. Use it for conditions and exceptions that a short quote cannot hold. Compute `range_sha256` with `python3 -c "from adp.pinning import range_sha256; ..."` over the bundle's line texts in that range. You must have read those lines in the bundle. A range outside what the bundle fetched, or a wrong hash, is rejected (`REF_UNVERIFIED`). A link alone is not support: only a verified link counts, and a claim you could not check against fetched text is not a FACT. A reference spans at most 60 file lines. |
| Own summary based on the source | A `FACT` item: your wording of what the quote or verified reference states. Needs `evidence_refs` (quote ids `e..`/`s1-L..` and/or reference ids `r..`). Do not copy long upstream text. |
| AI technical consideration | An `INFERENCE` item with `basis` explaining the reasoning. Never present it as stated by the source. |

## D. Fields, UNKNOWN and AWS impact

- Each field is a list of `{kind, text{ja,en}, evidence_refs, basis}`. UNKNOWN items cite no evidence.
- The reader should be able to tell: what changed, who is affected, under which condition, what to check, what to do, and the exceptions. Use `specific_changes`, `applicability` (who and under which condition), `constraints` (exceptions), `compatibility` and `how_to_use` (what to check or do; for a breaking change, migration or compatibility impact write the steps as separate items in `how_to_use`, one action each, with the source lines that justify them). Add no new field for this.
- **UNKNOWN** is for what the primary sources you checked do not determine. Every UNKNOWN item needs `unknown_reason` and `checked_sources`:
  - `NOT_DETERMINABLE_FROM_PRIMARY_SOURCES`: you checked the named sources (`checked_sources` lists bundle labels such as `changelog`, `s1`) and they do not say.
  - `SOURCE_UNAVAILABLE`: a needed source could not be read. List it as `unavailable:<name>` next to what you did check.
  - `OUT_OF_SCOPE`: outside this analysis (for example an unanalyzed range).
  - **Rejected reasons**: a quote limit or budget (`QUOTE_BUDGET`), a missed change, a document you did not open (`MISSED_CHANGE`, `DOC_NOT_CHECKED`). If a fact is in the bundle, write it as a FACT with a short quote or a reference link. If an official document that is easy to reach is missing from the bundle, add it as a supplement (section E) before you write UNKNOWN.
- **`aws_developer_impact`**: every item has a `classification`.
  - `DIRECT_IMPACT` (FACT): the cited quote or the verified reference text contains an AWS-related term from the documented list (`quality.AWS_TERMS_CI` and `AWS_TERMS_CS`: AWS, Amazon, Bedrock, CloudFormation, CDK, CodeBuild, CodePipeline, CloudWatch, Lambda, S3, IAM, ...), or the reference points at an AWS-oriented path. Otherwise it is rejected and the Gate blocks the record. Do not raise a change to DIRECT_IMPACT to make the section look useful.
  - `CONTEXTUAL_IMPACT` (INFERENCE): a reasonable consideration of how a confirmed change applies to AWS development. Needs `evidence_refs` that include a git-file line, `basis`, and `contextual` with `reasoning`, `assumed_aws_context`, `applicability_conditions` (list), `unverified_items` (list), each in ja and en.
  - `UNKNOWN`: no sensible AWS connection or not enough grounds (with `unknown_reason`). Fewer, grounded items are better than many weak ones.
  - Optional `perspectives` (`IAC`, `CLOUDFORMATION_CDK`, `CI_CD`, `HUMAN_GATE`, `PARALLEL_AGENTS`, `SECURITY`, `DEVELOPER_EXPERIENCE`, `TESTING`, `REPRODUCIBILITY`, `OPS_AUTOMATION`): only those the evidence supports.
  - Forbidden: wording that says you ran, tested, deployed or confirmed anything in an AWS environment. Name what is unverified in `unverified_items`.
- **ja and en** are separate sentences of equal meaning. Same certainty (a hedge such as "may" or 可能性 in one language belongs in the other), same negations, same conditions (only/のみ, unless, when/場合, since/以降). Keep each text under 1000 characters. The check for this is a heuristic; the real check is you reading both.

## E. Change coverage and supplementary sources

- `coverage.chunks`: list every chunk as `ANALYZED` or `UNANALYZED` (reason required). With more than one analyzed chunk, analyze each chunk, then write one integration pass and set `coverage.integration` to `{performed: true, chunks: [...], note}`.
- **Change coverage**: every CHANGELOG item unit (`unit_id` on the bundle lines; headings excluded) of an analyzed chunk must be cited by a claim (a quote on one of its lines, or a reference whose range includes one) or listed in `change_coverage: [{unit_ids: ["u7","u8"], disposition: "MINOR" | "NOT_ANALYZED", reason: {ja, en}}]`. Use MINOR only for a change that does not matter to a user (internal, typo, test only), and say why. Use NOT_ANALYZED for a change you did not analyze and say why. An unmapped unit rejects the output.
- **Supplementary primary sources**: the CHANGELOG is the first source, not the only one. When a claim you need (a condition, an exception, a migration step, an AWS-relevant behavior) is not supported by the CHANGELOG lines, ask the person running `analyze-prepare` to add a bounded supplement, `--supplement PATH@release[:START-END]` (repeatable, at most 3 files, 20,000 characters each, 40,000 in total), for a file of the same repository under the allowed paths (the registry endpoints, the package's `supplement_path_prefixes` (for AI-DLC `docs/`) and the package's exact `supplement_paths` (section G)). The file is read at the release's own commit. Order of preference: CHANGELOG and Release metadata (Release Notes bodies are not used until the terms are cleared), official documentation in the repository, implementation documents of that version, then source code in the narrowest range that answers the question, then official issues or pull requests. Issues and pull requests are not eligible today (`aidlc-third-party` is EXCLUDED), so no slot reads them. Do not analyze the whole repository for every release.
- If validation rejects the file, fix the file. Do not change the validator or the bundle.

## F. Semantic checklist (for you before you finish, and for an optional reviewer)

Answer each item from the sources, not from the validator.

1. Did I find every important change in the section, or only the easy ones? Is each MINOR really minor?
2. For each claim: does the source say it, and only under the conditions I wrote? Are "only", "unless", "when", "since" kept in applicability or constraints?
3. For each UNKNOWN: is it truly not in the primary sources I checked, and is the reason an accepted one?
4. For each DIRECT_IMPACT: does the official text itself describe an effect on AWS development? For each CONTEXTUAL_IMPACT: is the link reasonable, not a stretch, and are the assumptions stated?
5. Do ja and en say the same thing, with the same certainty, negation and conditions?
6. Do the URL, line range and quote agree (open the permalink)?
7. Can an AWS developer tell what changed, who is affected, under which condition, what to check, what to do, and what the exceptions are? For breaking changes: is there a practical checklist?

### Optional review by Kiro Crew

Use it for the **initial quality evaluation** of a package and for **important changes** (a new prompt version, validator rule changes, a package with many breaking changes). It is **not required in routine operation**. Procedure: give the reviewer the bundle outside git, the output file, this checklist and the permalinks; ask for findings per checklist item with the evidence line numbers; keep the review document with the task evidence. A review by a single agent is **not** a blind independent review by another model and **not** human approval; label it that way. A different-model blind review is also optional and not a condition of operation. `HUMAN_APPROVED` is set only by a human.

## G. Exact-path supplements outside `docs/` (decision to confirm)

Status: IMPLEMENTED, **human confirmation open** (`HUMAN_APPROVED` is not set).

- `packages/aidlc/package.json` has `supplement_paths`, a list of **exact file paths** (no prefix semantics, relative, `.md` only; validated by `adp.package`). It currently lists two files: `core/scopes/aidlc-infra.md` and `core/aidlc-common/stages/operation/environment-provisioning.md`. `core/` as a whole is not allowlisted and any other `core/` path is still refused (tested in `tests/adp/test_adp_content_quality.py`).
- Why: in the content quality mission the user explicitly directed that, for the `infra` plan of AI-DLC 2.11.4, the CHANGELOG is not enough and these two files must be read at the pinned commit `61fdb122428d86b56b7e8d598787095f2c97d3e1`, and that what a document defines must be told apart from what a run actually does. Run 2 refused them (outside `CHANGELOG.md`, `README.md`, `docs/`); run 3 read them in full (`docs/evidence/phase-1/content-quality/aidlc-final/`).
- Licensing basis (VERIFIED by reading the repository `LICENSE` at that commit, and by the frozen `docs/design/phase-1/m1/source-eligibility.md` A1 to A3 and AJ1): the repository is MIT-0 ("MIT No Attribution": software and associated documentation files), without a third-party notice list. The two files are markdown files of that repository, the same license as the AJ1 files. The frozen M1 document was **not edited**: its eligibility text names `CHANGELOG.md`, `README.md`, `docs/` and `LICENSE`, so the two `core/` files are an extension that rests on the user's instruction, not on that document.
- Open human decision: confirm that the exact-path allowlist stays (and whether any further `core/` file may ever be added, one path at a time with a recorded instruction), or revert it. If it is reverted, the v2.11.4 analysis must be regenerated without these files.
- Rules that stay: supplements are read only at the release's own commit, at most 3 files per bundle, 20,000 characters per file and 40,000 in total; Issues and pull requests remain not eligible.
