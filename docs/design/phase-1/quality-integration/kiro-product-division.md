# Kiro product divisions inside the kiro package (WP4)

Status: IMPLEMENTED_PENDING_HUMAN_REVIEW. No human approval is recorded. Labels: VERIFIED (observed in this repository or a test run), INFERENCE, UNKNOWN, NOT_EXECUTED.

## 1. Decision (first candidate)

Kiro Crew is a division of the single `kiro` package, not a separate package. Divisions: `ide`, `cli`, `web`, `crew`, `powers`. Only `crew` is verified in this phase. The other four are declared, required for the package, and have no source mapped, so they report `NOT_COVERED`.

Why a division and not a package: the product Kiro is one subject for readers and Crew is one of its parts. A second package would let "Crew COMPLETE" be read as "Kiro COMPLETE" and would split one product page. The risk of the division design is the same misreading inside one package, so the package state is derived separately and can only be lowered (section 4).

Alternative not chosen: a `kiro-crew` package. It is simpler for the existing Gate but hides the missing divisions. It stays available if a human later prefers it. This is not decided here.

## 2. Requirements

| ID | Requirement |
|---|---|
| R1 | Package scope is stated apart from division scope. `whole_product_coverage` stays `false`. |
| R2 | Each division declares `required_for_package` and `verified_in_phase1`. |
| R3 | Source availability (enabled, disabled, none mapped) is reported per division. |
| R4 | Each division has its own collection state, computed with the unchanged `collection.completeness` over the division's sources only. A division with no source is `NOT_COVERED`. |
| R5 | The package collection state is computed over all sources, then lowered to `COLLECTION_PARTIAL` if it is `COMPLETE` while any required division is not `COMPLETE`. It is never raised. |
| R6 | Review eligibility is a per update flag, separate from every state above. It is not a publish permission and not an approval. |
| R7 | The Completeness Gate (`collection.completeness`, `plan.verify_plan`, `gate.run_gate`) is not relaxed. Records with a non-COMPLETE package state are still BLOCKed. |
| R8 | No `kiro.dev` source is enabled. A verified division may not contain a `kiro.dev` source. |
| R9 | No human approval is recorded by this feature. |

## 3. Acceptance criteria

| ID | Criterion | Test (`tests/adp/test_adp_division.py`) |
|---|---|---|
| A1 | Crew sources OK: crew division COMPLETE, package not COMPLETE. | `test_crew_ok_division_complete_but_kiro_package_not_complete` |
| A2 | All sources OK but a required division is not covered: package is `COLLECTION_PARTIAL`. | `test_all_sources_ok_but_required_division_not_covered_downgrades_to_partial` |
| A3 | Package is COMPLETE only when every required division is COMPLETE. | `test_package_complete_only_when_every_required_division_is_complete` |
| A4 | A division can be COMPLETE while the package is not. | `test_division_complete_is_independent_of_package_failure` |
| A5 | A disabled required division source shows in division availability, division state and package state. | `test_disabled_required_division_source_is_reflected_in_division_and_package` |
| A6 | A failed package state is not raised by the division layer. | `test_apply_never_upgrades_a_failed_state` |
| A7 | A Crew update is review eligible while `publishable` is false, and the Gate still BLOCKs its record. | `test_plan_only_crew_updates_reviewable_but_not_publishable`, `test_gate_still_blocks_records_while_package_not_complete` |
| A8 | Packages without `divisions` behave as before. | `test_package_without_divisions_is_unchanged`, the existing suite |
| A9 | Bad division config is rejected (shared source, unknown division, unassigned source, official site source in a verified division, no required division). | `test_division_validation_rejects_bad_config` |
| A10 | `sources.json` stays all `enabled=false`; Crew is enabled in memory only. | `test_real_registry_unchanged_and_kiro_dev_stays_disabled` |

## 4. Design

Config (`packages/kiro/package.json`):

- `divisions.<id>`: `required_for_package`, `verified_in_phase1`, `source_ids`, `note`.
- `package_wide_source_ids`: sources that no single division owns (the `kiro.dev` feeds, docs, and the generic GitHub sources). They count in the package state through the unchanged completeness rule and belong to no division.
- Every source id is in exactly one division or in `package_wide_source_ids` (validated in `package.validate_package` through `division.validate_divisions`).

