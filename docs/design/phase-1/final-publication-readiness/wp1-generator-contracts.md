# WP1 and WP2: version-aware integration verification

Root cause: `adp.dual.REQUIREMENTS` changed in FEAT-004, so the Integration generator fingerprint changed from `079813d4` to `43e869dd`. The 27 manifests bind the old one, and the strict check refused them.

Decision: a small registry (`src/adp/generator_contracts.py`) of generator generations pinned to a git commit, used by `adp.input_manifest.verify_bindings`. Alternatives rejected: relaxing the fingerprint comparison (weakens the check), a new Integration run (a re-analysis, out of scope), a version management framework (too large). `adp.dual.build_integration_input` gained an optional `contract` argument; `None` is the current contract.

See `docs/ops/generator-contracts.md` for the table and the verification paths, and `docs/evidence/phase-1/final-publication-readiness/wp1-wp2/report.md` for the results.
