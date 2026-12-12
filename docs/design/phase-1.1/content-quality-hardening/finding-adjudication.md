# Finding adjudication

Per-finding adjudication lives in `docs/evidence/phase-1.1/content-quality-hardening/unified-findings.json` (530 entries, all `UNVERIFIABLE` unless noted). This file records cross-audit discrepancies.

## Method

A finding is `CONFIRMED` only when reproduced from repo files with a command recorded here. Otherwise `UNVERIFIABLE`. Nothing is inferred from score alone.

## Cross-audit discrepancies

### JA-013 vs EN 660/660 (range_sha256, v2.11.5 r1)

Command: `PYTHONPATH=src python3 -m adp.cli verify-refs --package aidlc --detail data/site-data/updates/aidlc-release-v2.11.5.json --out docs/evidence/phase-1.1/content-quality-hardening/ja-013-verify-refs-v2.11.5.json`

Result on 2026-12-12: 64 references, 64 MATCH (59 LINK refs hash-checked by `range_sha256` at pinned commit `30d674ed196c`). Reference `r1` is MATCH. Output: `ja-013-verify-refs-v2.11.5.json`.

Adjudication: JA-013 NOT REPRODUCED for the published record. Possible reasons, unverified: JA audit used a different line-range normalisation (blank lines are dropped by `pinning.range_sha256`), a different commit, or a different ref ID mapping (the record uses ids like `e73`, verify-refs output uses `rN`). The JA report text is not available to decide. Status: `NOT_REPRODUCED`, report detail UNVERIFIABLE.

### Other discrepancies (not yet adjudicated)

| Topic | State |
| --- | --- |
| Preview workflow | `deploy-preview-pages.yml` is manual (`workflow_dispatch`, confirm string). Whether audits expected it automatic is UNVERIFIABLE |
| Branch protection vs ruleset | Classic branch protection returns 404; ruleset `main-human-gate` is active. Audits' claim not available. Settings not touched |
| Metadata-only derived fields | Needs comparison of `src/adp/metadata_only.py` output with site data. NOT_EXECUTED |
| Scheduled task environment | Not inspectable by agents. NOT_EXECUTED |
| Claim count difference (JA vs EN) | Needs report text. UNVERIFIABLE |
