# Disposition of independent re-review v3

Source: `.agents/tasks/task-integrated-content-improvement/2026-12-11-140430-review.md`. Reviewer: separate review agent, model UNKNOWN. This is an independent-agent review, not a different-model review. Scope: v2.11.4 how-to-use-11 and applicability-2 after REVIEW-V2-01 and REVIEW-V2-02. Verdict: APPROVED.

## Result and digest

| Version | v3 result | Digest the reviewer assessed | Current Review Digest | Status |
|---|---|---|---|---|
| v2.11.4 | PASS_WITH_NOTES | `5bb6283d84665f821c6c688cfe6e3311ea55b09d4f4db566046f9827a861977b` | same | covered by the review |

The reviewer recomputed the digest with `adp.publish_check.review_digest` on `candidates/v2.11.4/record.json`. It equals `change-log.json`, `state.json` and `review-package/v2.11.4.md`. Official source: CHANGELOG at tag commit 61fdb122, L137, L140 and L141.

## What the reviewer confirmed

- how-to-use-11 (EN and JA) opens with the instruction to handle exit 2 in `aidlc unit` calls and in `aidlc system rollback`, `versions install` and `versions prune` calls, and to use `--help` or `-h` only to read usage. This agrees with L140 and L141.
- The second sentence on `--dry-run` is the corrected one (before, the flag was ignored and the command ran).
- applicability-2 (EN and JA) ends the clause with "instead of switching it to Kiro CLI (V2)", the CHANGELOG wording at L137.
- The Summary, Quick Summary 1, `applicability-1`, `compatibility-6` and `compatibility-7` do not conflict with the restored claim.

## Issue disposition

| # | Issue | Disposition |
|---|---|---|
| 1 | Dry-run advice not in the CHANGELOG (LOW, confirmed) | Not fixed, by decision. "A script that meant a dry run should drop the call instead" in how-to-use-11 is an INFERENCE, not a CHANGELOG statement. It is the safe direction, it replaced the original unsafe wording ("deleting the flag makes it run for real"), and v1 and v2 accepted it. Rewording would change the Review Digest and make this v3 result STALE, so the text is kept. A human approver should accept this inference knowingly; the Gate item stays REVIEW. |

The reviewer's "Watch for" item (the package showing STALE for v2.11.4 until this result is recorded) is resolved by recording the result in `results.json` and regenerating `review-package/`.

## Limits

The reviewer read `change-log.json`, claims 77, 85, 92, 93 and 105 to 110 of `record.json`, the Summary and Quick Summary in EN, the Summary in JA, and CHANGELOG L12, L137, L140 and L141. It did not re-read other claims, other candidates, `output_sha256` internals or the LINK and QUOTE hashes. Not detected is not the same as absent. No `HUMAN_APPROVED`, no push.
