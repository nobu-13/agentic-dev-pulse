# Source coverage design (Phase 1.1 WP2, reusable for Phase 2)

Status: PROPOSAL_ONLY. No source is enabled by this work. `sources.json` and the registry are unchanged.

Files:

- `assessment.json`: the 13-point check list for each source kind, with a cited terms page for every OK or FAIL, the resulting class, and the sources needed for each open finding. Schema: `schemas/source-coverage.schema.json`.
- `registry-proposal.json`: disabled proposal entries. The registry does not read this file.
- Code: `src/adp/source_coverage.py` (`classify`, `usable`, pinned observation builders, `quote`, `detect_change`, `resolve`). Tests: `tests/adp/test_adp_source_coverage.py`, synthetic data only.

## Classes

| Class | Meaning |
| --- | --- |
| ELIGIBLE | Every check is OK with a cited terms page. Still needs a human to enable it. |
| CONDITIONAL | No failure and no unknown, but at least one condition is open (for example a per-path license check). |
| INELIGIBLE | At least one check fails (for example third-party text with no license). |
| UNKNOWN | At least one check cannot be answered from published terms, or an OK has no cited page. UNKNOWN ranks above CONDITIONAL. |

## Result (checked 2026-12-11)

| Source | Class | Deciding reason |
| --- | --- | --- |
| CHANGELOG at pinned commit (reference, already enabled) | ELIGIBLE | MIT-0 covers repository files. The license is not carried to any other row. |
| GitHub Release notes body | UNKNOWN | A Release body is not a repository file. No statement says MIT-0 covers it. GitHub public visibility is not a grant. |
| README at pinned commit | CONDITIONAL | Root MIT-0 applies. Nested directories need a per-path license check. Version must be the tag commit. |
| Official docs site | INELIGIBLE (as version evidence) | No tag or commit mapping and no reproducibility. License and terms UNKNOWN. kiro.dev robots.txt disallows `/docs/*.md`. |
| Implementation at pinned commit | CONDITIONAL | Same license reading as README. Code reading is an inference and needs a reviewer. |
| Issue / PR text | INELIGIBLE | Authors own their text (GitHub ToS section D). No license on `kirodotdev/Kiro`. Personal information (AUP section 8). |

## Terms read

- [GitHub Terms of Service](https://docs.github.com/en/site-policy/github-terms/github-terms-of-service), effective 2026-04-27: section H (API Terms: abuse, token sharing, no spam use), section D (content ownership), section G.
- [GitHub Acceptable Use Policies](https://docs.github.com/en/site-policy/acceptable-use-policies/github-acceptable-use-policies): section 7 (API collection is not scraping; archival and open-access research uses), section 8 (personal information), section 9 (excessive use).
- [REST API rate limits](https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api): 60 per hour unauthenticated, 5,000 per hour authenticated, secondary limits of 100 concurrent requests and 900 points per minute.
- Repository licenses through the REST API: `awslabs/aidlc-workflows` MIT-0, `kirodotdev/KiroCrew` Apache-2.0, `kirodotdev/Kiro` none (license API returns 404).
- [AWS Site Terms](https://aws.amazon.com/terms/): the fetch tool returned no readable text on the check date, so no clause was confirmed. Everything resting on it stays UNKNOWN until a human reads it.

## Conflict resolution

`resolve(topic, statements, required_kinds, negative)` takes one statement per source kind with a `usable` flag.

1. Only usable observations count. A source is usable only if it is ELIGIBLE and enabled, or CONDITIONAL, enabled and every condition satisfied. Others are listed as `ignored`.
2. Two different values give REVIEW. CHANGELOG, Release notes, README and code have no fixed rank.
3. Silence is not a denial. A negative claim ("not AWS-specific") needs every required source kind read first, else UNKNOWN. This is the B-001 failure mode.
4. Statements that map to different versions give REVIEW.
5. A single usable source resolves the value as not corroborated.

## Sources needed for the open findings

| Finding | Sources and locations |
| --- | --- |
| B-001 (v2.8.0) | Release body `releases/tags/v2.8.0` (UNKNOWN until license scope is answered), CHANGELOG section at the tag commit (enabled), README at the same commit to check AWS wording. |
| B-002 (v2.8.1) | Release body `releases/tags/v2.8.1`, CHANGELOG section of v2.8.1. |
| JA-026, A-007 (v1.0.0) | Root README and the component README it names, at the v1.0.0 tag commit. |
| JA-034 (v1.0.1) | Code Reviewer component README at the v1.0.1 tag commit (find the path with a tree listing at that commit). |
| B-004 | The README and Release body decisions above. |
| A-008 | No new source. A fresh run over the pinned input adds Evidence lines. Code is read only to settle a conflict. |

## Reuse for Phase 2 (Kiro)

Add a new assessment per location and run `classify`. `kirodotdev/Kiro` has no license, so its files and issues are INELIGIBLE as text. kiro.dev changelog, blog and docs are web content under AWS site terms, UNKNOWN until read by a human. `kirodotdev/KiroCrew` is Apache-2.0 for repository files, with attribution and NOTICE conditions. Fetch frequency and rate limits are properties of the access method (GitHub REST: serial, conditional GET, pinned by commit), so the same rows apply.