Code (`src/adp/division.py`):

- `evaluate(cfg, collection, reg)` returns an `adp-division-report/v1` object: package scope, package wide sources, per division {scope, sources, `source_availability`, `collection_state`, `review_eligible`}, `base_package_state`, `package_state`, `blocking_divisions`, `package_complete`.
- `apply(cfg, collection, reg)` sets `collection.state` to the report's package state. This is the only mutation and it only lowers `COMPLETE` to `COLLECTION_PARTIAL`.
- `update_review(report, plan)` gives per NEW or CONTENT_UPDATE update: `divisions`, `review_eligible`, `publishable` (true only if the package is COMPLETE and the update is eligible).
- Called from `pipeline.plan_only`, `pipeline.run_package` and `agentic.prepare` right after collection. Reports are in `plan-summary.json`, `run-summary.json` (+ `division-report.json`) and `prepare-summary.json`.

Independence of the six items:

| Item | Source of truth |
|---|---|
| Package scope | `package.json` (`whole_product_coverage`, `required_divisions`) |
| Division scope | `divisions.<id>.required_for_package / verified_in_phase1` |
| Source availability | outcome status of the division's sources (DISABLED or not) |
| Division collection state | `collection.completeness` over the division's outcomes, or `NOT_COVERED` |
| Package collection state | `collection.completeness` over all outcomes, then lowered by missing required divisions |
| Review eligibility | division COMPLETE and verified, per update |

Why the Gate is unchanged: it recomputes completeness from `plan.json`. The lowered package state flows into `plan.json`, so the Gate sees `COLLECTION_PARTIAL` and BLOCKs records through its existing `completeness.failed` check. Nothing in `gate.py`, `plan.py` or `collection.py` was edited.

## 5. Current state (VERIFIED)

- Real registry, no local enable: `kiro` package state `NOT_ENABLED` (all 17 sources disabled).
- Real registry, Crew sources enabled in memory with `--local-enable --max-pages 1` (read only `gh api` GET, nothing written to `sources.json`): package state `NOT_ENABLED`, crew `COLLECTION_PARTIAL` (page cap 1 is not exhaustive, so not COMPLETE), `ide/cli/web/powers` `NOT_COVERED`, `package_complete` false. This was run once on the check date and the content is REPORTED data, not stored.
- Synthetic data: crew COMPLETE with review_eligible true, package not COMPLETE (A1).

## 6. Not decided (UNKNOWN)

- Whether `kiro.dev` sources may ever be enabled (H-1). Until then the package cannot reach COMPLETE and no Kiro record can pass the Gate.
- Which sources would cover `ide`, `cli`, `web`, `powers`, and whether all five stay required. A human decides the package definition.
- Whether a Crew only publication path (reviewed outside the Gate) is wanted. Not built. `review_eligible` only marks what a human could review.
- Real-world Crew collection beyond the one page read above: NOT_EXECUTED.

## Pre-acceptance confirmation (unchanged decision)

The division scheme above is kept as is. IDE, CLI, Web, Crew and Powers stay divisions inside the single `kiro` package, and only Crew is verified. The Completeness Gate for the whole Kiro package is not weakened: a healthy Crew division never makes the `kiro` package COMPLETE (`test_crew_ok_division_complete_but_kiro_package_not_complete`). The Kiro Scheduled Task is not registered (`docs/ops/scheduled-tasks/kiro.json` stays `NOT_REGISTERED`, `enabled` false). No human approval is recorded here.

## Operational readiness (WP4): sources per division, options, recommendation

Status: IMPLEMENTED_PENDING_HUMAN_REVIEW. Recommendation only; no human decision is recorded (HUMAN_APPROVED not set). Sources of truth: `docs/design/phase-1/m1/source-eligibility.md` (checked 2026-12-08), `sources.json`, `packages/kiro/package.json`. No `kiro.dev` page was fetched or probed for this section. Where those documents do not say, the field is UNKNOWN.

### Decision kept

