# Prompt and Quality Gate changes (FEAT-004: WP3, WP4, WP5)

Generated for the integrated content improvement task. The Dual-Agent method (Agent A, Agent B, Integration) is unchanged. The Publication Gate (`adp.publish_check`, `gate` publication rules) is **not** relaxed, no hash check was bypassed, no past evidence was modified, nothing is `HUMAN_APPROVED`, no external LLM API was called and no push was made.

## WP3: agent prompt

| Change | Where |
|---|---|
| New section R "Content rules" (evidence-first order of seven steps; a quote that exists does not make a FACT correct; INFERENCE kept with basis, premises, reasoning, scope and unverified items; Recommended Action classes official, conditional, method unconfirmed; strict handling of destructive operations, protection disabling and forced execution; no unknown commands, flags or values; AWS Developer Impact DIRECT/CONTEXTUAL/UNKNOWN without forcing a link; EN/JA consistency checklist; small contextual Technical Glossary; title and Summary rules; large-section rule; what the Quality Gate checks) | `docs/ops/agentic-analysis-instructions.md` (section R) |
| Agent and Integration prompts read section R, restate the order, the INFERENCE and action rules, the title rule and the unit rule | `docs/ops/scheduled-tasks/run-prompt.md`, `aidlc.json`, `kiro.json` (twins) |
| Integration requirements gain eight rules (order, INFERENCE parts, action classes, AWS classes, EN/JA checklist, titles and Summary, unit merge) | `src/adp/dual.py` `REQUIREMENTS` |
| Agent workspace brief names section R | `src/adp/workspace.py` |

The 12 semantic checklist items (SC1 to SC12) are unchanged because existing tests and recorded integration outputs pin them. The new checks are in section R and in `REQUIREMENTS`. Adding the requirements changes the integration-input requirements text (and so the Reproducible Input Manifest of a new run); manifests recorded earlier are historical evidence and are not rewritten.

## WP4: Quality Gate

`adp.quality` (rules, `CONTENT_RULES`, `content_findings`, `content_verdict`) and `adp.gate` (one check id per rule, `content.<code>`; `WARNING` severity that never changes the verdict; BLOCK ids are locked). The rules run for strict (prompt v3) records. `scripts/backfill_gate_rerun.py` reproduces gates made before these rules existed and passes `content_review: false` to `run_gate`; no other check is affected.

| Severity | Code (gate id `content.<code>`) | Meaning and limits |
|---|---|---|
| BLOCK (deterministic) | `EVIDENCE_REF_INVALID` | claim, guidance, Quick Summary or section map points at nothing |
| BLOCK | `QUOTE_MISMATCH` | `quote_sha256` differs from the excerpt; with official lines supplied, the excerpt is not in them (the quality-gate pass compared 116 quotes with the cached official lines: 0 mismatches) |
| BLOCK | `QUOTE_NOT_VERBATIM` | a QUOTE whose excerpt is a pipeline status line (TAG_META or RELEASE_META `...:status-and-date`) |
| BLOCK | `ENJA_CODE_TOKEN_SWAP` | both languages carry code tokens and none matches (placeholders, case and prose mentions are treated as equal) |
| BLOCK | `RELEASE_CLASS_WRONG` | Tag-only with a stable status or release wording in the title; Release with status unknown; Metadata-only title that reads like an analysis or, for Tag-only, a formal Release |
| BLOCK | `REQUIRED_INFO_MISSING` | missing title, summary, claim text in either language, claims, evidence |
| BLOCK | `TITLE_VERSION_ONLY` | analyzed title is only a version (with product name or stability word); Metadata-only has its own rule (`metadata_only_title_findings`): it must contain its version and may be version-centric |
| BLOCK | `EDIT_MARKER_INVALID` | `content_revision` present but `is_new_analysis` is not false, base digest missing, revised digest not the current digest, or human approval claimed |
| REVIEW (semantic candidate, distinct ids, `DANGER` prefix) | `DANGEROUS_RECOMMENDATION`, `PROTECTION_DISABLE_RECOMMENDATION`, `APPROVAL_GUARD_CONFLATION` | a recommending sentence (not a warning) that names a destructive step, a protection bypass, or offers an artifact-guard bypass in place of approval; negated sentences are skipped |
| REVIEW | `EXCEPTION_MISSING_CANDIDATE`, `CONDITION_MISSING_CANDIDATE` (the latter is the existing `quality.conditions`) | a cited quote states an exception or condition the claim does not show |
| REVIEW | `AWS_RELEVANCE_WEAK` | CONTEXTUAL_IMPACT lacks INFERENCE kind, basis, premises, reasoning, scope or unverified items (a missing AWS service name alone is not a finding) |
| REVIEW | `SUMMARY_MANDATORY_ACTION_MISSING` | a prohibition or must-sentence with code tokens, or a breaking change, is absent from the Summary and Quick Summary |
| REVIEW | `ENJA_SEMANTIC_CANDIDATE` | version, exit code, large number or dropped exception differs; glossary mistranslation with the English term present (synthetic CI as 同期的な CI) |
| REVIEW | `OVERCLAIM_CANDIDATE` | an INFERENCE or use case asserts equivalence, a guarantee or an unmeasured effect |
| WARNING | `UNNATURAL_TRANSLATION`, `CODE_NOTATION_DIFFERENCE`, `PIPELINE_TERM_EXPOSED`, `BOILERPLATE_REPETITION`, `TITLE_FORM` | style; never changes a verdict |

