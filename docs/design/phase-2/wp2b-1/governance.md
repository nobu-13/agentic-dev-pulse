# WP2b.1 repository governance proposal (not applied)

Status: PROPOSAL. No CODEOWNERS file was added and no repository setting was changed. Read-only `gh api` calls on 2026-12-12 are the
basis of the "Current" column.

## Problem

The guard (`src/adp/evidence_guard.py`), its tests, the pinned constants, both manifests, the ledger and `.github/workflows/build.yml` can
be edited together in one pull request. Code cannot detect an edit to itself, so the last control is a rule outside the repository content.

## Current state (VERIFIED, read-only)

| Item | Value |
|---|---|
| Repository | public, owned by a personal account (`owner.type = User`) |
| Ruleset `main-human-gate` (id 28970322) | active on the default branch, no bypass actors; rules: `deletion`, `non_fast_forward`, `pull_request` (1 approving review, stale reviews dismissed, thread resolution required, `require_code_owner_review: false`, merge methods merge, squash and rebase) |
| Classic branch protection on `main` | none (HTTP 404) |
| Required status checks | none in the ruleset |
| CODEOWNERS | none (`.github/` has `ISSUE_TEMPLATE` and `workflows` only) |
| PR authorship | agent PRs are authored by `kiro-agent[bot]`; PR #16 was merged by `nobu-13` with a merge commit |

## Options

| Control | What it stops | Limit in this repository | Recommendation |
|---|---|---|---|
| Required status check `build / python` (ruleset rule `required_status_checks`) | Merging while the strict guard fails | A check proves only what the checked code says; a PR that edits the guard can make its own check pass | Add. Needed for the strict mode to block anything. |
| CODEOWNERS for the protected paths, plus `require_code_owner_review: true` | A protected path merging without the owner's approval | With one human, the owner is the only code owner. GitHub does not let an author approve their own PR, so an owner-authored PR touching these paths cannot merge without a bypass. Agent PRs are bot-authored, so the owner can approve them. | Add, scoped to the paths below. |
| Required approving reviews (already 1) | Unreviewed merges | The reviewer is the same single human for every PR | Keep |
| `non_fast_forward` and `deletion` (active) | Force push and deletion of `main`, which is the history-rewrite case the guard cannot see (`design.md` section 4) | Covers `main` only; feature branches can still be rewritten, which is why pinned frozen entries exist | Keep |
| Allowed merge methods: merge commit only for PRs touching `docs/evidence/` | Squash or rebase merges dropping commit `c86e76ae`, the extended manifest baseline that strict mode requires | Rulesets set merge methods per branch, not per path. Restricting `main` to merge commits affects every PR. | Human decision: either restrict `main` to merge commits, or accept that a squash merge needs a follow-up WP to re-anchor the baseline |
| Push rulesets restricting file paths | Changes to listed paths at all | Blocks legitimate guard maintenance too; availability on a personal public repository is UNKNOWN | Not recommended now |
| Classic branch protection | Same as the ruleset | Duplicates the ruleset | Not needed |

Suggested CODEOWNERS content (to be added by a human or a WP allowed to edit `.github/`):

```
/src/adp/evidence_guard.py                         @nobu-13
/tests/adp/test_adp_evidence_guard.py              @nobu-13
/tests/adp/test_adp_evidence_guard_strict.py       @nobu-13
/tests/adp/test_adp_technical_evidence_audit.py    @nobu-13
/docs/evidence/                                    @nobu-13
/.github/                                          @nobu-13
```

## What stays a human control

* Reading the diff of any PR that touches the paths above. The pinned constants sit next to the code they protect, so the diff shows them.
* Deciding the merge method of PR #18.
* Approving any change to the ruleset. Agents must not change settings (`docs/ops/ruleset-recheck.md`).
