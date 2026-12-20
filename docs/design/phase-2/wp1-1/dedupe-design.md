# Deduplication design (WP1.1)

Status: DESIGN_ONLY_NOT_APPROVED. Replaces the decision rule in `../wp1/normalization-design.md`, which used "canonical key or guid" in one place and "entry identity and canonical key" in another.

## 1. Principle

Identity signals are ranked, not combined with one AND or OR. The strongest available signal proposes an outcome. Any conflicting signal blocks an automatic merge and sends the pair to a review queue. A wrong split is repairable by a later reviewed merge. A wrong merge hides an update, so it is never automatic.

## 2. Signals

| Id | Signal | Scope | Notes |
|---|---|---|---|
| S1 | feed GUID or id | unique only within one source (source_id + guid) | A GUID is never assumed globally unique. It may be a URL, an opaque string, or absent (UNKNOWN until the human result record exists) |
| S2 | entry URL, normalized | per entry only when the URL is unique per entry | `canonical_key` strips fragments and utm parameters. It is page-level, not entry-level |
| S3 | entry anchor | shared-page entries | fragment or heading id, only when the source states it. Not removed for identity |
| S4 | product + date + title slug | versionless entries | slug is from the normalized title; date from the source |
| S5 | product + version | versioned entries | product is part of the key |
| S6 | content hash | corroboration only | never a merge key alone: an edited entry has a new hash |

## 3. Entry key

Entry key = the strongest available, written with a tag so keys of different kinds never compare equal:

1. `guid:<source_id>:<guid>` when the source gives a GUID.
2. else `url:<normalized URL>#<anchor>` when an anchor exists, or `url:<normalized URL>` when the URL is unique per entry.
3. else `ver:<product>:<version>` for versioned entries.
4. else `slug:<product>:<date>:<title slug>` for versionless entries.

Existing AI-DLC update IDs are untouched (golden test over the 34 records). New IDs use the `kiro-` namespace only.

## 4. Decision table

| Situation | Outcome | Auto? |
|---|---|---|
| Same source, same GUID, same normalized URL | same | yes |
| Same source, same GUID, URL changed | same, record the old URL as alias, mark URL_CHANGED | yes only if title and date match; otherwise review |
| Same source, GUID differs, same normalized URL and same anchor | review (URL reuse or GUID regeneration) | no |
| Different sources, same GUID string | not same on GUID alone. Same only if S2 or S5 agrees too and the product matches; otherwise review (GUID_CROSS_SOURCE_COLLISION) | partial |
| Different sources, different GUID, same version and product | related, linked | yes (related only) |
| Same URL, several entries (shared page) | each entry keeps its own key by anchor, else by date + title slug. The page is never an entry | yes |
| Same URL, one entry edited | same, CONTENT_UPDATE | yes |
| Versionless, same product, same date, same slug | same only if same source; across sources go to review | partial |
| Versionless, same product, same date, different slug | different | yes |
| Versionless, same slug, different dates | different (recurring titles). Related link allowed | yes |
| Entry gone from source | record kept, SOURCE_REMOVED | yes |
| Two signals point to two different existing records | review (CONFLICT) | no |

## 5. Review queue

- A pair in review is stored with both entry keys, signals seen, a reason code (GUID_CROSS_SOURCE_COLLISION, URL_REUSE, SLUG_COLLISION, CONFLICT, URL_CHANGED_MISMATCH), and the proposed outcome.
- Neither record is published while a pair involving it is open, unless a human marks them DIFFERENT (publishable) or SAME (merged by a reviewed record, original IDs kept as aliases).
- Items enter the queue at plan time and block only the affected update IDs, not the run.
- The decision is stored with reviewer, time and reason. It is reused so the same pair is not asked twice.
- No similarity score alone moves a pair from review to same.

## 6. Cases

The 13 cases of `../wp1/normalization-design.md` stay with their outcomes under this ladder (case 4 is the URL-change row, case 5 the tracking-query row, case 10 multi-product single entry). New fixture cases for WP3:

| Id | Case | Expected |
|---|---|---|
| D14 | Same GUID string in two different sources, different content | review, not merged |
| D15 | Same GUID in two sources, same product and version, same URL | same, one record, two source refs |
| D16 | Source regenerates all GUIDs, URLs unchanged | review for every pair, none merged; aggregated reason GUID_REGENERATION |
| D17 | URL changed, same GUID, same date and title | same, alias recorded |
| D18 | URL changed, same GUID, different date | review |
| D19 | Three entries on one page with anchors | three records |
| D20 | Three entries on one page without anchors, different dates | three records keyed by date + title slug |
| D21 | Two versionless entries, same date, same title slug, same source | same (one) with flag SLUG_COLLISION_REVIEW, review before publish |
| D22 | Versionless update later given a version | new versioned record is related to the slug record; no auto merge |

Every WP3 fixture is synthetic. Real feed data is not used.

## 7. Hash scope and permissions

Hash input is the normalized text of fields permitted for processing only (unchanged from WP1). Dedupe never needs raw bodies of unconfirmed-terms sources in git. Metadata signals (guid, url, date, title slug) are stored; whether even these may be stored for kiro.dev before terms resolution is a rights question (`terms-and-rights.md`). Until then dedupe runs on synthetic fixtures only.

## 8. Acceptance

All D1 to D22 fixtures pass. 34/34 AI-DLC IDs and hashes identical. Review queue items are never auto-resolved (test: a forced conflict leaves both records unpublished).