High false-positive rules stay REVIEW or WARNING. One-sided small numbers (`1 つ` against `one`) and a Japanese-only `ただし` are not flagged. A partial difference in code notation is a WARNING. `content_verdict` never reports a clean result while a BLOCK, a REVIEW or a safety-critical finding is open.

**Limits.** These checks are patterns. They do not show that an analysis is semantically correct. A REVIEW finding is a candidate for the independent semantic review; a problem the patterns cannot see (a wrong claim in fluent wording, a missed change, a wrong AWS reading) is not detected and goes to that review (`docs/ops/agentic-analysis-instructions.md`, sections F and R.9).

Regression tests: `tests/adp/test_adp_content_review_wp4.py` (v2.11.5 deletion advice, v2.1.4 Artifact Guard against approval, v2.12.0 compatibility-8 token swap, v2.1.6 synthetic CI, v2.11.2 over-claimed equivalence, Tag-only invalid QUOTE, Metadata-only valid title, legitimate EN/JA differences, grounded CONTEXTUAL_IMPACT, edited revision marker). With `quality.py`, `gate.py`, `agentic.py` and `dual.py` restored to their previous state 28 of the 29 tests fail.

Candidate fix caused by the new BLOCK rule: seven Tag-only candidates (v2.1.2, v2.1.4, v2.1.6, v2.1.7, v2.2.0, v2.3.0, v2.6.18) cited a pipeline status line as a QUOTE (`e2`). `quote_fix.py.txt` turned it into a LINK reference to the fixed tag commit (excerpt and quote hash removed) and recorded the edit in each `change-log.json`. Result of the pass over all 34 candidates: `quality-gate-after.md` and `.json` (BLOCK 0; 34 REVIEW_REQUIRED; the open REVIEW candidates, including the safety-critical ones, are listed there for the reviewer).

## WP5: complexity-aware analysis

`adp.agentic`: `assess_complexity`, `change_unit_worksheet`, `unit_worksheet_problems`, `lost_condition_problems`. It reuses the existing line and unit model of `build_chunks`. A normal bundle keeps the unchanged Agent A, Agent B and Integration flow and an unchanged integration input. A section of 20,000 characters or more (provisional), 60 or more change units, or high-risk wording together with 10,000 characters or 30 units is `UNIT_SPLIT`; the integration input then carries `complexity` and `change_units`. Units follow CHANGELOG headings and split only at bullet boundaries, never by character count; each unit keeps commit, evidence refs and the fields change, applicability conditions, exception conditions, severity, breaking-change flag, required action and unconfirmed items. No configuration item and no orchestration code were added (module constants only). Limited validation: `wp5-limited-validation.md` (agent-run comparison NOT_EXECUTED; credits NOT_MEASURED).