Kiro stays one package with five divisions (IDE, CLI, Web, Crew, Powers). Splitting a division into its own package is not needed. Kiro Crew is one division and is never presented as all of Kiro (`whole_product_coverage` false, `NOT_COVERED` for the four other divisions).

### Source table (all 10 `kiro` sources have `enabled=false`; VERIFIED in `sources.json`)

| Source id | Division | Fetch method | Terms and eligibility | Update frequency | What it gives | Use for analysis |
|---|---|---|---|---|---|---|
| `kiro-crew-git-tags` | crew | GitHub REST API (`repos/kirodotdev/KiroCrew/tags`), REQUIRED | Apache-2.0 repository, GitHub API terms. ELIGIBLE candidate; permission GRANTED is agent-proposed, not human-verified | UNKNOWN (no schedule documented). Latest tags observed 2026-12-07 (REPORTED, eligibility doc C5, C6) | tag name, commit | Yes, as facts (version existence) |
| `kiro-crew-release-meta` | crew | GitHub REST API (`.../releases`), REQUIRED | same; metadata only | UNKNOWN; same observation. 21 stable and 79 pre-release in the first 100 releases; whether more exist is UNKNOWN (C6) | version, date, URL, pre-release flag | Yes. Pre-release policy is UNDECIDED, so rc tags stay PENDING |
| `kiro-crew-git-files` | crew | GitHub REST API (`contents/CHANGELOG.md`, README, docs), AUXILIARY | Apache-2.0. ELIGIBLE candidate; third-party files (fonts, `THIRD-PARTY-NOTICES`, `website/`) excluded; per-file license of `docs/` UNKNOWN | UNKNOWN. `CHANGELOG.md` head (0.15.0) did not match the latest stable release (v0.14.3) on the check date (C7) | changelog lines, README | Yes, with the 200/1,500 character quote standard |
| `kiro-crew-release-notes` | crew | GitHub REST API, AUXILIARY | CONDITIONAL; whether Apache-2.0 covers Release Notes bodies is UNKNOWN | UNKNOWN | body text (up to about 54,000 characters per release, C8) | **No** until a human confirms the condition |
| `kiro-changelog-feed` | package-wide (covers IDE, CLI, Web, Crew and Powers entries in principle; INFERENCE) | Official RSS/Atom, REQUIRED | CONDITIONAL. AWS Site Terms apply; whether they cover machine fetching is UNKNOWN. Needs written permission or a documented human decision (H-1). Feed `Cache-Control: max-age=3600` (F14) | UNKNOWN (feed cache hint only). Self-imposed: 1 request per run | title, date, category, short description | **No** until H-1 |
| `kiro-changelog-page` | package-wide | Web page (HTML), REQUIRED | CONDITIONAL, same as the feed | UNKNOWN | entry body | **No** until H-1 |
| `kiro-blog-feed` | package-wide | Official RSS/Atom, AUXILIARY | CONDITIONAL; adoption DEFER (not needed for MVP) | UNKNOWN | title, short description | **No** |
| `kiro-docs` | package-wide | Web | EXCLUDED (no update feed, `robots.txt` disallows `/docs/*.md`, license UNKNOWN) | UNKNOWN | - | No |
| `kiro-github-issues` | package-wide | GitHub REST API (`kirodotdev/Kiro` issues) | EXCLUDED (third-party posts, no license) | UNKNOWN | - | No |
| `kiro-github-other` | package-wide | GitHub REST API (`powers` and others) | EXCLUDED (`powers`, `Kiro` have no license, VERIFIED in the eligibility doc) | UNKNOWN | - | No |

Collected today: nothing (all disabled). Collectable after a human enables sources: only the three Crew sources above (ELIGIBLE candidates). Not collectable: IDE, CLI, Web and Powers have no source mapped. Their only realistic route is the changelog feed and page, which wait for H-1. `kirodotdev/Kiro` has no Release or Tag and `powers` has no license (eligibility doc, VERIFIED on 2026-12-08, not an exhaustive survey of the organization). The manual registration path (D) is allowed in principle, but publishing summaries of Kiro content stays an open condition (eligibility doc 3.4).

### Division coverage (separate from package completion)

