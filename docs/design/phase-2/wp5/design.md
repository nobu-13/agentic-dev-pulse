# WP5 design: Kiro common analysis foundation

Status: IMPLEMENTED_PENDING_REVIEW. Synthetic data only. No model call, no network.

## 1. Scope and files

New: `src/adp/kiro_analysis.py`, `schemas/kiro-analysis.schema.json`, `tests/adp/test_adp_wp5_analysis.py`, `tests/adp/test_adp_wp5_carryover.py`.
Edited (minimal): `tests/adp/test_adp_extensibility.py` (allow-list gains `kiro_analysis.py`), `src/adp/kiro_scope.py` (carry-over fix, section 8).
Not edited: `agentic.py`, `analysis.py`, `dual.py`, `docs/ops/agentic-analysis-instructions.md`, `docs/ops/scheduled-tasks/run-prompt.md`, any AI-DLC data.

## 2. Analysis axes (data table `AXES`)

feature_overview, technical_change, developer_experience, agentic_engineering_impact, aws_development_impact, security, ci_cd, compatibility, limitations, availability_status (GA / Preview / Unknown), conditions_of_use, practical_usage. Each has an English and Japanese label. Every axis must be covered by at least one statement; an axis with nothing in the sources is an UNKNOWN statement (`AXIS_MISSING` otherwise).

## 3. Statement types

| Type | Anchor | Other rule |
|---|---|---|
| SOURCE_FACT | at least one Evidence Anchor | `UNANCHORED_FACT` otherwise (fails 100%) |
| TECHNICAL_INTERPRETATION | at least one anchor | `basis` required, origin AGENT_INFERENCE |
| ORIGINAL_INSIGHT | optional | `basis` required, may not be worded as source fact, origin AGENT_INFERENCE |
| UNKNOWN | none allowed | `unknown_reason` from a fixed list |

An Evidence Anchor is `{anchor_id, source_id, locator, quote}`. The quote is verbatim from the named source in the input bundle.

## 4. No unsupported content

A version number, an AWS style region id or a performance figure (percent, multiple, milliseconds, seconds) in a statement must appear in the quotes of the anchors that statement cites (`UNSUPPORTED_SPECIFIC`). A backticked feature name or an entry in `terms` must appear in those quotes (`UNSUPPORTED_FEATURE`). A URL must come from the bundle (`URL_NOT_IN_BUNDLE`). GA or Preview needs a SOURCE_FACT on `availability_status` whose anchor holds exactly that marker; both markers present means `AVAILABILITY_CONFLICT`; anything else is UNKNOWN. These are string checks, not a semantic proof; see residual risks in the evidence summary.

## 5. Data-driven Agent A, Agent B and Integration

`AGENT_PROFILES` (selection rule and optional insight axis), `AXES` (keywords) and `INTEGRATION_RULES` (classification to action, class names from `adp.dual.CLASSES`) are tables. Prompts are built from them (`agent_prompt`, `integration_prompt`). `stub_agent` and `integrate` are deterministic stand-ins used only to test contracts. A contradiction or unresolved axis becomes UNKNOWN; there is no vote.

## 6. Japanese and English from common data

One document holds `text.en` and `text.ja` per statement. `render(doc, lang)` is a view that generates nothing. `check_rendered_pair` compares two independently produced views: statement ids, axis, type, origin, anchor ids, anchors, availability, number tokens and script of the text.

## 7. Injection and the 200 character quote limit

Source text is data. `injection_flags` marks phrases (ignore instructions, role change, secret request, run command, scope override) for the review package; the stub agents skip flagged sentences and never act on them. Output validation fails closed on unknown keys, wrong bundle, non synthetic documents, unknown axes and sources outside the bundle. Whether a real agent resists injection is NOT_EXECUTED here (no model is called).

Quote limit boundary (`QUOTE_LIMIT_BOUNDARY`, `quote_limit_report`):

| Automatic | Human review |
|---|---|
| each quote at most 200 characters | whether a short quote is still the essential part of the work |
| quote is verbatim in the named source | whether several quotes together reassemble a substantial part |
| no analysis text holds a verbatim run over 200 characters of a source | whether a paraphrase or translation is too close |
| 1500 character total, no duplicate quote | fairness for the purpose under the source terms |
| a quote covering most of a long source is flagged `QUOTE_COVERS_MOST_OF_SOURCE` | any legal conclusion (200 is an operating standard, not a safe harbor) |

## 8. Carry-over from the WP4 review

`kiro_scope.report_matches_plan` returns `REPORT_SOURCE_IN_MULTIPLE_DIVISIONS` when one source is listed under more than one division. Regression tests: `tests/adp/test_adp_wp5_carryover.py`. WP4 evidence files are unedited.

## 9. AI-DLC compatibility

The three shared modules are pinned by git blob sha, the two prompt documents by sha256, and a golden analysis bundle and record built through `agentic.prepare` and `build_record_from_output` are pinned by sha256. See `hardcoding-audit.md` for the audit.
