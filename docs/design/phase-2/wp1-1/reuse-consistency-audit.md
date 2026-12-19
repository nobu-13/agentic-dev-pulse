# Reuse consistency audit (WP1.1)

Status: DESIGN_ONLY_NOT_APPROVED. Source of truth for the class: `../wp1/reuse-matrix.json` (21 capabilities). Compared with `../wp1/architecture.md`, `../wp1/work-packages.md` and `../wp1/acceptance-criteria.md`, after the corrections listed in section 3.

## 1. The contradiction found

`reuse-matrix.json` classed Integration as REUSE_AS_IS while its own gap said the shared prompt wording in `src/adp/dual.py` (title form at line 89, CHANGELOG and AWS wording at lines 85 and 108) must change. A class of "as is" and a required code change cannot both hold. Architecture already listed "Integration" as EXTEND, and the final report counted it as REUSE_AS_IS. Resolution: Integration is EXTEND (the label that already exists in the class set, so no new class name). The schema `dual-integration.schema.json` and `integration_checks.py` remain unchanged and are reused as they are.

A second case of the same kind: WP1.1 adds a scoped-declaration mechanism to the completeness gate (`completeness-design.md`). That changes gate behavior, so Quality Gate moves from REUSE_AS_IS to EXTEND. Existing checks are not loosened.

Plan was left REUSE_AS_IS in WP1.1 with a stated condition. WP2b read the code and the condition is not met: `src/adp/plan.py` `build_plan` has no branch for `release_status` unknown or for version None. Such a candidate (default `unknown` set at `src/adp/adapters.py:472`) falls to the generic branch and becomes NEW (or CONTENT_UPDATE). The Gate blocks it only later at `src/adp/gate.py:289` (`review.unknown_status`), and `policy.release_status` at `gate.py:219` covers only draft and prerelease. No test in `tests/adp/test_adp_plan.py` covers a versionless unknown entry (grep, VERIFIED). Behavior is NOT_EXECUTED. REUSE_AS_IS is therefore not confirmed and Plan is UNKNOWN until a WP4 test with a versionless unknown entry confirms it (then REUSE_AS_IS or EXTEND).

## 2. Consistency table (after correction)

Class values: R = REUSE_AS_IS, E = EXTEND, N = NEW_REQUIRED. "WP v1" is the first package in `../wp1/work-packages.md` that names the capability as a target or an explicit reuse; "WP v2" is the package in `work-packages-v2.md`. "Acc" is the acceptance criterion that measures it.

