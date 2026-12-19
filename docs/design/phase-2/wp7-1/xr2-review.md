# XR-2 cross-cutting independent review of WP7.1

Reviewer: the `semantic_reviewer` agent. It is separate from the implementing agents (`general-task-execution` per track) and from the orchestrator. This is an agent review, not a human or Architect approval. The full review files are outside the repository, in the session task directory:

- `.agents/tasks/task-phase2-kiro-pipeline-wp2-wp7/2026-xr2-review-v1.md`
- `.agents/tasks/task-phase2-kiro-pipeline-wp2-wp7/2026-xr2-review-v2.md`

This document records their verifiable content: reviewer, commits, verdicts, findings and fixes.

## Rounds

| Round | Diff reviewed | Verdict | Critical | Major | Minor | Suite the reviewer ran |
| --- | --- | --- | --- | --- | --- | --- |
| v1 | `86fb45d..176ad7d` (55 files) | NEEDS_CHANGES | 0 | 1 | 6 | 3027 passed, 1 skipped, 789 subtests; site vitest 499 passed |
| v2 | `176ad7d..6ac5255` (fix commit) | **APPROVED** | 0 | 0 | 3 (non-blocking) | 3228 passed, 1 skipped, 789 subtests |

## v1 findings and fixes (all fixed in `6ac5255`, all re-checked in v2)

| # | Severity | Finding | Fix | Test fails on old code |
| --- | --- | --- | --- | --- |
| 1 | Major | GA detection treats in-sentence scope (`for Pro users`, `in Tokyo`, `on macOS`, `to early adopters`, `東京で`) as product-wide GA | Product-wide only with an allowlisted tail; leading qualifiers scope the claim; 32 new table rows | yes (96 tests) |
| 2 | Minor | Dry-run 403/429 block drops Retry-After, so acknowledgement is accepted the next day | block keeps url, status, retry_after, blocked_at | yes |
| 3 | Minor | Approver may equal the budget author | `APPROVAL_SELF_ATTESTED`; missing author refused | yes |
| 4 | Minor | Transport issue-table check not pinned by a test (mutant survived) | `__new__` + `object.__setattr__` test | kills the mutant |
| 5 | Minor | Item-wide future-GA veto not pinned (mutant survived) | cross-sentence future case | kills the mutant |
| 6 | Minor | Identity in-run-review guard not pinned (mutant survived) | open review + corroborated link test | kills the mutant |
| 7 | Minor | D16 batch dependence undocumented | docstring and pinning test | pins behaviour |

## Checked and confirmed by the reviewer (v1, unchanged in v2)

- **Record ids:** 400 random multi-batch splits gave zero mismatches. No ordinal is used for collisions. The 34 AI-DLC golden rows are unchanged.
- **Permission gate:** enforced at the point of use on every traced path, including dry-run steps 2, 4, 5, 11, 12, 14 and 15. Refusals become STOPPED steps, never success. A registry change after the ACQUIRE decision is refused before any request.
- **Transport and test hook:** only issued synthetic transports are accepted. No `kiro_*` module imports a network module. `_testing_permit` has no reference outside `tests/`.
- **Retry-After:** every invalid form tried fails closed.
- **Recovery:** append-only and idempotent. It refuses a changed or invalid digest.
- **Dry run:**
  - writes only below the system temp directory;
  - refuses real and `kiro-*` ids;
  - requires the synthetic marker;
  - has no publish flag;
  - is not wired into `cli.py` or the scheduled tasks.
- **Default site build:** has no Kiro route.
- **Protected paths:** no diff under `data/`, `docs/evidence/`, `sources.json`, `scripts/`, `.github/`, `gate.py`, `permission_gate.py`, `analysis.py`, `agentic.py`, `dual.py` or `cli.py`.
- **Existing tests:** every change to an existing test keeps its intent. The changes are tightenings or switches to issued synthetic transports.

## Mutation testing (hand-picked mutants; not a mutation score)

| Round | Mutants | Killed | Survived |
| --- | --- | --- | --- |
| v1 | 22 guard flips on a copy of the repository | 18 | 4: M3 issue table, M6 future veto and M11 in-review guard (all fixed with tests), plus M13, which is probably equivalent (removing the canonical sort in `resolve`, members are re-sorted later) |
| v2 | 11 breaking edits of the new code: separation check, case and trim, lead, tail, announced gap, `of <name>`, block fields, header case, `blocked_at`, no-author refusal | 11 | 0 |

These counts cover hand-picked guards only. They are not a mutation score for the repository.

## v2 open Minor items (non-blocking, recorded as residual risk)

1. Labels before the claim are not qualifiers. "Tokyo: Kiro is generally available." and "Kiro (Enterprise) is generally available." still give product-wide GA.
2. `build_input` splits sentences on a single newline, so "generally available\nfor Enterprise." gives GA. The dry run normalises whitespace first and is not affected.
3. The rules fail closed, so common product-wide wording becomes UNKNOWN: announcement openers, "Starting today,", "(GA)" and the Japanese "<date>に一般提供を開始".

The v2 reviewer also ran adversarial phrasings outside the fixture: "for Enterprise.", "— for EU customers only.", "(beta channel).", "Generally available: Kiro, for teams." and "エンタープライズ向けに一般提供". None of them gives product-wide GA. Of 68 scoped phrasings, 60 no longer give product-wide GA. The other 8 were GA before as well: subject-name variants, a separate fragment sentence, and the labels in item 1.

Approver separation compares labels only (`synthetic_human` and `synthetic-human` differ). This is documented as a label check and not a signature, so no finding was raised.

## Result

XR-2 acceptance condition "Critical and Major findings: 0" is met at `6ac5255`. The documentation commit that follows changes no code.
