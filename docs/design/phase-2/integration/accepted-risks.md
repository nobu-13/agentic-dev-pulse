# Phase 2 integration: accepted risks

Status: accepted for the integration candidate. None of these items is modified further.

| Item | Decision | Reason |
|---|---|---|
| Minor 5 | Protection via the existing `publish-check` is adopted. | `publish-check` already guards the published content, so no extra mechanism is added. |
| Minor 6 | Protection via the current `generator_contracts` tests is adopted. | Confirmed by grep of `tests/adp`: `test_adp_generator_contracts.py` (registry current entry equals what the code computes, legacy fingerprint reproduces, generator mismatch and unknown generator are rejected), `test_adp_final_closure_candidate_gate.py` (exactly one `CURRENT` entry in `PROMPT_CONTRACTS`) and `test_adp_prompt_contract_applicability.py` (applicability of each prompt generation). Unconfirmed: that these tests cover the content of the generator output itself, as the earlier wording claimed. They pin the registry, fingerprints and generation selection. No extra test is added. |
| `build.yml` full-hash removal | Removed. The whole-file pin (S32) is gone. | main changed `build.yml`. The remaining check is that the python job fetches full history. |
| `kiro.json` fixed-hash removal | Removed. The baseline `e16d429f...` stays only as a legacy pin. | main changed `kiro.json` (OPS hotfix, handoff flow, Delivery Gate). Property checks against `aidlc.json` replace the byte pin. Minor 2 reinforcement: `tests/adp/test_adp_wp71_ops.py::test_kiro_json_is_not_in_the_registered_scheduled_task_list` asserts that `kiro.json` is not in the registered scheduled task list. This is a static repository definition check. It cannot prove external Kiro Web registration, which this repository cannot read. |
| Old Trust Anchor requirement removal | Removed. | main uses no Ledger or Trust Anchor. A human merge of a reviewed PR is the approval. This does not prove Gateway authenticity or agent independence. |
| Collection-first, permission unconfirmed (WP8a) | Accepted. ACQUIRE, PROCESS and PUBLISH are allowed with `COLLECTABLE_PERMISSION_UNCONFIRMED` unless a known restriction applies. | The project collects first (`collection-policy.md`). No permission is recorded as granted. REDISTRIBUTE stays strict. Risk: a source whose terms forbid collection can be collected before a human notices. Compensation: `known_prohibitions`, `OUT_OF_SCOPE`, `enabled: false` by default, and the 403 and 429 stop. |
| Unconfirmed terms of kiro.dev | Accepted and listed in `source-classification.md`. | Whether the AWS Site Terms robots clause governs kiro.dev is unknown. If a human confirms it, it is added to `known_prohibitions`. |
| Draft PR can be public | Accepted. | Delivery discloses derived analysis text. The human review of `wp8b-pilot-plan.md` section 9 is the control. |
| Package is never `COMPLETE` | Accepted. | `ide`, `cli`, `web`, `powers` have no source. The UI shows the completeness as partial. |
| Kiro scope declaration not written | Open. | A human-approved `packages/kiro/scope-declaration.json` is needed before real publication. |


See `test-contract-mapping.md` for the weakened replacements and `push-readiness.md` for the Trust Anchor closure.
