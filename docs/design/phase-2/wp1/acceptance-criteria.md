# Acceptance criteria

Status: DESIGN_ONLY_NOT_APPROVED.

## Scope of changes per WP (WP1, WP1.1, WP2b)

1. WP1: 17 files exist in `docs/design/phase-2/wp1/` (16 markdown, one `reuse-matrix.json`). Check: `ls`.
2. `final-report.md` has all 15 sections. Check: grep of headings.
3. Allowed paths per WP, each checked with a `git diff --stat` against the base given in the table:

| WP | Allowed paths | Check |
|---|---|---|
| WP1 | `docs/design/phase-2/wp1` only. No `docs/evidence/phase-2` path is used | `git diff <WP1 base>..<WP1 head> --stat` lists only `docs/design/phase-2/wp1` |
| WP1.1 | `docs/design/phase-2/wp1` (corrections) and the new `docs/design/phase-2/wp1-1` | `git diff <WP1 head>..<WP1.1 head> --stat` lists only `docs/design/phase-2/wp1` and `docs/design/phase-2/wp1-1` |
| WP2b | `src/adp/evidence_guard.py`, `tests/adp/`, `docs/evidence/phase-2/`, `docs/design/phase-2/wp2b`, plus design doc corrections under `docs/design/phase-2/wp1` and `docs/design/phase-2/wp1-1` | `git diff <WP1.1 head>..<WP2b head> --stat` lists only these paths |

In all three WPs `sources.json`, `data`, `schemas`, `site`, `.github` and `docs/ops` stay unchanged. Check: `git diff <base>..<head> --stat -- sources.json data schemas site .github docs/ops` is empty. For WP1 and WP1.1 `src` also stays unchanged.
4. `python3 -m pytest -q` matches baseline: 1794 passed, 2 skipped (WP2b adds tests, so its count is the baseline plus the new tests).
5. No push in WP1 itself (the branch was pushed later by the orchestrator, Draft PR #18). No em dashes.
6. Every factual claim tagged VERIFIED, INFERENCE, UNKNOWN or NOT_EXECUTED.

## Phase 2 overall (measured in later WPs)

| Id | Criterion | Measure |
|---|---|---|
| P2-1 | No kiro.dev request without gate pass | gate tests 100% |
| P2-2 | AI-DLC ids, urls, hashes unchanged | 34/34 identical |
| P2-3 | Dedup cases | 13/13 fixtures pass, plus the WP1.1 cases D14 to D22 in `wp1-1/dedupe-design.md` |
| P2-4 | 403/429 stop | 2/2 simulations stop |
| P2-5 | No raw content of unconfirmed-terms sources committed | scan finds 0 |
| P2-6 | Package COMPLETE only when all divisions covered | test |
| P2-7 | Facts carry anchors | gate fails unanchored |
| P2-8 | Existing suite | no regression vs 1794 passed |
| P2-9 | Quote limit | no quote above 200 chars (review gate: checked at human review, not enforced by the evidence guard) |
| P2-10 | Human review before every publication | review package recorded |
| P2-11 | Backfill stays within the approved budget and can resume | simulated interruption resumes at the checkpoint; item count never exceeds the approved cap |
| P2-12 | UI shows declared unsupported products and leaves AI-DLC pages unchanged | site tests, AI-DLC page snapshot equality |
| P2-13 | Integration and Agent prompts are data-driven with AI-DLC output unchanged | golden prompt and output test for AI-DLC |
| P2-14 | Scoped completeness never loosens the existing gate | all existing completeness tests pass; undeclared scope still BLOCKs |
| P2-15 | Kiro inventory and Scheduled Task definition do not assume Git; the task stays NOT_REGISTERED until approved | tests, definition check |
| P2-16 | Evidence phase-2 rule passes its negative tests | see `wp1-1/evidence-design-phase2.md` |

Reuse consistency across architecture.md, reuse-matrix.json, work-packages.md and these criteria is tabulated in `wp1-1/reuse-consistency-audit.md`.
