# POC-07A Design Handoff to Phase 1

Repository: `nobu-13/agentic-dev-pulse`
Baseline `main` SHA: `3963e9c2e95d56c42ff26e0897861c2bbbd72b85`

Status: **design principles.** Nothing here is implemented. Complements `docs/evidence/phase-0/poc-05c/design-handoff.md` and does not change it.

Supporting documents: `human-gate-verification-report.md`, `risk-acceptance.md`.

## 1. POC-07A judgment

Conditional PASS. Production safety is not fully proven.

## 2. Design principles

1. **Pre-write Integrity Gate is mandatory.** Validate payload before any API call.
2. **Post-write Integrity Gate is mandatory.** Re-read the written content and compare its SHA-256 with the expected value.
3. **Reject empty or invalid payloads before API submission.** (Cause: 4b wrote a zero-byte file (invalid JSON).)
4. **Do not rely on temporary file persistence.** Generate, validate, hash, encode, and send within one process where possible (4b-R1 pattern).
5. **Do not run pre-write checks and the write in parallel.** The write starts only after the checks pass.
6. **On verification failure, create no public PR.**
7. **No direct writes to `main`.**
8. **Keep the Human Gate.** Required PR, 1 approval, stale approval dismissal, conversation resolution, no force push, no deletion, no bypass actors.
9. **Do not implement Agent merge logic.** A human approves and merges.
10. **Do not treat commit author, `merged_by`, or PR author as proof of who acted.** Use them only as hints.

## 3. Known limits to carry forward

- Principle 9 is an operating rule, not a permission boundary.
- Last-push approval is disabled by owner decision (`risk-acceptance.md`, RA-1).
- Causes of the 4c, 4d, and 4e rejections are UNKNOWN.

## 4. Open issues handed over to Phase 1

None of these issues is resolved. None blocks the start of Phase 1 development.

### 4.1 Required before release

6. **Re-test unapproved-merge rejection under the final Ruleset (Ruleset 28970322 configuration).** This is a mandatory verification before release. The 4d result predates disabling last-push approval.

### 4.2 To be decided in Phase 1

For each item, Phase 1 decides the response policy and whether it affects the release decision. Until then, none is treated as resolved.

1. Identify the actual API authentication path.
2. Minimize permissions.
3. Determine the exact cause of Ruleset-change rejection (4e).
4. Determine the exact cause of direct-write rejection (4c).
5. Determine the exact cause of unapproved-merge rejection (4d).

(Numbering matches `risk-acceptance.md` section 3, in which the re-test is item 6.)
