# Kiro source eligibility (WP1 proposal, not an approval)

Status: DESIGN_ONLY_NOT_APPROVED. H-1 is UNAPPROVED and stays open: a recorded rights basis (written confirmation from the rights holder, or a verified license text that governs that exact source) is required before any kiro.dev source is enabled. A human decision to accept risk is not a basis. Nothing here changes `sources.json`.

Common facts: terms URL on record is https://aws.amazon.com/terms/ (last_updated 2025-06-04, checked 2026-12-08 per sources.json, VERIFIED as recorded). The Site Terms text was not re-read in WP1 (NOT_EXECUTED). `https://kiro.dev/terms/` returned 404, so a Kiro-specific terms URL is UNKNOWN. Robots for kiro.dev was read once (VERIFIED, see fetch-log). Rate limits are not documented anywhere seen (UNKNOWN); the self-imposed limit is 1 request per run, 1 s minimum interval, conditional GET.

Axes per source: A automation, P processing, U publication, R redistribution, L license, At attribution, Rb robots, RL rate limit, T terms, AI input to AI, S summary/translation/quote scope, Raw raw storage.

| Source | A | P | U | R | L | At | Rb | RL | T | AI | S | Raw |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| kiro-changelog-feed | UNCONFIRMED | UNCONFIRMED | UNCONFIRMED | not needed | UNKNOWN | link to source | allowed for `/` (feed path itself UNKNOWN) | undocumented | AWS Site Terms, text not re-read | blocked until P decided | summary and 200-char quote only if P and U granted | no raw committed |
| kiro-changelog-page | UNCONFIRMED | UNCONFIRMED | UNCONFIRMED | not needed | UNKNOWN | link to source | `/changelog/` not disallowed (VERIFIED) | undocumented | same | blocked | same | no raw HTML in repo |
| kiro-blog-feed | UNCONFIRMED | UNCONFIRMED | UNCONFIRMED | not needed | UNKNOWN | link to source | `/blog/` not disallowed (VERIFIED, path only) | undocumented | same | blocked | same | none |
| kiro-docs | NOT_GRANTED | NOT_GRANTED | NOT_GRANTED | no | UNKNOWN | n/a | `/docs/*.md` disallowed (VERIFIED); HTML docs allowed | undocumented | same | no | none | none |
| kiro-github-issues | NOT_GRANTED | NOT_GRANTED | NOT_GRANTED | no | NONE | n/a | GitHub API terms | GitHub API limits | GitHub terms | no | none | none |
| kiro-crew-git-tags | GRANTED | GRANTED | GRANTED | metadata only | Apache-2.0 | link | GitHub | GitHub API 60/h unauth (INFERENCE) | repo license | allowed | summary, quote 200 chars | metadata only |
| kiro-crew-release-meta | GRANTED | GRANTED | GRANTED | metadata only | Apache-2.0 | link | GitHub | same | same | allowed | same | metadata only |
| kiro-crew-git-files | GRANTED | GRANTED | GRANTED | files not redistributed | Apache-2.0 | link | GitHub | same | same | allowed | same | pinned commit, not stored raw |
| kiro-crew-release-notes | UNCONFIRMED | UNCONFIRMED | UNCONFIRMED | no | UNKNOWN | link | GitHub | same | same | blocked | same | none |
| kiro-github-other | NOT_GRANTED | NOT_GRANTED | NOT_GRANTED | no | NONE | n/a | GitHub | same | same | no | none | none |

Each source is evaluated independently. A grant on one source gives nothing to another (for example Apache-2.0 on KiroCrew tags does not cover release-note bodies or kiro.dev pages).

## Diff versus live sources.json

WP1 found no field in the live registry that contradicts the observations: kiro.dev robots status in the registry is `UNCHECKED` and WP1 observed it (VERIFIED), so a later change could set `robots_status` for the three kiro.dev sources to a checked value with the 2026-12-12 evidence. Proposed deltas are listed in `registry-proposal.md`. No other field differs.

## Human decisions (H-1 and related)

1. Decide H-1 for kiro-changelog-feed and kiro-changelog-page by recording a rights basis (written confirmation from the rights holder, or a verified license text that governs that exact source). A human may only record such evidence; accepting risk does not change a value. Alternatives: manual registration only; request written permission.
2. Provide the Kiro or AWS terms text that governs automated access to kiro.dev, since `kiro.dev/terms/` is 404.
3. Decide whether summaries and Japanese translation of changelog text are allowed (U).