| Division | Source mapped | Could be collected | State today |
|---|---|---|---|
| crew | 4 | 3 sources (Release Notes body excluded) | verified on synthetic data; one real read-only page earlier, not stored |
| ide, cli, web | 0 | only via `kiro.dev` feed or page (H-1) | `NOT_COVERED` |
| powers | 0 | no eligible source known (UNKNOWN) | `NOT_COVERED` |

The package state is `COMPLETE` only when every required division is `COMPLETE`. A healthy Crew division never makes the `kiro` package complete, and the missing divisions must be named wherever Kiro results appear.

### Options

| | A. AI-DLC first | B. Kiro in stages from the available divisions | C. Start only when Kiro as a whole and AI-DLC are both ready |
|---|---|---|---|
| What runs | Only `aidlc` task and sources (all AI-DLC sources needed are ELIGIBLE, GRANTED agent-proposed). Real analysis already exists for v2.11.5 and v2.11.4 | AI-DLC plus the Crew division. Later divisions are added when a source exists | Nothing until both packages can reach `COMPLETE` |
| Dependence on third-party permission | None | None for Crew; IDE, CLI, Web wait for H-1 | Needs H-1 or a package redefinition |
| Gate effect | Unchanged | Kiro package stays `COLLECTION_PARTIAL`, so the unchanged Gate BLOCKs every Kiro record. A Crew PR needs either a human package redefinition (Crew-only scope) or a Crew-only publication path, neither of which exists | Unchanged |
| Operating noise | None for Kiro (task not registered) | A registered Kiro task would report NOT COMPLETE daily unless the definition changes | None |
| Misreading risk | Low | Highest: "Crew" read as "Kiro". Mitigated by division labels, not removed | Low |
| Real-world feedback | Starts early, one package | Starts early, two packages, with caveats | None until the blocker clears |
| Meets MVP completion or Public Beta condition | No | No | Yes, when reached |

### Recommendation (INFERENCE; a human decides)

**Run A first.** Reasons: it is the only option whose required sources are all eligible without waiting for an external answer, it does not touch the Gate, and it produces operating experience (review, PR, correction, credit records) that B and C will reuse. State plainly everywhere that A does not satisfy the MVP completion condition or the Public Beta start condition.

**Prepare B as the next step, not run it yet.** B needs two human decisions first: (1) whether the `kiro` package is redefined as Crew-scope for early operation or keeps all five divisions required; (2) the pre-release policy for Crew rc tags. Without (1) every Kiro update is BLOCKed by design. Division reports already separate Crew from the package, so no code change is needed to start B after those decisions.

**C is the end state** for the MVP completion condition, not a starting plan: waiting for it would postpone all operation behind an answer whose timing is UNKNOWN.

Open for a human: H-1 (kiro.dev), package definition, pre-release policy, whether Crew-only publication is wanted. None is decided here, and no source is enabled.

### Adding a new package (for example AWS)

The checklist is in the runbook hub, `docs/ops/scheduled-tasks/README.md` ("Adding a new package"). The common modules carry no per-package logic; `tests/adp/test_adp_extensibility.py` pins this and loads a synthetic package from a temporary directory.

### Package-specific names in common modules (VERIFIED by grep of `src/adp`, `schemas/`, `site/src`)

No `aidlc` name in `src/adp` logic (only the CLI usage docstring). No branch on a package id. Kiro-named items in common code: `division.KNOWN_DIVISIONS` (the five Kiro divisions), `package.OFFICIAL_SITE_HOSTS = ("kiro.dev",)`, the `kiro-agent` identity of the analysing agent (`agentic.py`, `gate.py`, schema; this is the agent, not a package), and the `"kiro.dev"` entry in `agentic.FORBIDDEN_SOURCE_MARKERS`, which is matched against source ids and so never matches (harmless, because eligibility and method filters still apply). `agentic.py` and the analysis schema use AWS wording (`aws_developer_impact`, AWS impact classification); that is the project-wide analysis contract, not a package setting, but a package with a different audience would need that contract revisited. `site/src/lib/load.ts` defaults to an AI-DLC evidence preview path (local preview only). These are small and not changed; they are the places to touch for a package with divisions or another official-site host.
