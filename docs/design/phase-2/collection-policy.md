# Collection-first policy

Status: DESIGN AND CODE (WP8a FEAT-002). Applies to every product package, not to Kiro alone. Source table: `source-classification.md`.

## 1. Rule

Collect first, with the safeguards that matter. The absence of an individual permission is not a reason to stop, and it is never recorded as a grant.

The gate (`src/adp/permission_gate.py`) stops an ACQUIRE, PROCESS or PUBLISH operation only for a known restriction:

| Known restriction | Gate code |
|---|---|
| source disabled | `SOURCE_DISABLED` |
| source classified OUT_OF_SCOPE | `SOURCE_OUT_OF_SCOPE` |
| source not ELIGIBLE, or re-evaluation overdue | `SOURCE_NOT_ELIGIBLE`, `REEVAL_OVERDUE` |
| a recorded prohibition for that stage (`classification.known_prohibitions`) | `KNOWN_PROHIBITION` |
| registry state NOT_GRANTED or NOT_APPLICABLE for that stage | `STATE_NOT_GRANTED`, `STATE_NOT_APPLICABLE` |
| robots DISALLOWED (ACQUIRE) | `ROBOTS_DISALLOWED` |
| a recorded condition that is not satisfied | `CONDITIONS_UNSATISFIED` |
| evidence revoked, evidence malformed, forbidden basis | `EVIDENCE_REVOKED`, `EVIDENCE_MALFORMED`, `FORBIDDEN_BASIS` |

Everything else that used to stop a run (UNCONFIRMED state, no evidence record, a stale confirmation, a basis that is only a human decision or only robots) now means "no valid permission is on record". The decision is allowed with code `COLLECTABLE_PERMISSION_UNCONFIRMED`, state `UNCONFIRMED`, and `detail` naming the strict reason. Code `PERMITTED` still means a registry GRANTED state plus a valid per-stage evidence record, and nothing writes that state for a source.

Unchanged and still enforced outside the gate: endpoint allowlist, transport safety, request budget, the stop on HTTP 403 and 429, the raw-text, full-translation and image limits (`project_policy`, 200 character quotes), and a link to the source.

## 2. Four stages stay distinct

ACQUIRE, PROCESS, PUBLISH and REDISTRIBUTE are decided one by one with no inheritance. Acquiring a source does not imply redistributing it. REDISTRIBUTE is not collection-first: it keeps the strict rule (registry GRANTED and a valid REDISTRIBUTE evidence record, otherwise refused). A product feature that republishes verbatim source text (for example the Kiro view, which calls the REDISTRIBUTE check for quoted anchors) therefore still needs that record.

## 3. Classification fields

Per source, in the top-level `classifications` map of `sources.json` (schema `classification` in `schemas/sources.schema.json`). The shipped `sources[]` entries are unchanged. `Registry.get` and `Registry.sources` return each entry with `classification` merged in. An entry may also carry `classification` inline.

| Field | Meaning |
|---|---|
| `scope` | `IN_SCOPE` or `OUT_OF_SCOPE`. Separate from `enabled`. |
| `scope_reason` | Short reason for the scope. |
| `confirmed_terms` | Terms or facts a repository document records as read or observed. |
| `unconfirmed` | Items not known. Not a stop reason. |
| `collectable_range` | The information range that may be collected once the source is enabled. |
| `technical_method` | How it is fetched. |
| `prohibition_review` | `OPEN` or `RESOLVED`. Required. An enabled source must be `RESOLVED` (`ENABLED_WITH_OPEN_PROHIBITION_QUESTION`). Free text in `unconfirmed` is not consulted. `OPEN` today for the disabled kiro.dev sources (`kiro-changelog-page`, `kiro-docs`); `RESOLVED` for the WP9 kiro.dev collection targets (see section 4). |
| `known_prohibitions` | `[{stages, text}]`. A stage listed here is refused. Empty today for every source. |