| # | Capability | Matrix class | Architecture.md | WP v1 | WP v2 | Acceptance | Consistent |
|---|---|---|---|---|---|---|---|
| 1 | Source Registry | E | row added in WP1.1 (registry, schema) | WP2 | WP2 | P2-1 | yes |
| 2 | Schema | E | row added | WP2 (sources), WP7 (record) | WP2, WP7 | P2-2 (AI-DLC ids and hashes unchanged), P2-7 (anchor field) | yes (acceptance fixed in WP2b) |
| 3 | Adapter | N | Source adapter row (N) | WP3 | WP3 | P2-1, P2-4 (403/429 stop), P2-5 | yes (P2-4 added in WP2b) |
| 4 | Collection | R | flow, unchanged | WP3 (reuse) | WP3 | P2-6 | yes |
| 5 | Inventory | E | row added | WP4 | WP4 | P2-15 (added) | yes (criterion added) |
| 6 | Division | E | row added | WP4 | WP4 | P2-6 | yes |
| 7 | Canonical Key | E | row added | WP3 | WP3 | P2-3 | yes |
| 8 | Update ID | E | row added | WP3 | WP3 | P2-2, P2-3 | yes |
| 9 | Content Hash | E | row added | WP3 (was listed as reuse) | WP3 | P2-2 | yes (v1 wording fixed to Extend) |
| 10 | Plan | U (UNKNOWN, WP2b) | flow, UNKNOWN row | WP4 (reuse) | WP4 (confirming test) | P2-8 | yes, class changed in WP2b |
| 11 | Evidence | E | Pinning row and Evidence row | WP4 | WP2b (storage foundation), WP4 | P2-9 (quote limit), P2-16 (storage rule) | yes (v1 reuse list fixed; acceptance fixed in WP2b) |
| 12 | Input Manifest | E | Input manifest row (E) | WP4 | WP4 | P2-2 | yes |
| 13 | Agent A/B | E | Agent A/B/prompts row (E) | WP5 | WP5 | P2-7, P2-13 (added) | yes |
| 14 | Integration | E (was R) | Integration row (E) | WP5 | WP5 | P2-13 (added) | yes after fix |
| 15 | Quality Gate | E (was R) | Quality Gate row (E, added) | none (was "reuse") | WP4 | P2-6, P2-14 (added) | yes after fix |
| 16 | Human Review Package | E | row added | WP8 (listed as reuse, no target) | WP8 | P2-10 | yes (WP8 target added) |
| 17 | Publication Contract | R | unchanged | WP7 (reuse) | WP7 | P2-10 | yes |
| 18 | Backfill | E | row added | WP6, WP8 (listed as reuse, no target) | WP6 target, WP8 run | P2-11 (added) | yes (WP6 target added) |
| 19 | Run State | R | unchanged | WP6 | WP6 | P2-4 | yes |
| 20 | UI | E | UI row (E) | WP7 | WP7 | P2-12 (added) | yes |
| 21 | Scheduled Task | E | row added | WP6 | WP6 | P2-15 (added) | yes |

Counts after correction: REUSE_AS_IS 3 (Collection, Publication Contract, Run State), EXTEND 16, NEW_REQUIRED 1, UNKNOWN 1 (Plan, WP2b). Total 21. (WP1: 6, 14, 1. After WP1.1: 4, 16, 1.) In the table "U" means UNKNOWN.

## 3. Corrections made in place

| File | Change |
|---|---|
| `../wp1/reuse-matrix.json` | Integration and Quality Gate class to EXTEND with a `wp1_1_change` field and updated gap text; summary note with counts |
| `../wp1/architecture.md` | Integration marked as reclassified; Quality Gate row; rows for the capabilities that were missing from the stage table; status line |
| `../wp1/work-packages.md` | Reuse lines for WP3, WP4, WP5, WP6, WP7 and WP8 say which items are extended; targets added for Backfill (WP6) and the Kiro review-package script (WP8); pointer to v2 |
| `../wp1/acceptance-criteria.md` | P2-11 to P2-16 added so every EXTEND capability has a measure |
| `../wp1/final-report.md` | counts and review state corrected |

WP2b corrections: Plan class REUSE_AS_IS to UNKNOWN (section 1, row 10, counts, `reuse-matrix.json` `wp2b_change`, `architecture.md`, `work-packages.md`, both final reports). Acceptance column fixes: row 11 Evidence is measured by P2-9 (quote limit) and P2-16 (storage rule); row 2 Schema is P2-2 and P2-7 (P2-7 alone measured only the anchor field); row 3 Adapter adds P2-4 (403/429 stop is adapter behavior). All other rows were checked against P2-1 to P2-16 and match.

## 4. Rule to keep it consistent

A capability is REUSE_AS_IS only if no file in `src/`, `schemas/`, `site/` or `scripts/` that implements it must change for Kiro. If any such file changes (even additively), the class is EXTEND. A later check (human or script in a docs review) compares the class column of this table with `reuse-matrix.json`.

## 5. Residual

The exact set of files touched by Collection wiring (tracked under Adapter) remain to be confirmed in code in WP3 and WP4. Plan versionless handling is confirmed only by a WP4 test (see section 1). Not run: no code was changed in WP1.1 or in this WP2b docs fix.
