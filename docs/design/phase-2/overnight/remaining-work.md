# Remaining work

Status: the independent XR-1 v1 review returned NEEDS_CHANGES. Three Major and several Minor findings were fixed afterwards; the fixes need re-review (XR-1 v2, run by the orchestrator next) and are not approved. Items are open unless marked. Minor items come from the independent review files (v1/v2, kept outside the repository) and XR-1.

## Not started or blocked

- WP8 (pilot run) is NOT executed. Only draft preparation documents exist in `docs/design/phase-2/wp8-prep/`, all NOT APPROVED.
- H-1 (human approval of real source access and the written permission basis) is UNAPPROVED. No real Kiro source may be enabled before it.
- No CLI, scheduler or workflow connects the modules. Needed for WP8.
- `kiro.json` `run_state` block still refers to an AI-DLC document (WP8).
- Script migration (`scripts/`) deferred because of Phase 1.1 risk.

## Open Major or design decisions

- Fixed after XR-1 v1 (pending re-review): PROCESS, PUBLISH and REDISTRIBUTE are called in `kiro_analysis.build_input`, `render` and `kiro_view.build_view`. Decision taken: the call sits at the entry points that touch the data, with a required `registry` argument. The future runner must pass the real registry and must not catch and ignore the refusals. Quotes are refused, not withheld, when REDISTRIBUTE is not PERMITTED; whether quoting should fall under PUBLISH instead is a permission-model question for a human.
- Fixed after XR-1 v1 (pending re-review): the public `permit=` override is removed from the declaration validator, `evaluate_scope` and `run_gate_scoped`.
- `FeedAdapter` and `HtmlAdapter` accept any callable as transport; only `run_backfill` demands `simulated = True`. Decide whether adapters need the same restriction before a real transport is written. XR-1 v1 rated this Minor; it is not fixed because the approval mechanism for real transports is a WP8 decision.
- Backfill budget approval is still a self-attested name, date and `terms_ref`. Link it to a gate-verified approval record before WP8. (Floors, ceilings and date checks were added after XR-1 v1.)

## Minor items by WP

| WP | Item |
| --- | --- |
| WP2 | CONDITIONAL conditions are source-wide, not per stage. MANUAL sources are denied at ACQUIRE where `check_stage` allows them. Verification summary totals did not match the reviewer's measurement (documented, reconcile in the next summary) |
| WP3 | Record ids depend on input order (mitigated by the WP4 inventory sort). Collision suffix changes ids when a colliding record appears or disappears. Plain-text content hash ignores markup-only edits (href, emphasis) so they do not flag CONTENT_UPDATE |
| WP4 | Records without a full ISO day in `published_date` can never be waived (fail closed). No schema file for the inventory format. (The v2 item on a source listed under two divisions was fixed in WP5 as REPORT_SOURCE_IN_MULTIPLE_DIVISIONS.) |
| WP5 | Availability cues are a blocklist. XR-1 added pre-GA, deprecated, removed, retired, discontinued, sunset, unclear, whether and question marks. Still open: scoped claims such as "GA only for enterprise customers" count as package-level GA; negation is per sentence (cross-sentence cases such as "It is GA in name only" can differ); "GA" as a non-availability token ("Atlanta, GA") counts as GA unless the sentence carries another cue |
| WP6 | Fixed in XR-1: `Retry-After` parse errors. Fixed after XR-1 v1: a huge `Retry-After` fails closed, budget floors, ceilings and date order. Fixed in the audit document: `approved_content_delta` class (the evidence file `wp6/verification-summary-r2.*` still shows 19/13 and cannot be edited; a new evidence file would be needed to correct it). Open: keys already in `seen` but never analysed in a pre-fix run state cannot be recovered; no such state is known to exist because only simulated runs were made. Note this in the WP8 handover |
| WP7 | Fixed in XR-1: marker case and depth, symlink guard. Open: real prose under an `example.invalid` host still passes in a preview build (the check defends against careless labelling only); automated accessibility checks; browser verification NOT_EXECUTED; no sidebar link or analytics page type |

## Verification not done

- Browser rendering of the Kiro page.
- Native review of Japanese wording.
- Mutation testing beyond the 24 mutants of XR-1, and of the site code.
- CI on the new commits.
- Any run with a real model or real source.