`registry.source_scope(source)` returns the scope; an entry without a classification is derived (EXCLUDED or mvp_adoption OUT_OF_SCOPE gives OUT_OF_SCOPE, otherwise IN_SCOPE). An enabled entry that has a classification may carry an UNCONFIRMED or CONDITIONAL automation permission; one without a classification keeps the old rule (GRANTED or NOT_APPLICABLE). `registry.check_stage` (the path used by collection, the Quality Gate and the Kiro pipeline) follows the same policy for classified entries and is unchanged for the rest.

A new product needs no code change: add its sources and classifications. `tests/adp/test_adp_collection_first.py` runs the properties on a synthetic third package.

## 4. Enabling

This policy does not enable any source. AI-DLC keeps its 4 enabled sources. The 10 Kiro sources stay `enabled: false` and `kiro.json` stays NOT_REGISTERED. Turning a source on remains a reviewed human edit of `sources.json` (`enabled_by`, `enabled_at`, `verified_by`).

WP9 (2026-12-19), development branch only. The owner's WP9 instruction is the basis for the enablement of 8 Kiro sources: `kiro-crew-git-tags` and `kiro-crew-git-files` (earlier owner approval, comment 7860922052) and six kiro.dev collection targets: `kiro-changelog-feed` (`/changelog/feed.rss`, `/changelog/feed.atom`), `kiro-blog-feed` (`/blog/feed.rss`, `/blog/feed.atom`), `kiro-changelog-md` (`/changelog.md`, `/changelog/models.md`, `/changelog/crew.md`, `/changelog/govcloud.md`) and `kiro-changelog-ide-md`, `kiro-changelog-cli-md`, `kiro-changelog-web-md` (`/changelog/<product>.md`). How the decision was made, applied to every product package:

| Step | Rule | kiro.dev result |
|---|---|---|
| 1. Read the terms that the site links and its `robots.txt`, quote them | a clear prohibition of the specific access method stops that method; the source looks for another method | AWS Site Terms (footer "Site Terms") quoted in `docs/ops/wp9-kiro-terms-check.md`; `robots.txt` allows `/` and disallows only thank-you, payment, redeem and add/submit paths |
| 2. Prefer what the operator publishes for machines | feeds, Markdown twins, `llms.txt`, public repositories, over HTML scraping | RSS, Atom, `.md` indexes used; HTML page and docs not used |
| 3. Record the result in the registry | "no explicit prohibition found" (`NO_RESTRICTION_FOUND`, state `UNCONFIRMED`), never `GRANTED`; `prohibition_review` `RESOLVED` with the owner instruction named as the decision basis; open questions stay under Unconfirmed | as recorded in `sources.json` |
| 4. Keep the limits | rate limit (one conditional GET per endpoint per run), metadata only, quotes at most 200 characters, link to source, stop on 403 or 429 | unchanged |

A confirmed prohibition later (from AWS, kiro.dev or a reviewer reading the terms differently) goes into `known_prohibitions` for the stages it covers, and the gate refuses those stages from then on. Labels shown to readers say "collection target" or "excluded", never "permission granted" or "permission pending".

## 5. H-1

H-1 was the gate that demanded a recorded rights basis per source and stage before any real access. The collection-first policy retires it as a precondition for ACQUIRE, PROCESS and PUBLISH. Retiring it does not mean permission was obtained: no permission is recorded, none is claimed, and the unconfirmed items stay listed in `source-classification.md`. Earlier documents that call H-1 UNAPPROVED describe the old rule and are historical records, not changed. Terms that are confirmed to forbid a use are written to `known_prohibitions` and then block.

## 6. Retired permission-first tests: old, new, replacement

`evaluate_strict` and `permit_strict` keep the old permission-on-record reading. The whole truth table of `tests/adp/test_adp_permission_gate.py` now runs against it with every assertion unchanged (calls moved from `evaluate`/`process_allowed` to `evaluate_strict`/`permit_strict`; pinned codes extended by `SOURCE_OUT_OF_SCOPE`, `KNOWN_PROHIBITION`, `COLLECTABLE_PERMISSION_UNCONFIRMED`). The operational gate is covered by the property tests in `tests/adp/test_adp_collection_first.py`.

