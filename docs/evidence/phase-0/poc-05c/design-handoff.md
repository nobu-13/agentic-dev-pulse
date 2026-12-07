# POC-05C Design Handoff to Phase 1

Repository: `nobu-13/agentic-dev-pulse`
Baseline `main` SHA: `a59ddc2999e7815aed475894dfaac48e690f9307`

Status: **design proposal.** Nothing here is implemented. Items marked UNVERIFIED are not guarantees. This document complements `docs/evidence/phase-0/poc-05b/design-handoff.md` and does not change it.

Supporting reports: `scheduled-runtime-report.md`, `rest-api-delivery-report.md`.

## 1. POC-05C final judgment

| Question | Judgment |
|---|---|
| Can a Scheduled Task start automatically? | Yes (REPORTED) |
| Can a Scheduled Task obtain the repository automatically? | No. Root cause UNKNOWN |
| Can a Scheduled Task launch a Custom Workflow directly? | Not adopted. Autonomous mode and Workflow tools are not available together (REPORTED) |
| Can the repository be obtained another way? | Yes, by explicit `git clone` of a public repository (REPORTED) |
| Does the platform collect Evidence into a PR automatically? | No (REPORTED) |
| Can a session deliver a file and a PR through the REST API? | Yes, once, with a synthetic file (PR #5) |
| Is that delivery path production-ready? | No. Authentication path, permissions, enforcement, and recovery are unresolved |

**POC-05C result: the feasibility of the candidate architecture is established with conditions. The production readiness of the write path is not established.**

## 2. Primary candidate architecture

```
Kiro Scheduled Tasks
  -> Repository Bootstrap
  -> Deterministic Collector
  -> Autonomous / Sub-agents
  -> Quality Gate
  -> GitHub REST API
  -> Pull Request
  -> Human Gate
  -> GitHub Actions / GitHub Pages
```

Status of each stage:

| Stage | Evidence so far |
|---|---|
| Kiro Scheduled Tasks | Auto-start verified (REPORTED). |
| Repository Bootstrap | Explicit `git clone` of a public repository, with HEAD SHA check (REPORTED). Private repositories UNVERIFIED. |
| Deterministic Collector | Exists as POC code (`scripts/poc-04d/collect.py`). Not tested inside a Scheduled Task. |
| Autonomous / Sub-agents | `coder` Sub-agent delegation worked (REPORTED). |
| Quality Gate | Exists as POC code (`scripts/poc-04d/quality_gate.py`). Not tested inside a Scheduled Task. |
| GitHub REST API | One synthetic single-file PR (VERIFIED on GitHub). |
| Pull Request / Human Gate | A human merged PR #5. Not technically enforced. |
| GitHub Actions / GitHub Pages | Out of scope for POC-05C. UNVERIFIED. |

## 3. Design principles

1. **Do not depend on automatic repository fetch.** Bootstrap explicitly and verify the commit SHA before any work.
2. **Do not require a Custom Workflow for scheduled runs.** Workflows are an optional extension.
3. **Multi-model analysis is optional.** The pipeline must work with a single model plus deterministic checks.
4. **Keep collection, analysis, validation, and publication loosely coupled.** Each stage reads and writes defined artifacts, so a stage can be replaced or rerun alone.
5. **Treat the REST API write path as an independent component.** It takes a validated artifact set as input, and nothing else in the pipeline writes to GitHub.
6. **Do not assume a new PAT will be issued.** Design for the access the platform already gives, and keep the write component replaceable if that access changes.
7. **Never write directly to `main`.** All changes go through a branch and a PR.
8. **The Human Gate is mandatory.** AI does not approve, merge, or publish.
9. **Keep extensibility through the Product Registry, Category Registry, and Source Registry**, as defined in the POC-05B handoff.
10. **Do not treat an unconfirmed authentication path as a permanent guarantee.** Record it as a dependency with a fallback plan.

## 4. Component notes

### 4.1 Repository Bootstrap
- Input: expected `main` SHA, taken from a trusted place (not from collected content).
- Steps (design): clone over HTTPS, compare `HEAD`, `origin/main`, and remote `main` to the expected SHA, require a clean working tree, stop on any mismatch.
- Open: how the expected SHA is maintained for recurring runs. A fixed SHA does not fit production. Choose between "latest `main` after check" and "pinned release", then record the decision.

### 4.2 Deterministic Collector and Quality Gate
- Reuse the POC-04D/05B design: Source Completeness Gate, Source Inventory, and Analysis Coverage Gate remain Phase 1 MUST items.
- Gates run before any write to GitHub. A failed gate produces no PR, or a PR clearly marked as failed. Decide which in Phase 1.

### 4.3 REST API write component
- Single responsibility: create a branch from a verified base SHA, add the files, open one PR.
- Requirements (design): a deterministic branch name per run, a pre-write check for existing branch or PR, SHA-256 comparison after writing, no write if the base SHA moved, and no force update.
- Multiple files: prefer a design that creates one commit (Git Data API: blobs, tree, commit, ref) over several Contents API calls. This is an INFERENCE from API behavior. It was not tested.
- Never touches `main`, never merges, never approves.

### 4.4 Human Gate
- Today the gate is a process agreement only, because Branch Protection is not set.
- Phase 1 must define a technically enforced gate (required review, restricted merge, protected branch rules). Details go to POC-07.

## 5. Phase 1 acceptance conditions

- **Integrated verification is mandatory.** One run must go from scheduled start, through official-source collection, analysis, quality verification, to PR creation, with the Human Gate in place. This has not been performed in Phase 0.
- **Backfill of past information is not a release requirement.**
- Credit consumption for the integrated run must be measured and recorded, not estimated.

## 6. Unresolved items

| # | Item | Owner |
|---|---|---|
| 1 | Root cause of Scheduled Task repository auto-fetch failure | Phase 1 (observe); platform |
| 2 | GitHub API authentication path and continued availability | Phase 1, POC-07 |
| 3 | Minimizing API permissions | POC-07 |
| 4 | Branch Protection and technical enforcement of the Human Gate | POC-07 |
| 5 | Safe registration of multiple files through the REST API | Phase 1 |
| 6 | Recovery from partial failure | Phase 1 |
| 7 | Idempotency of reruns | Phase 1 |
| 8 | Concurrent runs and conflict prevention | Phase 1 |
| 9 | Prompt Injection defenses | POC-07 |
| 10 | Integrated verification (schedule to PR) | Phase 1 (mandatory) |
| 11 | Credit consumption in production | Phase 1 |

## 7. Handoff to POC-07 (security)

POC-07 should take over:
- Identify and document the authentication path in use, and the effect if it is revoked or changed.
- Define the minimum permission set for the write component, and confirm it with a test using a narrower permission if the platform allows.
- Branch Protection and required review settings that make the Human Gate technical.
- Commit signing policy (current commits are unsigned).
- Prompt Injection: collected external text must be treated as data. Define separation between collected content and agent instructions, and limits on what a session may write or read.
- Prompt rules are instructions, not access control. `scheduled-task-prompt.md` already says so. Do not rely on them as a security boundary.
- Commit author versus PR creator mismatch (author `nobu-13`, PR creator `kiro-agent[bot]`). Decide what provenance signal is acceptable.
- Protection against writes outside the intended paths.

## 8. Risks and assumptions

- The Scheduled Task and REST API results come from limited runs on one day. Repeatability is UNVERIFIED.
- The authentication path may change. The write component must be replaceable (for example, a GitHub Actions based writer) without changing the other stages. INFERENCE as a fallback option, not tested.
- Public repository bootstrap is the only tested bootstrap.
- Credit figures are estimates from one synthetic run (1.00 credit, 1 min 36 s, REPORTED).
