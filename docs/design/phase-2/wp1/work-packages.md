# Work packages WP2 to WP8

Status: DESIGN_ONLY_NOT_APPROVED. WP2 and later are not started. WP1.1 proposes a revised structure in `../wp1-1/work-packages-v2.md`; this file is the WP1 proposal kept for comparison. Quality Gate is EXTEND (scoped declaration, see wp1-1/completeness-design.md); WP4 carries that change in v2. Each package needs human approval before start.

## WP2: Source gate and registry groundwork

- Purpose: Block any kiro.dev request until the registry gate passes for that source.
- Dependencies: WP1 approved. H-1 is UNAPPROVED; a rights basis (written confirmation or verified governing license text) is needed before any real-source use, not for the gate code itself.
- Target files: sources.json (reviewed edit), schemas/sources schema, src/adp/sources*, tests/adp.
- Reuse: registry loader, schema validation.
- Scope: Permission gate code (enabled, recorded rights basis per stage, robots), robots_status and endpoint_verified fields; no network.
- Prohibitions: No fetch, no enabling any source, no adapter; no push to main; no em dashes in docs.
- Test plan: Unit tests for gate with every permission state; schema tests; full pytest.
- Quantitative acceptance: Gate refuses 100% of UNCONFIRMED, disabled and robots-disallowed cases in tests; existing 1794 tests still pass.
- Evidence: Test output, schema diff.
- Stop conditions: Schema change breaks AI-DLC validation; any failing existing test; any request for an unconfirmed-terms source.
- Human approval: Human approves sources.json edit.

## WP3: Adapters and normalization

- Purpose: Read Kiro feed and changelog pages into candidates and merge duplicates.
- Dependencies: WP2.
- Target files: src/adp/adapters, src/adp/canonical* (per-entry identity not stripped of fragments), update id, tests/adp.
- Reuse: Collection (unchanged). Extend: Canonical Key, Update ID, Content Hash (additive, per reuse-matrix EXTEND).
- Scope: Real-host-capable feed adapter and PERMITTED_WEB HTML adapter behind the gate; non-Git pinning; date-slug key; dedup 13 cases using fixtures.
- Prohibitions: No live request in tests, no enabled source, no change of AI-DLC ids; no push to main; no em dashes in docs.
- Test plan: Fixture tests for the 13 dedup cases; golden test that the 34 AI-DLC ids and hashes are byte-identical.
- Quantitative acceptance: 13/13 cases pass; 34/34 AI-DLC ids identical; coverage of new code at least 90%.
- Evidence: Test report, golden hash list.
- Stop conditions: Any AI-DLC id changes; any failing existing test; any request for an unconfirmed-terms source.
- Human approval: Human approves lifting FeedAdapter synthetic-only guard.

## WP4: Pinning, input manifest, inventory and division mapping for non-Git sources

- Purpose: Make non-Git sources pinnable and mapped to divisions so a package can be judged complete.
- Dependencies: WP3.
- Target files: src/adp/input_manifest, pinning, inventory, division, package, schemas/update-record-v2.schema.json if the unclassified division needs an enum value.
- Reuse: Plan (UNKNOWN since WP2b: not confirmed reusable until a WP4 test with a versionless unknown entry confirms behavior). Extend: Division, Inventory, Input Manifest, Evidence pinning (per reuse-matrix EXTEND).
- Scope: Content-hash pinning, manifest without CHANGELOG.md, unclassified division, division coverage report.
- Prohibitions: No analysis, no publication; no push to main; no em dashes in docs.
- Test plan: Fixture tests with synthetic Kiro entries; unclassified path test.
- Quantitative acceptance: All five divisions plus unclassified exercised; package stays not COMPLETE while a division has no source.
- Evidence: Test output.
- Stop conditions: Plan behavior regresses for AI-DLC; any failing existing test; any request for an unconfirmed-terms source.
- Human approval: None beyond WP3.

## WP5: Kiro analysis axes and dual-agent prompts