| Old test and old expectation | New expectation | Replacement |
|---|---|---|
| `test_adp_wp71_permission` `test_acquire_unapproved_is_refused_at_all_acquisition_call_sites`: ACQUIRE without evidence refused (`GATE_EVIDENCE_MISSING`) | refused only with a known ACQUIRE prohibition (`GATE_KNOWN_PROHIBITION`); the fixture `source()` now records one when ACQUIRE is left out | same test, same call sites; `test_absent_permission_does_not_block_and_is_never_recorded_as_granted` |
| same file, `test_malformed_acquire_record_is_refused_by_the_adapters` and `test_malformed_later_stage_record_is_refused_by_analysis_and_view` for `evidence_missing`, `stale_confirmation` (was `expired`; an expired permitting-basis grant is now refused, see Expiry below), `expiry_missing`, `confirmed_in_future`, `human_decision_only` | ACQUIRE, PROCESS, PUBLISH allowed with `COLLECTABLE_PERMISSION_UNCONFIRMED`; REDISTRIBUTE still refused for all; the other cases (malformed shape, revoked, out of scope) still refused | the same parametrised tests, with `ABSENCE_CASES` asserting the allowed decision |
| `test_adp_wp3_adapters` `test_unregistered_and_missing_evidence_refused`: GRANTED without evidence refused | allowed, code `COLLECTABLE_PERMISSION_UNCONFIRMED`; refused with a known prohibition | same test |
| `test_adp_wp71_e2e` `test_unapproved_source_is_refused_at_acquire...`, `test_publication_refused_when_publish_is_not_permitted`, `test_legacy_evaluation_needs_process_and_publish...`: evidence record deleted | a known ACQUIRE or PUBLISH prohibition is added instead; same refusal steps and outputs | same tests |
| `test_adp_wp71_ops` `test_gate_denial_refuses_the_approval[expired]` and `[no_acquire_evidence]` | `[acquire_prohibited]` replaces the second; absent or stale evidence is no denial; `[expired]` (an expired explicit time-limited grant) is a denial again | `test_absent_or_stale_acquire_evidence_is_not_a_gate_denial_but_an_expired_grant_is` and `GATE_DENIALS[expired]` |
| `test_adp_wp72_budget` `test_request_refused_by_the_gate...`, `test_adp_wp72_collect` `test_gate_denial_is_a_refusal_not_a_collection`: evidence emptied or automation UNCONFIRMED | a known ACQUIRE prohibition | same tests |
| `test_adp_wp8a_e2e` `test_permission_gate_deny_blocks_...`, `test_adp_wp8a_netfinal` `test_permission_gate_is_checked_before_the_request`, `test_adp_wp8a_permission` `test_each_downstream_stage_is_independent`: no ACQUIRE evidence refuses the transport | `prohibit_acquire=True` on the synthetic registry | same tests |
| `test_adp_wp4_scope` `test_t4_unconfirmed_permission_fails_...`: unconfirmed PROCESS and PUBLISH fail the declaration | known PROCESS and PUBLISH prohibitions fail it | same test |

Fixture changes: `tests/adp/kiro_synth_registry.py` records an unlisted PROCESS, PUBLISH or REDISTRIBUTE stage as NOT_GRANTED plus a known prohibition (use `unconfirmed=True` for the collection-first case, `prohibit_acquire=True` to prohibit ACQUIRE); `tests/adp/adp_helpers.py` removes `classification` from the base synthetic source so legacy fixtures stay permission-first; `tests/adp/kiro_flow_fx.py` copies the synthetic classification.

## 7. Not done here

No source was enabled, no request was sent, `docs/approvals`, `docs/evidence/**`, `data/` and `.github/` are untouched. The Kiro view still requires REDISTRIBUTE for quoted anchors, so it stays refused for Kiro until that record exists or the view stops quoting verbatim text (a site and package decision for a later feature).

