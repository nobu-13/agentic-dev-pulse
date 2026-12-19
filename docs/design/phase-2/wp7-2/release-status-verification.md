# release_status Verification (WP7.2 completion, Track E)

## 1. Why the collection gate was always REVIEW

`kiro_dryrun._record_v2` wrote the constant `release_status: "unknown"` for every record. `gate.py` fails the check `review.unknown_status` (severity REVIEW) for an `unknown` status, so the collection level gate could never reach PASS for any fixture. Running the WP7.1 fixture showed exactly one reason code, `review.unknown_status`, and nothing else.

## 2. What the gate needs and what is known when

| Item | Needed by the gate | Known at collection or analysis |
| --- | --- | --- |
| `release_status` in `stable`, `prerelease`, `draft` | yes, `unknown` gives REVIEW; `draft` gives BLOCK (`policy.release_status`) | only if the source states it |
| enum membership of `release_status` | yes (schema) | yes |
| statement text and anchor (source URL, sha256 of the sentence) | no | yes, from the member text |
| product and version of the record | no | yes (identity step) |
| scope of the statement | no | yes, from an optional qualifier |
| time the status was confirmed | no | yes, retrieval time of the page that carried the statement |
| anything the source does not say | no | no, stays `unknown`, a human decides |

## 3. Rule (src/adp/kiro_release.py)

A status is decided only from an explicit sentence in the plain text of a record member: `Release status: <label> [(product: <p>; version: <v>)]`.

- labels `stable`, `general availability`, `generally available`, `ga` give `stable`; `preview`, `public preview`, `beta`, `prerelease`, `pre-release` give `prerelease`; `draft` gives `draft`.
- any other label gives `unknown` with `RELEASE_STATUS_INVALID`.
- no sentence gives `unknown` with `RELEASE_STATUS_NOT_STATED`.
- a qualifier naming another product or version gives `unknown` with `RELEASE_STATUS_SCOPE_MISMATCH`.
- members stating different statuses give `unknown` with `RELEASE_STATUS_CONTRADICTION`; the pipeline adds a BLOCK check `release_status.contradiction` to the gate result after the gate and after the scope waivers, so `PARTIAL_SCOPE_DECLARED` cannot waive it. `gate.py` is not changed.
- the version number, a feature phrased as "in public preview", or the absence of the word preview never produce a status. No constant sets `stable`, and nothing was added to make the gate pass.

A decided record carries `source_metadata.release_status_basis`: `source_id`, `anchor` (source URL), `statement`, `statement_sha256`, `product`, `version`, `scope`, `confirmed_at`. An undecided one carries `release_status_code` with the reason. `verify_basis` re-checks a (status, basis) pair against the member texts: enum membership, basis presence, hash, product and version, and that the sentence still exists in the named source.

## 4. E2E results (tests/adp/test_adp_wp72_completion.py, real gate, no gate substitution)

| Scenario | Fixture change | Result |
| --- | --- | --- |
| evidence-backed PASS (e1) | shared fixture, `Release status: stable.` in every entry | gate PASS, no reason codes, preview written, basis traced for both records |
| insufficient evidence (e2, e4b) | statements removed (all, or only 1.3.0) | gate REVIEW with `review.unknown_status`, `GATE_REVIEW_REFUSED`, no preview |
| contradiction (e3) | RSS copy of 1.2.0 says preview, others stable | gate BLOCK (`release_status.contradiction`), `GATE_BLOCK`, no preview, package verdict BLOCK |
| scope limited (e4) | `(product: ide)` | PASS, scope recorded as `product=ide`; `(product: cli)` or `(version: 9.9.9)` gives REVIEW with `RELEASE_STATUS_SCOPE_MISMATCH` |
| invalid release_status (e5, e5b) | labels such as `almost stable`, `GA-ish`, `released`, `latest` | `unknown`, `RELEASE_STATUS_INVALID`, REVIEW; `verify_basis` rejects `GA`, `Stable`, empty, None, a missing or forged basis |
| evidence replaced (e6, e6b) | basis statement forged in the gate run after the gate; manifest rewritten after the gate | `ARTIFACT_HASH_MISMATCH`, `EVIDENCE_MISMATCH`, no preview |
| prompt generation mismatch (e7) | generation changed after the gate | `PROMPT_GENERATION_MISMATCH`, no preview |
| no inference (e5c) | text with "generally available", "public preview" feature, "Stable behaviour" but no statement sentence | `unknown` |

## 5. Limits

The grammar is a synthetic convention for the invented fixtures; real Kiro sources and their wording are not examined (no real network or source). Whether a real source states its status in this form, and whether a `preview` label maps to `prerelease` under the project policy, are human decisions for WP8. `prerelease_policy` stays `UNDECIDED` in the gate default, so a `prerelease` record is not blocked by this work. The unchanged AI-DLC gate, its severities and the 95 point criterion are not touched.
