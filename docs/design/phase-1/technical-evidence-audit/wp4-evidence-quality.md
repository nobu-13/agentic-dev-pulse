# WP4: Evidence quality audit

Status: AI audit complete. Past Evidence was not changed (a test compares git blob hashes with commit 1b63374). Corrections are in a new revision (WP7). Not a human review.

Question asked of every claim: does the evidence exist (link, commit, path, line, quote), and does it sufficiently support the claim? These are separate columns. Machine-readable result: `evidence-audit.json` (references) and `claim-audit.json` (claims).

## Reference checks (re-verified against the pinned files)

| check | v2.11.5 | v2.11.4 |
|---|---|---|
| references (QUOTE + LINK) | 61 (6 + 55) | 110 (10 + 100) |
| line, line hash, verbatim quote or range hash verify (status MATCH) | 61 / 61 | 110 / 110 |
| blob SHA equals the file at the pinned commit | 61 / 61 | 110 / 110 |
| permalink is commit-pinned and consistent with path and line | 61 / 61 | 110 / 110 |
| permalink passes the HTTPS check (`urlcheck.https_url_problem`) | 61 / 61 | 110 / 110 |
| path inside the package allowlist (`CHANGELOG.md`, `docs/`, exact supplement paths) | 61 / 61 | 110 / 110 |
| source id permitted (git-files, tags, release-meta) and ELIGIBLE in the registry | 61 / 61 | 110 / 110 |
| quote within the 200 character self-imposed limit (longest quote) | 6 / 6 (max 52) | 10 / 10 (max 103) |

These checks show that the cited text exists at the pinned place. They do not show that the claim is true.

## Claim to evidence correspondence

| evidence state | v2.11.5 | v2.11.4 |
|---|---|---|
| EVIDENCE_EXISTS_SUPPORTS | 42 | 53 |
| EVIDENCE_EXISTS_PARTIAL | 3 | 3 |
| EVIDENCE_INSUFFICIENT | 0 | 0 |
| BASIS_ONLY_NOT_SUPPORT | 3 | 8 |
| NO_EVIDENCE_BY_DESIGN | 5 | 4 |

- `EVIDENCE_EXISTS_PARTIAL`: the evidence exists and verifies, but the claim says more than the cited lines (see WP3 findings). Example: v2.11.4 `specific-changes-10` cites L10 and L10-L15 of the scope file but lists `skeleton: on`, which is at line 9.
- `BASIS_ONLY_NOT_SUPPORT`: INFERENCE claims. They cite lines as the basis of reasoning. The evidence does not state the conclusion, by the claim's own label.
- Referents exist: every `evidence_refs` id of every claim resolves to a reference of the record (checked mechanically; no dangling id).

## Quote volume and closeness to the source

- Evidence quotes are short (see the table). Most references are LINK references (a pinned line range and its hash, no quoted text in the record).
- Longest verbatim run between an English claim text and the text of its cited lines (difflib, characters), top 5 per version. The 200 character figure is the self-imposed quote limit; it is a project policy, not a legal safe harbor (`source-eligibility.md` R57). A run above it is a flag for a human, not a finding of infringement.

| version | longest runs (claim: chars) |
|---|---|
| v2.11.5 | specific-changes-17: 247; specific-changes-6: 222; specific-changes-4: 219; specific-changes-7: 206; specific-changes-8: 187 |
| v2.11.4 | specific-changes-7: 280; specific-changes-11: 272; specific-changes-4: 252; specific-changes-23: 231; specific-changes-24: 227 |

- Analysis body size against the CHANGELOG section (`size-report-*.json`, guideline 0.5 to 0.7): v2.11.5 en 0.768 (ABOVE), ja 0.503 (WITHIN); v2.11.4 en 0.842 (ABOVE), ja 0.564 (WITHIN). The English bodies are above the guideline. A metric only; it is not a gate and not evidence of copying.

## Terms of use

- `aidlc-git-files`: eligibility `ELIGIBLE`, publication permission `GRANTED` (basis ['LICENSE']). The registry text for the grant: "Agent-proposed from source-eligibility.md (checked 2026-12-08). Not verified by a human. MIT-0 repository files."
- The grant is an agent proposal that no human has verified. Whether quoting and summarizing in a public site is allowed under the repository license (recorded as MIT-0) is UNKNOWN until a human confirms it (`source-eligibility.md` U4, U16). Nothing was published, so nothing depends on it yet.
- `aidlc-release-notes` stays CONDITIONAL / UNCONFIRMED and was not used. The Kiro official site sources stay disabled (`enabled: false`).

## Findings

0. Long verbatim runs (P2, not corrected): v2.11.5 4 claims (specific-changes-4, specific-changes-6, specific-changes-7, specific-changes-17); v2.11.4 6 claims (specific-changes-4, specific-changes-7, specific-changes-9, specific-changes-11, specific-changes-23, specific-changes-24). Each is a FACT claim whose English text repeats a CHANGELOG sentence for more than the 200 character quote limit. The project policy forbids full reproduction, and these are not full reproductions, but the limit is exceeded in spirit. The candidate does not reword them (that would be a larger rewrite than the audit scope). A human should decide whether to rewrite them before publication.
1. One citation gap (v2.11.4 `specific-changes-10`). Fixed in the candidate by removing the uncovered value.
2. Evidence verifies for all references, so the failure mode seen is claim wording that goes beyond the lines, not broken links.
3. v2.11.5 `unknowns-3` could be narrowed with a wider doctor range (see WP3). Not changed.
4. The `AI_TOKEN_CHECK` claims were not compared line by line. Human review is still required for them.
5. The past review table says the Crew review text is not in the repository (REPORTED, not verifiable).
