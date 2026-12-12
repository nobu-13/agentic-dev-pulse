# WP3 design: adapters, normalization, deduplication

Status: IMPLEMENTED_PENDING_REVIEW. Inputs: `../wp1-1/dedupe-design.md`, `../wp1/normalization-design.md`, `../wp1-1/product-taxonomy-v2.md`, WP2 permission gate.

## Scope and limits

- Synthetic fixtures only (`tests/adp/fixtures/kiro_synthetic/`). No real Kiro feed text was fetched. The RSS and Atom parsers follow RSS 2.0 and Atom 1.0 (RFC 4287). The HTML structure is an invented convention. No Kiro specific format is treated as confirmed.
- Adapters read injected bytes or text, or call an injected `transport(endpoint)`. There is no default transport and no network code.
- Every acquisition path (`FeedAdapter.fetch`, `HtmlAdapter.fetch`, `github_entries`, `kiro_feed.acquire`) calls `permission_gate.acquire_allowed` first. A result other than PERMITTED raises `AdapterError("SOURCE_NOT_ALLOWED", "GATE_<code>")` before any read. All 10 real Kiro sources are denied (tested).

## Modules (all new, additive)

| Module | Content |
|---|---|
| `src/adp/kiro_feed.py` | `Entry` model, `acquire` gate door, hardened RSS/Atom parser, `FeedAdapter` |
| `src/adp/kiro_html.py` | `html.parser` based HTML adapter, `github_entries` (reuses `GitHubAdapter`, metadata only) |
| `src/adp/kiro_dedupe.py` | classification with `unclassified` fallback, entry key, `decide`, `ReviewQueue`, `resolve`, `mark_source_removed`, canonical key collision report |

Shared modules are not changed. `canonical_key`, `normalize_text`, `slug`, `sha256_text` from `util.py` and `AdapterError`, `GitHubAdapter` from `adapters.py` are reused.

## XML and HTML hardening

Input must be UTF-8 (UTF-16 and invalid UTF-8 are rejected; a UTF-8 BOM is accepted and ignored), at most 1 MiB, at most 1000 entries. Any DOCTYPE, ENTITY, ELEMENT, ATTLIST or NOTATION declaration is rejected before parsing. Only http and https links are accepted. HTML script, style and template content and comments are ignored; nothing is loaded.

## Identity

Entry key and decision table follow `dedupe-design.md` section 3 and 4 (`guid:`, `url:`, `ver:`, `slug:`). Implementation choices where the design is silent:

- A URL counts as entry identity only when the entry has an anchor or a stated own link (`url_scope == "entry"`). A shared page URL without an anchor falls to `ver:` or `slug:` (D20).
- Same URL, no GUID: SAME when the title slug matches and dates do not conflict. A changed title on the same URL goes to review (URL_REUSE).
- Same source, different GUIDs, same entry URL: review URL_REUSE. If at least two such pairs exist in one source the queue items carry the aggregate reason GUID_REGENERATION (D16).
- Same product and version in the same source without GUID or URL agreement: review CONFLICT. In different sources: RELATED only.
- Prerelease (same base version, different version) and a versionless entry later given a version (same slug): RELATED, never SAME.
- An unknown product on either side never yields SAME or RELATED through product based rules; such pairs go to review or stay different.
- Related title similarity: Jaccard of slug tokens at or above 0.5 with same date and compatible product. The threshold is PROVISIONAL (INFERENCE); it only creates links.
- Version is read from the title only when the source states none (INFERENCE).

Merge safety: `resolve` merges only SAME verdicts. If any pair inside a merge group is REVIEW or DIFFERENT, nothing in the group is merged and CONFLICT items are queued. A SAME verdict with SLUG_COLLISION_REVIEW (D21) merges but blocks publication until a human decides.

## Review queue

Items hold both entry keys, refs, signals, reason code, proposed outcome. `decide` needs reviewer, reason and time and accepts only SAME or DIFFERENT. Decisions are stored by pair id and reused by later `resolve` calls. Nothing resolves an item automatically. `Resolution.publishable(record)` is false for any record with an open item.

## Classification

Declared product (HTML attribute), reviewed label map, then product tokens in title and labels; otherwise `unclassified` with reason UNMAPPED_LABEL or NO_PRODUCT_EVIDENCE. Mobile, Extensions, Models and Agents go to `related_items` and never become a division. Source labels are never renamed. Multi-product entries keep one record with several products.

## Records

Record ids are `kiro-<product>-<12 hex of sha256(entry key)>` where the entry key is the strongest key of the group. AI-DLC ids are untouched; a golden test pins id, URL, canonical key and content hash of all 34 records.

## D1 to D22 mapping

Fixtures: `tests/adp/fixtures/kiro_synthetic/dedupe_cases.json`. Test: `test_dedupe_case[D1..D22]` in `tests/adp/test_adp_wp3_dedupe.py`. D1 to D13 are the 13 cases of the normalization design; D14 to D22 are the WP1.1 cases.

Additional verified situations: RSS vs Atom duplicate (`test_rss_and_atom_of_same_entry_share_url_identity`, D15), feed vs HTML (D1, D2, D5), GUID change (D16), URL change (D4, D17, D18), versionless (D20, D21, D22), same version different products (D9), article update (D3), patch release (`test_table_rows`), multi product (D10), unknown product (`test_unknown_product_never_auto_merges_on_product_rules`), blog vs changelog (D11), ambiguous match (D14, D18, D21), canonical key collision (D19, `test_canonical_key_utm_and_collision_report`).
