# Registry proposal (proposal only; sources.json is not changed in WP1)

Status: DESIGN_ONLY_NOT_APPROVED.

## Proposed changes for a later reviewed change (WP2 or a human-run edit)

| Source | Field | Current | Proposed | Condition |
|---|---|---|---|---|
| kiro-changelog-page | robots_status | UNCHECKED | ALLOWED (evidence 2026-12-12, `/changelog/` not disallowed) | needs the same human approval as any `sources.json` edit; one path-level read on one date is evidence, not a basis to set ALLOWED alone |
| kiro-changelog-feed | endpoints | feed.xml | keep; mark `endpoint_verified: false` until a human confirms an official link | needs human |
| kiro-changelog-feed, kiro-changelog-page, kiro-blog-feed | permissions | UNCONFIRMED | unchanged until a rights basis is recorded (H-1 UNAPPROVED) | H-1 |
| (new) kiro-changelog-product-* | method PERMITTED_WEB | n/a | add only if per-product pages exist (UNKNOWN) | human confirms official links |
| kiro-docs | status | EXCLUDED | unchanged; revisit only for linked reference from an update | H-1 |
| all kiro sources | enabled | false | false; enabling is a separate approval per source | human |

## Schema impact (INFERENCE)

`schemas/` has an `adp-sources/v1` shape. `robots_status` and `endpoint_verified` need a schema check in WP2 before use. If `endpoint_verified` is not in the schema, WP2 adds it as an optional field with a test, or records it in `evidence` instead.

## Adapter prerequisites

FeedAdapter refuses non-synthetic hosts (VERIFIED). A real-host guard lift needs its own approval, test update, and a gate keyed to `enabled` and H-1 state (WP2/WP3).
