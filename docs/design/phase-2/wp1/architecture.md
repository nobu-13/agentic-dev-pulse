# Kiro pipeline architecture

Status: DESIGN_ONLY_NOT_APPROVED (corrected in WP1.1, see `../wp1-1/reuse-consistency-audit.md`). Flow reuses Phase 1: collect, inventory, divide, plan, input manifest, Agent A, Agent B, Integration, quality gate, human review package, publish contract. Kiro-specific changes are listed per stage; classes come from `reuse-matrix.json`.

| Stage | Kiro change | Class |
|---|---|---|
| Source adapter | New HTML-page adapter (PERMITTED_WEB) and real-host feed support, both gated on source `enabled`, H-1 state, robots and 1 request per run | NEW_REQUIRED |
| Pinning | Pin by content hash plus fetched-at and ETag instead of Git commit | EXTEND |
| Input manifest | Accept non-Git pins; no CHANGELOG.md assumption | EXTEND |
| Agent A/B prompts | Kiro analysis axes below; `agentic.py` forbids sources containing kiro.dev, so the marker rule is replaced by a per-source permission check | EXTEND |
| Integration | Title form is data-driven (dual.py:89 fixes "AI-DLC"); schema and checks unchanged. Reclassified from REUSE_AS_IS to EXTEND in WP1.1 | EXTEND |
| Quality Gate | Existing checks unchanged; additive scoped-declaration mechanism (wp1-1/completeness-design.md). Reclassified to EXTEND in WP1.1 | EXTEND |
| Collection, publication contract, run state | unchanged | REUSE_AS_IS |
| Plan | No branch for `release_status` unknown or version None in `plan.py` (WP2b code reading); not confirmed as reusable until a WP4 test with a versionless unknown entry passes | UNKNOWN |
| UI (division filter, coverage banner, fact/insight labels) | site changes in WP7 | EXTEND |
| Source Registry, Schema | additive fields (robots_status, endpoint_verified, typed fact/insight, unclassified); reviewed edits | EXTEND |
| Inventory | non-Git inventory; AI-DLC defaults parameterized | EXTEND |
| Division, Canonical Key, Update ID, Content Hash | `unclassified`, per-entry identity, date-slug IDs, non-Git hash input (see wp1-1/dedupe-design.md) | EXTEND |
| Evidence | non-Git pinning and WEB evidence references | EXTEND |
| Human Review Package, Backfill, Scheduled Task | Kiro-specific scripts and non-Git backfill keys; task stays NOT_REGISTERED | EXTEND |

## Kiro analysis axes (INFERENCE, to be tuned in WP5)

1. What changed for the user (feature, default, removal).
2. Behavior or default changes that may break existing use (the observed changelog separates these explicitly, VERIFIED).
3. Security and trust changes (permissions, sandbox, approvals).
4. Product division and related products.
5. Required action or migration.
6. Availability: platform, plan, preview or GA.
7. Relation to spec-driven development workflows (relevance to this tracker's audience, agent insight only).

## Official fact versus agent insight

Each output field is typed `OFFICIAL_FACT` (a statement traceable to the source text, with source URL and anchor) or `AGENT_INSIGHT` (interpretation, impact, advice). The record schema keeps them in separate sections. The UI labels insight as unofficial. A fact field without a source anchor fails the gate. Agent B reviews that no insight is stated as fact.

## Retained controls (VERIFIED as existing, unchanged)

- Quote limit 200 chars, no full reproduction, no full translation, no images, no raw HTML in repo.
- Prompt-injection handling: source text is data; the bundle wraps it and agents are told to report embedded instructions.
- Bilingual output (en, ja) with the existing checks.
- Evidence: every run writes evidence with hashes; human review package before publication.

## Permission gate (new)

Before any fetch or AI input, a check reads the registry entry: `enabled`, robots ALLOWED, and all four permissions (automation, processing, publication, redistribution) each resolved separately for that source and stage. A permission value changes from UNCONFIRMED to PERMITTED only with recorded evidence of a rights basis (written confirmation from the rights holder, or a verified license text that governs that exact source), and the basis must name the stage it covers. A human decision to accept risk never changes a value. H-1 is UNAPPROVED. A basis for one stage does not imply another stage. Failure stops with a named code. The gate is code (WP2) so it cannot be skipped by prompt.
