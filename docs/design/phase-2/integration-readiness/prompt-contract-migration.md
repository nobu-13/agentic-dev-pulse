# Integration readiness: AI-DLC prompt contract pin migration (Phase 1.1 to Phase 2)

Status: documents only. No code, test, pin or evidence was changed. Nothing was run from Phase 1.1. Phase 1.1 files were read with `git show` and `git diff` against the remote ref only.

| Ref | Commit |
| --- | --- |
| Phase 2 branch `feat/phase2-kiro-information-pipeline` (work tree, not modified) | `c22d28e` |
| Phase 1.1 `origin/feat/phase1.1-content-quality-hardening` (Draft PR #19, not accepted, not merged) | `8c82fd2` |
| `origin/main` (merge base of both branches) | `e2aea21` |

Labels: **VERIFIED** (checked in this audit by reading files or computing hashes), **INFERENCE** (follows from code reading, not executed), **UNKNOWN** (cannot be decided from the repository), **NOT_EXECUTED** (a check that needs a run that was not done).

## 1. What Phase 2 pins

### 1.1 `tests/adp/test_adp_wp5_analysis.py` (lines 404 to 446)

| Constant (line) | File or value | Expected | Algorithm | Phase 1.1 at `8c82fd2` | Label |
| --- | --- | --- | --- | --- | --- |
| `AIDLC_BLOBS["agentic.py"]` (405) | `src/adp/agentic.py` | `8f4409216a0c3d2fa251c84853707fefe4f4cce8` | git blob sha1 (`adp.pinning.git_blob_sha`) | unchanged (`8f44092...`) | VERIFIED |
| `AIDLC_BLOBS["analysis.py"]` (405) | `src/adp/analysis.py` | `93d6a7f3aa3e1840839b99d3d07aae3cb4e2bf63` | git blob sha1 | unchanged | VERIFIED |
| `AIDLC_BLOBS["dual.py"]` (406) | `src/adp/dual.py` | `50313ae7634f38260da04d990fae4da9219221c5` | git blob sha1 | unchanged | VERIFIED |
| `AIDLC_DOCS[...instructions]` (407) | `docs/ops/agentic-analysis-instructions.md` | `f3717b5718f941a3fd6e129e9d8638baa08231e8084d8c5ca5f091beea157f06` | sha256 of bytes | **changed**: `d6e3fee37a5262a48e50439685486221eebb266e591243573f4194b78b8ffd9e` | VERIFIED |
| `AIDLC_DOCS[...run-prompt]` (408) | `docs/ops/scheduled-tasks/run-prompt.md` | `46d6077b1c428dd292777fd1ea69f332159f03c79c40bea5bc0c63367e19c5d1` | sha256 of bytes | **changed**: `cc1ca51893852c0e65a169a9754a160ebffd514f490cdf77ed057cee6ef61e9e` | VERIFIED |
| `AG.PROMPT_VERSION`, `AG.OUTPUT_SCHEMA` (418) | constants in `agentic.py` | `agentic-analysis-prompt/v3`, `adp-agentic-analysis/v1` | equality | unchanged (`agentic.py` blob unchanged) | VERIFIED |
| `AIDLC_BUNDLE_SHA` (409) | canonical JSON of the synthetic AI-DLC input bundle | `d743bd72...550406` | sha256 | expected unchanged: the bundle stores the schema path string, not schema content (`agentic.py` line 422), and `agentic.py` is unchanged | INFERENCE; NOT_EXECUTED on a merged tree by this audit |
| `AIDLC_RECORD_SHA` (410) | canonical JSON of the record built from the synthetic output | `6ae73f6b...87b93e5` | sha256 | expected unchanged: Phase 1.1 only adds two optional claim properties to the schema | INFERENCE; NOT_EXECUTED |
| `test_hardcoding_audit_is_deterministic_and_pinned` (436) | marker counts of `agentic.py`, `analysis.py`, `dual.py`; PRODUCT_NAME hit at `dual.py` line 89 | see `docs/design/phase-2/wp5/hardcoding-audit.md` | deterministic scan | unchanged: the three scanned files are byte identical on both refs | VERIFIED (blob identity) |

The same seven hashes are recorded in `docs/evidence/phase-2/wp5/verification-summary.json` lines 21 to 27 (VERIFIED). That file is Phase 2 evidence pinned by `docs/evidence/phase-2/ledger.json` (VERIFIED), so it must not be edited; a new summary is appended instead (section 4).

Earlier trial merge (WP7.1, `docs/design/phase-2/wp7-1/phase1-1-conflict-matrix.md`): of the WP5 tests only `test_aidlc_prompt_contract_files_are_byte_identical` failed; the golden bundle/record and hardcoding tests passed. This is a report of an earlier run on a different Phase 2 head (`d1f2100`), not re-executed here (NOT_EXECUTED in this audit).

### 1.2 Other Phase 2 pins that touch the prompt contract or scheduled tasks

| Test | Pin | Phase 1.1 effect | Label |
| --- | --- | --- | --- |
| `tests/adp/test_adp_wp71_ops.py::test_kiro_task_stays_not_registered_disabled_and_unchanged` (line 662, constant `KIRO_JSON_SHA256` line 659) | sha256 of `docs/ops/scheduled-tasks/kiro.json` = `e16d429ffbb098842ebe9c716147e38f6e12148fc4564c73f7be5a35ca100e2b`, plus `git status` of that one file | Phase 1.1 does not change `kiro.json` (same sha256 at `8c82fd2`). It changes only `run-prompt.md` in that directory | VERIFIED |
| `tests/adp/test_adp_wp5_carryover.py` | no hash of a prompt or contract file (grep for the instruction, run-prompt and schema paths and for the pinned hashes found nothing) | none | VERIFIED |
| `tests/adp/test_adp_wp4_scope.py::test_gate_is_not_edited_and_locked_checks_are_not_weakened` | `GATE_BLOB_SHA` of `src/adp/gate.py` | `gate.py` is not changed by Phase 1.1, so Phase 1.1 checks are not wired into the Gate | VERIFIED |
| `docs/design/phase-2/wp5/hardcoding-audit.md` | documents the counts above | unchanged inputs | VERIFIED |

### 1.3 Prompt-contract files Phase 1.1 changes that Phase 2 does NOT pin

| File | Phase 1.1 change | Pinned by Phase 2? | Label |
| --- | --- | --- | --- |
| `schemas/agentic-analysis.schema.json` | +2 optional claim properties: `aws_impact_class` (6-value enum) and `basis_i18n` (`localized`). sha256 `933745ee...` to `58f730e2...` | no | VERIFIED |
| `schemas/update-record-v2.schema.json` | same two optional properties | no | VERIFIED |
| `schemas/aws-impact-taxonomy.schema.json` | new | no | VERIFIED |
| `packages/aidlc/glossary.json`, `packages/aidlc/metadata-only-evidence.json` | new; the new instructions section S.2 tells agents to use the glossary | no | VERIFIED |
| `packages/aidlc/package.json` | adds `repository_note_ja` | no | VERIFIED |
| `packages/kiro/package.json` | rewrites `repository_note`, adds `repository_note_ja`, rewrites a division `note`, adds `note_ja` | no hash pin; `test_adp_wp4_scope.py` line 256 reads its divisions, which are unchanged | VERIFIED |
| `src/adp/quality.py` | purely additive: one hunk appended after line 969 (`phase11_findings` and helpers), no removed line | no | VERIFIED |
| `src/adp/pinning.py` | docstring of `range_sha256` only; `git_blob_sha` unchanged | no (Phase 2 `evidence_guard.py` imports `git_blob_sha`) | VERIFIED |
| `src/adp/workspace.py` (copies the instructions into the AI-DLC agent workspace as `INSTRUCTIONS.md`, lines 122 and 174) | unchanged | no | VERIFIED |

Gap: the Phase 2 pin covers the instruction text but not the output schema that the instructions point agents to. A schema change passes the Phase 2 suite silently (INFERENCE from the table above).

## 2. What Phase 1.1 changes in the AI-DLC instructions

`docs/ops/agentic-analysis-instructions.md`: +37 lines, 0 removed. A new section **S. Phase 1.1 content quality additions (additive)** is appended after R.9. Sections A to R are byte identical (VERIFIED, `git diff` shows one hunk at line 367, additions only).

| Subsection | Content |
| --- | --- |
| S.1 | Lists what `adp.quality.phase11_findings` checks (missing ja/en, ja text that is English prose, `basis` without `basis_i18n.ja`, invalid `classification` or `aws_impact_class`, Quick Summary citing a missing claim or a claim of another kind, evidence from an unapproved source, a path outside the allowlist, a changed or removed approved evidence reference) and says these decide BLOCK together with the existing checks |
| S.2 Agent A and B | New rules: write `basis_i18n` with every `basis`; keep conditions, exceptions, version bounds, counts and exit codes in both languages; no command, flag or env var the source does not show; set `aws_impact_class` with a narrow definition of `DIRECT_USER_AWS_IMPACT`; safety-relevant changes must state who, condition, since which version, exceptions, unknowns; use product terms only as defined in `packages/aidlc/glossary.json` |
| S.3 Integration | Keep the union of conditions and safety statements of A and B; take the narrower `aws_impact_class` on disagreement; never edit or remove an approved evidence reference; check Quick Summary citations and EN/JA sentence pairing |
| S.4 | Optional reader view (`adp.reader_view`), adds no content |
| S.5 | 8-item reader semantic checklist (conditions omitted, FACT with inference, unsupported AWS link, risky recommendation, mistranslation, protection impact, terms, approval wording) |

Observations:

- S.1 says the Phase 1.1 checks "decide BLOCK", but `gate.py` is unchanged and does not call `phase11_findings` (VERIFIED: `gate.py` blob unchanged, `grep phase11` in `gate.py` finds nothing). Phase 1.1's own `phase2-compatibility.md` also says `PHASE11_RULES` is "Not in the Gate". At `8c82fd2`, `phase11_findings` is defined in `quality.py` line 1096 and called nowhere else in `src/`, `scripts/`, `site/` or `.github/` (VERIFIED by `git grep`); tests may call it. So the instruction text claims an enforcement the Gate and the run pipeline do not perform. Whether a test run on candidate records counts as enforcement is a reviewer question (UNKNOWN). This is a semantic item for the Phase 1.1 reviewer, not a Phase 2 defect.
- `PROMPT_VERSION` stays `agentic-analysis-prompt/v3` while the instruction text changes (VERIFIED). Records produced before and after Phase 1.1 carry the same prompt version under different instructions (INFERENCE). Whether that needs a version bump is a human decision.

`docs/ops/scheduled-tasks/run-prompt.md`: one bullet replaced, one added (VERIFIED). The old "all 17 sources `enabled=false`" note becomes "3 of 17 enabled (`aidlc-git-files`, `aidlc-tags`, `aidlc-release-meta`), every `kiro` run ends NOT_ENABLED". A new bullet limits each run to new or changed candidates, forbids re-analysis of the 34 published articles and forbids reading `docs/evidence/phase-1.1/` candidates. Whether the 3-of-17 statement matches `sources.json` at the accepted commit was not checked here (NOT_EXECUTED; Phase 1.1 does not change `sources.json`, VERIFIED).

### 2.1 Effect on the Kiro analysis path

| Question | Finding | Label |
| --- | --- | --- |
| Does `src/adp/kiro_analysis.py` import the AI-DLC prompt modules? | No. Its only package import is `from . import permission_gate as PG` (line 26). Docstring line 5 says the AI-DLC contract is not touched | VERIFIED |
| Does the Kiro path read the AI-DLC instructions or schema? | No `kiro_*.py` module imports `workspace`, `agentic`, `dual` or `analysis`, and none references `agentic-analysis-instructions.md` or `agentic-analysis.schema.json`. Kiro prompts are built from tables (`AXES` line 33, `AGENT_PROFILES` line 160, `INTEGRATION_RULES` line 164, `agent_prompt` line 675) and validated against `schemas/kiro-analysis.schema.json` | VERIFIED |
| Does Phase 1.1 code reach the Kiro path at all? | Transitively only: `kiro_scope.py` imports `gate`, which imports `quality`. Phase 1.1's `quality.py` change is append-only and `gate.py` does not call it, so no behaviour change on import | VERIFIED (imports), INFERENCE (no behaviour change) |
| `evidence_guard.py` imports `adp.pinning.git_blob_sha` | Phase 1.1 changes only a docstring in `pinning.py` | VERIFIED |
| Note on the WP7.1 conflict matrix | It says "`kiro_pinning` and `kiro_division` import `adp.pinning`". At `c22d28e` neither does (their imports are `schema`, `util`, `kiro_dedupe`). The real importer is `evidence_guard.py`. Risk stays low | VERIFIED |
| Do Kiro analysis files use `aws_impact_class`, `basis_i18n` or a glossary? | No (grep in `src/adp/kiro_*.py` and `schemas/kiro-*.json` finds none) | VERIFIED |

Conclusion: Phase 1.1 changes the AI-DLC contract only. The Kiro analysis contract stays data driven and independent (VERIFIED for imports and files; behaviour on a merged tree NOT_EXECUTED). If Phase 2 later wants S.2 or S.5 rules (narrow AWS class, glossary-only terms, bilingual basis), they must be added as Kiro table rows and `kiro-analysis.schema.json` fields, not by reading the AI-DLC instruction file. That is a later design decision, not part of this migration.

## 3. Rule: no pin update before Phase 1.1 acceptance

1. **Do not change `AIDLC_DOCS`, `AIDLC_BLOBS`, `AIDLC_BUNDLE_SHA`, `AIDLC_RECORD_SHA` or `KIRO_JSON_SHA256` while PR #19 is Draft or unaccepted.** The pin is AI-DLC compatibility evidence: it says "Phase 2 did not change the AI-DLC prompt". Updating it to an unaccepted Phase 1.1 hash would make Phase 2 vouch for content nobody has accepted.
2. Do not copy Phase 1.1 files into the Phase 2 branch to make the trial merge green.
3. Phase 2 CI being green alone is not evidence of compatibility after integration (WP7.1 FINAL_REPORT_JA section 6).

## 4. Procedure after Phase 1.1 is accepted

Precondition: a human has accepted Phase 1.1 and it is merged to `main` (recommended order, WP7.1 FINAL_REPORT_JA item 3). Call the accepted commit `<P11>` (the merge commit on `main`, not `8c82fd2` unless it is merged unchanged). Work on a separate integration branch from `main` plus Phase 2, not on PR #19.

### 4.1 Constants to update (exact)

| File | Constant | New value from |
| --- | --- | --- |
| `tests/adp/test_adp_wp5_analysis.py` line 407 | `AIDLC_DOCS["docs/ops/agentic-analysis-instructions.md"]` | `git show <P11>:docs/ops/agentic-analysis-instructions.md \| sha256sum` |
| same, line 408 | `AIDLC_DOCS["docs/ops/scheduled-tasks/run-prompt.md"]` | `git show <P11>:docs/ops/scheduled-tasks/run-prompt.md \| sha256sum` |
| same, lines 405 to 406 | `AIDLC_BLOBS` | `git rev-parse <P11>:src/adp/agentic.py` (and `analysis.py`, `dual.py`). Expected unchanged; if any differs, stop: Phase 1.1 then changed AI-DLC code, which this plan does not cover |
| same, lines 409 to 410 | `AIDLC_BUNDLE_SHA`, `AIDLC_RECORD_SHA` | do not edit. They must pass unchanged. If they fail, that is a semantic change to investigate, not a constant to refresh |
| same, line 418 | `PROMPT_VERSION`, `OUTPUT_SCHEMA` | unchanged unless the human decides on a version bump (section 2) |
| `tests/adp/test_adp_wp71_ops.py` line 659 | `KIRO_JSON_SHA256` | do not edit. It must still equal `e16d429f...00e2b` (`sha256sum docs/ops/scheduled-tasks/kiro.json`) |
| optional, new (human decision) | add `schemas/agentic-analysis.schema.json` to `AIDLC_DOCS` | closes the gap in section 1.3 |
| `docs/design/phase-2/wp5/hardcoding-audit.md` | no change expected | re-run confirms |
| evidence | do not edit `docs/evidence/phase-2/wp5/verification-summary.json` (ledger pinned). Add a new summary (for example `docs/evidence/phase-2/integration/prompt-contract-r1.json`) through the ledger, recording old hash, new hash, `<P11>`, reviewer and the checklist result | |

Check that the value computed from `<P11>` equals the work tree file after the merge (`sha256sum docs/ops/agentic-analysis-instructions.md`). A mismatch means the integration branch differs from the accepted commit.

### 4.2 Compatibility checks to run on the integration branch (all NOT_EXECUTED now)

1. AI-DLC golden: `test_aidlc_golden_bundle_and_record_output_identical` passes with the old constants.
2. Published AI-DLC records: `tests/adp/test_adp_approved_content_registration.py` (34 items, all `APPROVED`, line 55) and `publish-check` on the repository pass. Phase 1.1 does not change `data/` at `8c82fd2` (VERIFIED: `git diff --name-only origin/main...8c82fd2 -- data/` is empty); recheck at `<P11>`.
3. Prompt-contract schema validation: the existing AI-DLC agentic tests (`tests/adp/test_adp_agentic.py`, `test_adp_dual*.py`, `test_adp_prompt_injection.py`, `test_adp_scheduled_task.py`) pass with the new schema; a Phase 1.1 candidate record with `aws_impact_class` and `basis_i18n` validates; a record without them still validates.
4. Phase 2 hardcoding audit re-run: `test_hardcoding_audit_is_deterministic_and_pinned` passes with unchanged counts; `test_importing_and_running_kiro_analysis_does_not_change_aidlc_constants` and `test_kiro_analysis_has_no_aidlc_specific_literals_and_no_em_dash` pass.
5. Scheduled task: `test_kiro_task_stays_not_registered_disabled_and_unchanged` passes with `e16d429f...` unchanged; `kiro.json` stays `NOT_REGISTERED`, `enabled=false`.
6. Full Python suite, strict evidence guard, site tests. The evidence-guard and WP6 script-audit failures need their own human decisions (`script-classification.md`, WP7.1 items 2 and 4) and must not be fixed by the pin change.

### 4.3 Who approves

- Acceptance of Phase 1.1 content (instructions S, run-prompt text, schema fields): the human reviewer who accepts PR #19 (the repository owner; a named second approver is not recorded in the repository: UNKNOWN).
- The pin update itself: a human reviewer of the integration PR, after reading the checklist below. The agent that prepares the update must not be the one that signs off on it.

## 5. Risk: a hash update can hide a semantic break

A hash pin only says "these bytes". Replacing the hash with the new one makes the test pass for any content, including a change that breaks the AI-DLC contract (for example a rule that contradicts R.9, or one that the Gate does not enforce). The pin then gives false assurance. The only real check is a human reading of the diff against the contract. Section 2 already shows one such item (S.1 claims BLOCK enforcement the Gate does not have).

### 5.1 Semantic compatibility review checklist (fill in before updating the pin)

| # | Question | Evidence to attach |
| --- | --- | --- |
| 1 | Is the instruction diff additions only? Are sections A to R unchanged? | `git diff e2aea21 <P11> -- docs/ops/agentic-analysis-instructions.md` |
| 2 | Does any new rule contradict an existing rule (R.1 to R.9, quote limits, untrusted source text rules, no `human_review` writes)? | list per S rule |
| 3 | Does every new "the program checks / BLOCK" statement match real code at `<P11>` (Gate, publish-check, schema)? Name the function and call site or mark it NOT_ENFORCED | grep results |
| 4 | Is every field the instructions ask agents to write present in `schemas/agentic-analysis.schema.json` and `update-record-v2.schema.json`, optional, and with the same enum? (`aws_impact_class` 6 values, `basis_i18n`) | schema diff |
| 5 | Do the golden bundle and record hashes pass unchanged? | test output |
| 6 | Does the untrusted-text and injection behaviour stay the same (`test_adp_prompt_injection.py`)? | test output |
| 7 | Does `PROMPT_VERSION` need a bump because instruction content changed? Record the decision | decision |
| 8 | Does the run-prompt change alter run scope, caps (`session_cap` 3), enabled sources or the NOT_ENABLED rule? Is its source count true for `sources.json` at `<P11>`? | `sources.json` count |
| 9 | Does anything in S or in run-prompt refer to Kiro or to Phase 2 files? (At `8c82fd2`: only "every `kiro` run ends NOT_ENABLED", which matches Phase 2) | grep |
| 10 | Is the Kiro path still independent: no new import from `kiro_*` to `agentic`, `dual`, `workspace`, `analysis`, `quality` (other than the existing `kiro_scope` to `gate` chain)? | import list |
| 11 | Are the new referenced files (`packages/aidlc/glossary.json`) present and reviewed? | file list |
| 12 | Reviewer name, date, `<P11>`, old and new hashes recorded in a new ledger entry | evidence file |

If any of items 2, 3, 5, 6 or 10 fails, do not update the pin; return the finding to the Phase 1.1 owner.

## 6. Summary of findings

| Finding | Label |
| --- | --- |
| Phase 2 pins 5 files (3 code blobs, 2 docs) plus golden bundle and record hashes and the `kiro.json` sha256 | VERIFIED |
| Phase 1.1 changes 2 of the 5 pinned files (instructions, run-prompt); the 3 code blobs are unchanged | VERIFIED |
| `kiro.json` is unchanged by Phase 1.1 (`e16d429f...`) | VERIFIED |
| Phase 1.1 changes the AI-DLC output schema, which Phase 2 does not pin | VERIFIED |
| Instruction change is one appended section S (+37 lines, nothing removed) | VERIFIED |
| S.1 claims BLOCK enforcement by `phase11_findings`, which the unchanged Gate does not call | VERIFIED (code), semantic impact for the reviewer |
| Kiro analysis does not import or read the AI-DLC contract and stays table driven | VERIFIED |
| Golden bundle and record hashes stay valid after the merge | INFERENCE; NOT_EXECUTED |
| Pin must not be updated before Phase 1.1 acceptance | rule |
