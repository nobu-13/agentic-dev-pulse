# Kiro product taxonomy

Status: DESIGN_ONLY_NOT_APPROVED. Superseded in part by `../wp1-1/product-taxonomy-v2.md`, which adds Mobile, Extensions, Models and Agents as items to classify and separates official changelog categories from UI categories. The divisions below are the existing package declaration only.

## Divisions (existing, `packages/kiro/package.json`, VERIFIED)

ide, cli, web, crew, powers. A sixth bucket `unclassified` is proposed (NEW) so an entry never gets a guessed division.

## Classification rule (INFERENCE)

1. Source-declared product wins (feed category, page heading, repo name). Source-declared means text the source states, not inferred wording.
2. Else exact product tokens in the title: "Kiro IDE", "Kiro CLI", "Kiro Crew", "Kiro Powers", "Kiro web/autonomous agent".
3. Else `unclassified` with reason NO_PRODUCT_SIGNAL. A human or Agent A suggestion may propose a division but cannot set it alone.
4. An entry may carry several divisions (multi-product release). Primary division is the first source-declared one. One update record per source entry, never split per division.

## Observed sample (VERIFIED, one page read)

The single changelog entry read was a Kiro Crew release that also mentions Kiro CLI and Kiro Agent in notes. So a crew entry may name other products. Rule 4 covers this: primary crew, related cli, agent. A "Kiro Agent" product term exists in the text and is not in the current divisions. Whether it maps to ide, web or a new division is UNKNOWN (human decision).

## Division completeness

A division is COVERED only when a source is enabled and a verified run has produced evidence for it. The package is COMPLETE only when all required divisions are COVERED. WP1 changes none.
