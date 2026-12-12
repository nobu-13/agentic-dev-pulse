# Acceptance criteria

Status: DESIGN_ONLY_NOT_APPROVED.

## WP1 (this work)

1. 17 files exist in `docs/design/phase-2/wp1/` (16 markdown, one `reuse-matrix.json`). Check: `ls`.
2. `final-report.md` has all 15 sections. Check: grep of headings.
3. `git diff main --stat` shows only `docs/design/phase-2/wp1`. No `docs/evidence/phase-2` path is used.
4. `python3 -m pytest -q` matches baseline: 1794 passed, 2 skipped.
5. No change to sources.json, data, schemas, src, site, .github, docs/ops. No push. No em dashes.
6. Every factual claim tagged VERIFIED, INFERENCE, UNKNOWN or NOT_EXECUTED.

## Phase 2 overall (measured in later WPs)

| Id | Criterion | Measure |
|---|---|---|
| P2-1 | No kiro.dev request without gate pass | gate tests 100% |
| P2-2 | AI-DLC ids, urls, hashes unchanged | 34/34 identical |
| P2-3 | Dedup cases | 13/13 fixtures pass |
| P2-4 | 403/429 stop | 2/2 simulations stop |
| P2-5 | No raw content of unconfirmed-terms sources committed | scan finds 0 |
| P2-6 | Package COMPLETE only when all divisions covered | test |
| P2-7 | Facts carry anchors | gate fails unanchored |
| P2-8 | Existing suite | no regression vs 1794 passed |
| P2-9 | Quote limit | no quote above 200 chars |
| P2-10 | Human review before every publication | review package recorded |
