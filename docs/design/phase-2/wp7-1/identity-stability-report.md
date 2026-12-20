# WP7.1-A Record ID stability report

Commits: `aed3c0a` (implementation), `6ac5255` (XR-2 v1 fixes: in-run review guard test, D16 limit documented and pinned). Synthetic data only.

## Before

- Id: `kiro-<product>-sha256(entry_key(members[0]))[:12]`. `members[0]` was the first entry in input order, so RSS-first and Atom-first runs produced different ids for one record.
- Colliding ids got `-sha256("|".join(sorted refs))[:6]`; the suffix appeared or disappeared with the colliding record.
- `content_sha256`, `products` and `related_items` also followed member order. WP4 `stable_order` only reduced the effect.

## After

Stateless id (`src/adp/kiro_dedupe.py`):
- `resolve` sorts entries by `order_key`; `_make_record` sorts members the same way, so every output is independent of input order.
- Id format `kiro-<slug(product)>-<sha256(anchor)[:12]>`. The anchor is the lowest identity key of the member set by rank (url < guid < ver < slug), then by value. GUID, version and slug keys are source qualified. For URL keyed records the id equals the earlier id.
- Records sharing an anchor (only possible for SAME or REVIEW relations such as URL_REUSE) get `-sha256(canonical sorted refs)[:6]`, a digest, never an ordinal. Indistinguishable records raise `RECORD_ID_UNRESOLVABLE`.

Persistent identity map (`src/adp/kiro_identity.py`, `schemas/kiro-identity-map.schema.json`, `adp-kiro-identity-map/v1`):
- Records keyed by id with status CONFIRMED, PROVISIONAL or RETIRED, observations (identity material only, never text), aliases, append-only history, `map_sha256` over the canonical JSON.
- Matching uses `kiro_dedupe.decide` against stored observations. Exact ref, reviewer SAME and SAME link. REVIEW, or SAME that needs a slug review, is ambiguous: queued and never linked.
- A record in an open in-run review never takes a known id through a non-exact link; it gets a fresh PROVISIONAL id (test added in XR-2 v1 fixes).
- Refusals with stable codes: ALIAS_CONFLICT, OBSERVATION_CONFLICT, INDEX_MISMATCH, OBSERVATION_REF_MISMATCH, MAP_SHA256, RECORD_ID_FORMAT; transitions ID_REMOVED, ID_REASSIGNED, ALIAS_REASSIGNED, STATUS_DOWNGRADE, FIRST_SEEN_CHANGED, HISTORY_REWRITTEN; roots MAP_ROOT_FORBIDDEN (whole `data/` and `docs/evidence/`, also through symlinks), MAP_ROOT_NOT_KIRO, MAP_ROOT_FOREIGN. Atomic writes.

## Verification (`tests/adp/test_adp_wp71_identity.py`)

| Case | Result |
| --- | --- |
| Input order: all 120 permutations of a 5-entry set; 12 shuffles of each D1..D22 case; 6 shuffles of all cases together | identical ids |
| New record added | old ids unchanged |
| Unrelated record deleted (4 variants) | ids unchanged |
| Same readable slug / canonical key collision | ids differ, stay stable when either side is removed or order flips; digest suffix, no ordinal |
| GUID change of a corroborated record | id kept, alias and history recorded |
| Uncorroborated GUID change | provisional id, queued; re-run byte identical; human SAME reuses the old id and retires the provisional one |
| URL change | id kept |
| Record without version | stable |
| RSS vs Atom duplicate, any run order | one id |
| Backfill oldest-first vs newest-first | same as one batch |
| Split into 3 batches (6 seeds) | same as one batch |
| Identical re-run | byte-identical ids, map and saved file |
| Ambiguous match (D14, slug review) | never merged or confirmed |
| Conflicting map, bad run id or date, forbidden root | refused with stable codes |
| AI-DLC 34 records | ids, URLs and hashes unchanged (`test_adp_wp3_dedupe.py::test_aidlc_34_ids_urls_and_hashes_unchanged`) |

Independent probe (XR-2 v1): 400 random multi-batch splits of the identity corpus, zero id mismatches.

## Known limits

1. Batch dependence, URL change (D4, D17): when two observations of one record share no anchor key and arrive in different batches, the record keeps the id of the batch seen first. It is never reassigned later.
2. Batch dependence, GUID regeneration (D16): ids can differ between single-entry batches and one batch. Nothing ambiguous is confirmed automatically. Pinned by a test since XR-2 v1 fixes.
3. Provisional ids of records under review are not guaranteed stable across batchings; they stay unpublishable while the review is open.
4. A SAME link to two confirmed ids keeps the earliest and lists the other in `merged_ids` (flag ID_MERGE) without a human step. No test for this path.
5. A versionless entry without an anchor becomes a new record when its title changes (unchanged WP3 behaviour).
6. The caller must keep the review queue between runs for human decisions to take effect.
