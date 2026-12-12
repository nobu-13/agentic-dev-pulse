# Kiro Crew eligibility check (M3, T3.4)

- Checked: 2026-12-08, with read-only `gh api` GET requests (REST). About 10 requests in total.
- Scope: `kirodotdev/KiroCrew` only. Tags, Release metadata and repository files under Apache-2.0. Nothing else.
- Not legal advice. A human makes the final decision and enables any source.
- Labels: VERIFIED (read from the GitHub API on the check date), INFERENCE (derived from VERIFIED facts), UNKNOWN (not determined).

## 1. Result

| Item | Result |
|---|---|
| Crew tags, Release metadata and repository files | Determinable. ELIGIBLE candidates, as already recorded in `sources.json`. They stay `enabled=false`. |
| Crew Release Notes body | CONDITIONAL. Scope of Apache-2.0 for a Release object body is UNKNOWN. Not read. |
| Kiro official site (`kiro.dev` changelog, blog, docs) | Not determinable. Stays disabled. Not touched by this check. |
| Whole-Kiro coverage (IDE, CLI, web) | Not claimed. Crew is one Kiro product repository. |

## 2. Facts (VERIFIED)

| # | Fact | Endpoint used |
|---|---|---|
| 1 | The repository is public, not archived and not a fork. Default branch `main`. | `repos/kirodotdev/KiroCrew` |
| 2 | GitHub reports the license as `Apache-2.0`. A `LICENSE` file (11357 bytes) and a `NOTICE` file exist. `NOTICE` names Amazon.com, Inc. or its affiliates and the Apache License, Version 2.0. | `repos/kirodotdev/KiroCrew`, `contents/LICENSE`, `contents/NOTICE` |
| 3 | Git tags exist (first API page returned 30). Names include release candidates such as `v0.15.0-rc.6`. | `repos/kirodotdev/KiroCrew/tags` |
| 4 | Releases exist. Fields used: `tag_name`, `published_at`, `prerelease`, `draft`, `html_url`. Both prereleases (`v0.15.0-rc.*`) and stable releases (latest stable on the first page: `v0.14.3`) appear. | `repos/kirodotdev/KiroCrew/releases` |
| 5 | `CHANGELOG.md` and `README.md` exist in the repository root. | `contents/CHANGELOG.md`, `contents/README.md` |

Only fields 1 to 5 were read. No Release Notes body was read or stored. No file text was stored in the repository.

## 3. Reasoning (INFERENCE)

- Tags, Release metadata (version, date, URL, prerelease flag) and files in an Apache-2.0 repository are covered by the same basis already used for AI-DLC: GitHub REST API terms for access and the repository license for files. This is an inference, not a statement from the owner.
- Crew releases include release candidates. The package policy for Kiro is `UNDECIDED`: candidates with a prerelease flag stay `PENDING` with `PRERELEASE_POLICY_UNDECIDED` until a human decides. The AI-DLC decision (prereleases excluded from the MVP) is not applied to Kiro.
- Apache-2.0 does not grant trademark rights. Public pages must say the project is unofficial.

## 4. Not determined (UNKNOWN)

- Whether the Crew maintainers expect or accept automated tracking beyond what the license and GitHub terms say.
- Whether Release Notes bodies fall under Apache-2.0.
- Whether the Kiro official site feeds may be fetched automatically (see `docs/design/phase-1/m1/source-eligibility.md`, section 2.1). This check does not change that.

## 5. State after this check

- `sources.json`: unchanged. All 17 sources `enabled=false`.
- `packages/kiro/package.json`: all 10 Kiro sources listed, `whole_product_coverage=false`. A test checks that no Kiro official site source is eligible or granted.
- Kiro adapter behavior is tested on synthetic data only (`tests/adp/test_adp_kiro.py`). No real Crew collection was run. The first real data run is AI-DLC (T3.3).
- Enabling Crew sources needs a reviewed change to `sources.json` by a human (task T3.8 and H-1 cover the official site, not Crew; Crew enablement follows the same reviewed-PR rule as T5.3).

## 6. Product division (added by WP4)

Crew is treated as the `crew` division of the `kiro` package, with its own collection state and review eligibility. A COMPLETE Crew division does not make the package COMPLETE. See `docs/design/phase-1/quality-integration/kiro-product-division.md`. Eligibility results above are unchanged and all sources stay `enabled=false`.
