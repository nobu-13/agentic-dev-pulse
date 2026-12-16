# Evidence reconciliation record (FEAT-003 / WP2)

This is a new Evidence file. It corrects nothing in place.

- `docs/evidence/phase-1.1/content-quality-hardening/artifact-hashes.json` (263 entries) was regenerated in place by an earlier work package (FEAT-002) before any ledger existed. That was an overwrite of a file that is now registered. It was not regenerated again. The blob registered in the Phase 1.1 ledger is the one at commit `4742e3f53bea378bf9b3367364fb776085f39a2e`.
- Its coverage is superseded by `artifact-hashes-r2.json` in this directory (same directories plus this one) and, for integrity, by the ledger `docs/evidence/ledgers/phase-1.1.json` (adp-evidence-ledger/v2) whose registration tree is `edcba5144a7f419427b8fbf1c6479e05c619e1fe`.
- The ledger and the trust anchor are CANDIDATES. Nobody has approved them. A human must approve the anchor.
- No file registered at `4742e3f` and no Phase 0/1 file was modified by this work package. Only additions: this file, `log-inventory.json`, `artifact-hashes-r2.json` and the two files in `docs/evidence/ledgers/`.
- The 37 tracked `.log` files stay as registered; `log-inventory.json` is their redacted summary.
