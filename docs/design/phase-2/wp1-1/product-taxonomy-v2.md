# Product taxonomy v2 (WP1.1)

Status: DESIGN_ONLY_NOT_APPROVED. Extends `../wp1/product-taxonomy.md`. Nothing here is guessed into a final class: where the evidence is missing the entry is UNKNOWN or `unclassified`.

## 1. Three axes, kept separate

| Axis | Question it answers | Examples |
|---|---|---|
| Product | Which shippable thing does the update change? | Kiro IDE, Kiro CLI |
| Cross-product feature | A capability that spans or plugs into several products | a model family offered in more than one product |
| Source | Where did we learn about the update? | changelog page, feed, KiroCrew releases, blog |

A source is never a division. A feature is never forced into one product. One update may carry one primary product and several related products or features.

## 2. Candidate items

"Nav" means the item appears in the official product navigation, as observed by the Architect on 2026-12-12 (Mobile and Agents were reported as new items; for the other items the Architect report in WP1.1 does not state nav presence, so it is UNKNOWN here and recorded only as an existing candidate).

| Item | Existing division? | Nav presence | Class (this design) | Basis and open point |
|---|---|---|---|---|
| IDE | yes (`ide`) | existing candidate | product (INFERENCE) | Declared in `packages/kiro/package.json` (VERIFIED). No source yet. |
| CLI | yes (`cli`) | existing candidate | product (INFERENCE) | Same. A Crew release note mentioned it as a related product (WP1 read). |
| Web | yes (`web`) | existing candidate | product (INFERENCE) | Relation to Agents unknown (see Agents). |
| Mobile | no | VERIFIED (Architect) | UNKNOWN | Nav item only. Whether it is a shipped product, a preview, or a landing page is not known. No source known. |
| Crew | yes (`crew`) | existing candidate | product (INFERENCE) | KiroCrew repository has tags and releases (VERIFIED in WP1). Only division with a source and `verified_in_phase1`. |
| Extensions | no | UNKNOWN | UNKNOWN (cross-product feature or distribution surface) | No evidence in the repo. A human checks the nav and the changelog. |
| Models | no | UNKNOWN | cross-product feature (INFERENCE) | The Architect reports versionless Models updates in the official changelog. Model availability is likely to apply to more than one product, but this is not confirmed. |
| Powers | yes (`powers`) | existing candidate | UNKNOWN between product and cross-product feature | An existing division. The powers repository is an EXCLUDED source in WP1. Division existence does not settle the class. |
| Agents | no | VERIFIED (Architect) | UNKNOWN | Nav item. WP1 saw the term "Kiro Agent" in a Crew release note and left its mapping UNKNOWN. It may be a product, a feature across products, or another name for the web or autonomous agent. |

Decision rule: an item may become a division only when (a) a human classifies it as a product, (b) at least one candidate source can state that product, and (c) the schema change for a new division value is approved (WP4). Until then updates mentioning it use `unclassified` or are carried as related tags.

## 3. Interim handling without new divisions

- Existing divisions stay: ide, cli, web, crew, powers. Add `unclassified` (NEW, proposed in WP1).
- Mobile, Extensions, Models, Agents do not become divisions in WP1.1. An update that names one of them is recorded as: primary division from the source-declared product if any; otherwise `unclassified`; the item name goes into a free `related_items` list as source-declared text.
- The coverage report lists each item with state COVERED, NOT_COVERED, UNSUPPORTED_DECLARED or UNKNOWN (see `completeness-design.md`). An item with class UNKNOWN is shown as UNKNOWN, never as NOT_APPLICABLE.

## 4. Official changelog categories versus UI categories

| | Official changelog categories | UI categories (our site) |
|---|---|---|
| Defined by | Kiro (labels, tags, headings or feed categories on its pages) | this project (`display-names.ts`, divisions in the package file) |
| Known today | UNKNOWN. The feed body and per-entry labels were not retrieved. The WP1 page read showed product names in text only. | ide, cli, web, crew, powers, plus proposed unclassified |
| Stability | outside our control, can change | governed by our schema |
| Use | stored as source-declared text (`source_labels`) without interpretation | used for filter and coverage |

Rules:
1. Never rename an official label to fit a UI category in the stored record. Keep the label as the source stated it.
2. A mapping table from official label to UI category is a reviewed data file. Each row has a source-declared label, the UI category, who approved it and when. Labels with no row map to `unclassified` with reason UNMAPPED_LABEL.
3. A UI category change never rewrites existing records. It changes the mapping going forward, and a re-map is a reviewed batch.
4. If the official labels do not exist in the real data, the classification falls back to the product-token rules in `../wp1/product-taxonomy.md` and then to `unclassified`.

## 5. Versionless updates and pagination (taxonomy side)

- Models updates have no version. Class and division are independent of version. Identity uses date and title slug (see `dedupe-design.md`).
- Page splitting means older entries sit on further pages. Coverage of a division cannot be claimed from the first page. A division is COVERED only for the window that was actually collected and approved.

## 6. Human decisions

1. Classify Mobile, Extensions, Models, Powers and Agents (product, cross-product feature, source, or other).
2. Say whether Agents equals or overlaps Web.
3. Approve the extra `related_items` field and the label mapping file format (WP4).
