# Generator contracts

Why: an artifact must be judged by the contract that was valid when it was generated, while a publication candidate must be judged by the latest quality standard. Both are kept apart and no hash check is relaxed.

## Registry

`src/adp/generator_contracts.py` lists every known generation.

| Generation | Status | Commit | Integration fingerprint |
|---|---|---|---|
| `integration-gen-1` | LEGACY | `4fbc8eff081003f20a3dd9c581dcfa27e176123f` | `079813d4...` |
| `integration-gen-2` | CURRENT | `8cb990d77084d521d97fec98ea6fd619af755427` | `43e869dd...` |
| `bundle-gen-1` (bundle generator `adp-bundle-generator/1`) | CURRENT | `4fbc8eff...` | `ed89a8c7...` |

Generation 1 requirements are `adp.dual.REQUIREMENTS` without the last 7 entries (added by FEAT-004); the derived list must reproduce the pinned fingerprint or the contract is refused (`CONTRACT_NOT_REPRODUCIBLE`). The old code is also reproducible from the fixed commit (`git archive 4fbc8ef`), which `scripts/integrated_wp7_verify.py --live` uses as a second check.

`BUNDLE_GENERATIONS` is checked by tests and `scripts/final_publication_verify.py`, but not by `verify_bindings`; a bundle generator change is therefore caught by the tests only.

A new generation is added by appending an entry and keeping all older ones; stored manifests and evidence are never edited. A test fails if the code computes a CURRENT fingerprint that the registry does not hold (`CONTRACT_REGISTRY_STALE`).

## Verification paths

- New analyses (`dual-ingest --input-manifest-dir`, `backfill-complete`): `verify_bindings(m, out)` accepts the CURRENT generation only. A legacy or unknown generator gives `INTEGRATION_GENERATOR_MISMATCH` (this is the pre-existing strict behavior).
- Old artifacts: `verify_bindings(m, out, allow_legacy=True)` or `manifest-verify --manifest M --dual-out DIR --generation-contract`. The Integration input is rebuilt under the registered contract named by the manifest and must equal the bound hash exactly. Unknown fingerprints, a tampered prompt text, a changed Integration Input Hash and altered A/B/Integration outputs are refused.
- Publication candidates: `require_latest_quality_gate(...)` refuses an older gate version, content review off, or a different rule set hash (`QUALITY_GATE_DOWNGRADE`). The Publication Gate is unchanged.

## Verification of the final 34 candidates

`python3 scripts/final_publication_verify.py [--live] [--check]`; results in `docs/evidence/phase-1/final-publication-readiness/wp1-wp2/`.