## Expiry (WP8-B A3)

Two kinds of expired evidence are told apart with the existing fields `basis`, `confirmed_at` and `expires_at` (no schema change):

| Kind | How it is recognised | Decision at ACQUIRE, PROCESS, PUBLISH, REDISTRIBUTE and display |
|---|---|---|
| Explicit time-limited grant whose period lapsed | a permitting basis (`LICENSE`, `SERVICE_TERMS`, `WRITTEN_PERMISSION`) and valid dates with `confirmed_at <= expires_at < today` (`registry.expired_time_limited_grant`) | refused, code `EVIDENCE_EXPIRED` (PROHIBITED), a known restriction in `KNOWN_RESTRICTION_CODES`; `registry.check_stage` returns `EVIDENCE_EXPIRED` too; the site `sourceDisplayable` mirrors it |
| Stale confirmation | an `expires_at` in the past with no permitting basis (human decision only, no restriction found, none) | not a stop reason: allowed as `COLLECTABLE_PERMISSION_UNCONFIRMED` (REDISTRIBUTE refused) |

For a stale confirmation nothing recorded is lost: an unsatisfied recorded condition still stops the stage (`CONDITIONS_UNSATISFIED`, detail `EVIDENCE_STALE`), and known prohibitions are checked before any evidence, so they stop it for either kind. Revoked evidence, known prohibitions and NOT_GRANTED stay refused. No shipped source carries `permission_evidence`, so shipped behavior (AI-DLC enabled, Kiro disabled) is unchanged.

## Kiro candidate rules (WP8-B practical improvement)

Set in `packages/kiro/package.json`. AI-DLC has none of these keys and keeps its behavior (`EXCLUDE_MVP`, update_id order).

| Topic | Rule |
|---|---|
| Source order | `source_order`: CHANGELOG.md (and README.md, the second endpoint of the same source), then the latest Releases page, then the latest Tags page. `sources.json` order is not changed. |
| First Pilot | `initial_tag_pages: 1`: one Tags page only, scope `LIMITED`, never a full tag history. Steady state uses the existing incremental mode, ETag and known update_ids. A 304 with no restorable previous data is a stop (`NOT_MODIFIED_NO_PREVIOUS_DATA`), not a normal completion. |
| Candidate order under the session cap | stable first, then rc, beta, preview, alpha; newer version, newer date, update_id as the last tie-break. `plan.order_ids`. The existing cap is kept. `docs/ops/scheduled-tasks/kiro.json` `history_rule` ("newest stable release first") is now consistent with the plan order; the file itself is not edited. |
| Prerelease | `INCLUDE_LABELED`: stable is normal. A preview, beta, rc or alpha is eligible only when CHANGELOG.md names its version (`PRERELEASE_NO_TECHNICAL_EVIDENCE` otherwise, so a tag-name or version-only change is not articled). Insider and nightly builds are `EXCLUDED` (`PRERELEASE_INSIDER_NOT_INDIVIDUAL`). The article states the prerelease status (existing labels). No `PRERELEASE_POLICY_UNDECIDED` PENDING for Kiro. |
| Product tags | `candidate_rules.product_tag_patterns`. A name that does not match is `EXCLUDED` with `PRODUCT_TAG_UNCONFIRMED` (lts-*, surfaces-poc-ref, kirocrew-client-*, kiro-crew-ts-*, ffmpeg-decoder-*). The decision is recomputed on every run, so adding a pattern brings a tag back. Evidence: the 208 tags of the stopped Pilot (v0.1.0 to v0.16.0 with -rc.N and -insider.N variants, v0.17.0-rc.1 and rc.2). |
| Release body | Not collected. `kiro-crew-release-notes` has an unknown license and an unconfirmed automation permission, so no body text is stored or extracted; CHANGELOG.md (Apache-2.0) is the technical-change source. |