- Purpose: Produce fact and insight analysis for Kiro entries with two independent agents.
- Dependencies: WP4.
- Target files: src/adp/agentic.py, dual.py, docs/ops/agentic-analysis-instructions.md.
- Reuse: Gate checks, Integration schema and checks (unchanged). Extend: Agent A/B and Integration prompts in dual.py and agentic.py (EXTEND per reuse-matrix).
- Scope: Replace kiro.dev marker block with permission check; data-driven title; fact/insight sections; Kiro axes.
- Prohibitions: No AI on real kiro.dev text while H-1 is UNAPPROVED; no template fallback; no push to main; no em dashes in docs.
- Test plan: Synthetic bundle runs; injection tests; quote limit tests; fact without anchor fails.
- Quantitative acceptance: Gate fails 100% of unanchored facts in tests; AI-DLC outputs unchanged.
- Evidence: Test output, sample synthetic records.
- Stop conditions: Prompt change alters AI-DLC output; any failing existing test; any request for an unconfirmed-terms source.
- Human approval: Human approves prompt changes.

## WP6: Scheduled run, run state and operational readiness

- Purpose: Run the pipeline on a schedule with recorded state and stop rules.
- Dependencies: WP5.
- Target files: docs/ops (approved edit), evidence/runs layout, run scripts, src/adp/backfill.py (additive non-Git keys, EXTEND).
- Reuse: Run State (unchanged). Extend: Scheduled Task, Backfill.
- Scope: Per-package run state, concurrency and conflict checks, dry-run on synthetic data; 403/429 stop.
- Prohibitions: No Scheduled Task registration by an agent, no push to main; no em dashes in docs.
- Test plan: Dry-run with synthetic source; simulated 403 and 429 stop tests; conflict test.
- Quantitative acceptance: 429 and 403 stop in 2/2 tests; Kiro run writes zero AI-DLC state files.
- Evidence: Dry-run evidence under evidence/runs/kiro.
- Stop conditions: Race with AI-DLC run; any failing existing test; any request for an unconfirmed-terms source.
- Human approval: Human registers the task after Ruleset recheck.

## WP7: UI and publication

- Purpose: Show Kiro updates on the site and publish only after human review.
- Dependencies: WP5.
- Target files: site/src, site/tests, schemas/update-record-v2.schema.json (typed fact/insight sections, unclassified division, additive only), data/site-data (approved records only).
- Reuse: Publication Contract (unchanged). Extend: UI, Schema (record).
- Scope: Division filter, coverage banner, fact/insight labels, related links.
- Prohibitions: No redesign, no AI-DLC URL change; no push to main; no em dashes in docs.
- Test plan: vitest plus Astro build; AI-DLC snapshot equality.
- Quantitative acceptance: All site tests pass; AI-DLC pages unchanged; build succeeds.
- Evidence: Test and build logs.
- Stop conditions: UI shows an empty Kiro page; any failing existing test; any request for an unconfirmed-terms source.
- Human approval: Human approves publishing the first Kiro record.

## WP8: Limited live enablement and first backfill window

- Purpose: Enable approved sources in a limited way and backfill the first window.
- Dependencies: WP6, WP7, a recorded rights basis for the source (H-1 is UNAPPROVED).
- Target files: sources.json enabled flags, backfill plan, a Kiro review-package script under scripts/ (EXTEND of the Phase 1 per-stage scripts).
- Reuse: Publication Contract (unchanged). Extend: Backfill, Evidence, Human Review Package.
- Scope: Enable one source at a time, one run, human review of output, bounded backfill window.
- Prohibitions: No more than approved items, no crawling, stop on 403/429; no push to main; no em dashes in docs.
- Test plan: Live single run reviewed by a human; completeness not asserted from RSS.
- Quantitative acceptance: One run completes with 0 gate failures; human review recorded; item count equals approved cap.
- Evidence: Run evidence, review package.
- Stop conditions: Terms change or 403/429; any failing existing test; any request for an unconfirmed-terms source.
- Human approval: Human approves each source enablement and window size.
