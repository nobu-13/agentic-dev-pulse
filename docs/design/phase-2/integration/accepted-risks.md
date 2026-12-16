# Phase 2 integration: accepted risks

Status: accepted for the integration candidate. None of these items is modified further.

| Item | Decision | Reason |
|---|---|---|
| Minor 5 | Protection via the existing `publish-check` is adopted. | `publish-check` already guards the published content, so no extra mechanism is added. |
| Minor 6 | Protection via the current `generator_contracts` tests is adopted. | Those tests already cover the generator output contract, so no extra test is added. |
| `build.yml` full-hash removal | Removed. The whole-file pin (S32) is gone. | main changed `build.yml`. The remaining check is that the python job fetches full history. |
| `kiro.json` fixed-hash removal | Removed. The baseline `e16d429f...` stays only as a legacy pin. | main changed `kiro.json` (OPS hotfix, handoff flow, Delivery Gate). Property checks against `aidlc.json` replace the byte pin. |
| Old Trust Anchor requirement removal | Removed. | main uses no Ledger or Trust Anchor. A human merge of a reviewed PR is the approval. This does not prove Gateway authenticity or agent independence. |

See `test-contract-mapping.md` for the weakened replacements and `push-readiness.md` for the Trust Anchor closure.
