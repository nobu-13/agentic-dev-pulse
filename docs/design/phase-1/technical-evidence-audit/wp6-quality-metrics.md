# WP6: Initial information quality measurement

Scope: AI-DLC v2.11.5 and v2.11.4 only, two articles, one package. **No generalisation to the product is possible from these numbers.** AI fact checking is not human fact checking.

Definitions: `docs/evidence/phase-0/poc-07e/operational-design.md` section 21 (the seven POC-07E metrics) and `docs/design/phase-1/m1/quality-metrics.md` (rules: unmeasured stays `NOT_MEASURED` with a reason code; no 0, 100% or estimate in place of a measurement). Machine-readable: `docs/evidence/phase-1/technical-evidence-audit/quality-metrics.json`.

| # | metric | numerator / denominator | result | status | constraint |
|---|---|---|---|---|---|
| 1 | information collection coverage | updates collected or published / official updates in the period | none | NOT_MEASURED (NO_INDEPENDENT_INVENTORY) | Two releases were chosen by hand. Enumerating tags through the same GitHub API is not independent. |
| 2 | fact accuracy | FACT claims judged correct by a human / FACT claims compared | none | NOT_MEASURED (NOT_YET_RUN) | The definition needs a human. The AI cross-check below is a different quantity and is not a substitute. |
| 3 | evidence attachment rate | 101 / 101 FACT claims with a cited reference | 100.0% | MEASURED (deterministic) | Formal. Strict variant (at least one QUOTE reference): 14 / 101 = 13.9%. Does not show the evidence supports the claim. |
| 4 | duplicate publication rate | duplicates / published items | none | NOT_MEASURED (NO_DATA) | Nothing is published; denominator 0. Candidate set check: 0 duplicate id or key pairs among 2 records (not a publication metric). |
| 5 | announcement to publication time | median and quantile of merge time minus release time | none | NOT_MEASURED (NOT_YET_RUN) | No PR merged, nothing published. |
| 6 | human review effort | minutes, findings, change requests per PR | none | NOT_MEASURED (NOT_OBSERVABLE) | No human review has been recorded. |
| 7 | credit consumption | credits per session and per published update | none | NOT_MEASURED (NOT_OBSERVABLE) | Read from the Kiro screen by a person; not recorded. |

## Auxiliary measurements (not among the seven)

- Quote verification: 16 / 16 QUOTE references match at the pinned commit (line, hash, verbatim quote).
- AI cross-check agreement (indicative, named differently from metric 2): of 101 FACT claims, 95 SUPPORTED, 6 PARTIALLY_SUPPORTED, 0 UNSUPPORTED or CONTRADICTED. Of the 50 claims read against their sources by the agent, 45 were SUPPORTED.
  - Limits: same family of agent as the author, so errors the author made may repeat in the check; the read depth differs between claims; the sample is two articles chosen because they were already analysed; the partial findings were found mostly in the read tier, so the other tier may hide more of them. The ratio is not an accuracy estimate.

No target values are set (`quality-metrics.md`: targets only after initial measurement, in M7).
