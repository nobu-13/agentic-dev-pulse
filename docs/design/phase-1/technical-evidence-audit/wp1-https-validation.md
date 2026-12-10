# WP1: HTTPS validation of external URLs in public records

Status: IMPLEMENTED (VERIFIED by deterministic tests). Nothing here is published or approved.

## Decision: where it is enforced

| Layer | Choice | Reason |
|---|---|---|
| Shared helper | new `src/adp/urlcheck.py` (`https_url_problem`, `external_url_problems`) | One definition, pure function, no network, used by both gates. |
| Quality Gate (first line) | `src/adp/gate.py`, check `evidence.https_url`, severity BLOCK, in `LOCKED_BLOCK` | Stops a record before delivery. Config cannot downgrade it (`ConfigError`). |
| Publication Gate (second line) | `src/adp/publish_check.py`, code `EXTERNAL_URL_NOT_HTTPS` | Re-checks what is actually in `data/site-data` detail records, so a hand edit in a PR is caught too. |
| Not chosen: JSON schema pattern | The v2 schema keeps `^https?://` on `source_url` and `source_references[].url`. | Changing it would alter the data contract and reject the Phase 0 / v1-era fixtures. The code checks are stricter and layered on top. The schema pattern already makes `javascript:`, `data:`, `file:`, `//host` fail schema validation for those two fields. |
| Site (display) | `httpsUrl()` in `site/src/lib/view.ts` already refuses to link non-https values | Unchanged. It is a rendering guard, not a gate. |

Existing Source Eligibility checks (registry, `eligibility_status`, `publication_permission`) are untouched and still run.

## Rule

A value is accepted when all of the following hold:

- absolute URL with scheme `https` (scheme case-insensitive), at most 2048 characters;
- no whitespace, C0/C1 control character, DEL, U+2028/2029 or backslash, raw or percent-encoded (`%00`-`%1F`, `%7F`, `%80`-`%9F`);
- not protocol-relative (`//host`), no userinfo (`user:pw@`), port absent or 443;
- host is plain ASCII, at least two labels, each label `[a-z0-9]` with inner hyphens (max 63), host max 253, no empty label, no trailing dot, no IP literal, no numeric top-level label.

"Host does not exist" is decided **syntactically only** (empty host, single label such as `localhost`, invalid or empty label, IP literal). Whether a well-formed host resolves in DNS is **NOT_EXECUTED**: no DNS or network call is made anywhere in the check or its tests.

## Fields covered

- Required external, must pass strictly: `source_url`, `source_references[].url`, `evidence_references[].url` (when present).
- Any other key named `url` or ending in `_url` anywhere in the record (for example `discussion.url`, `source_metadata.*`): must pass, except that `null`, empty, internal routes (`/updates/x`), in-article anchors (`#c1`) and relative paths (`../about`) are accepted because they are not external URLs.
- Prose (claim text, excerpts) is never judged: a claim may mention `javascript:` as text.

## What a pass does NOT mean

HTTPS does not establish that a source is trustworthy, accurate, official or safe. A malicious or wrong site can serve https. Source trust remains the job of the Source Eligibility registry, the permission states, and the Human Gate. Syntactic validity also does not show the host exists or that the URL points at the pinned commit (the pinning checks in `quality.py` cover permalinks for git-hosted evidence).

## Tests (`tests/adp/test_adp_https_urls.py`)

VERIFIED: all required abnormal cases are rejected: `javascript:`, `data:`, `file:`, `http:`, protocol-relative, malformed URL (space, bad port, bad bracket), missing host, single-label host, invalid/empty label, IP literals, userinfo, non-443 port, control characters (newline, tab, NUL, CR/LF, percent-encoded forms), backslash, leading space, empty string, other schemes, over-long URLs. Valid https URLs, relative paths, anchors and null values in non-required fields are accepted. Gate and publish-check wiring are tested per field, including that the Gate severity cannot be lowered by configuration.

## Findings on existing data and tests

- All 893 pre-existing Python tests and 305 Vitest tests pass unchanged. No existing fixture needed a change.
- All 50 v2 records found in the repository (`docs/evidence`, `data`, test data) pass the new rule.
- Edge case: percent-encoded control characters are rejected even in query strings. A legitimate URL that needs `%0A` in a query would be refused. None exists in current data. Accepted trade-off for a fail-closed rule.

## Residual risk

- DNS existence and reachability: NOT_EXECUTED.
- Redirects from an https URL to elsewhere are not evaluated (no fetching).
- Punycode/IDN look-alike hosts pass syntactically.
