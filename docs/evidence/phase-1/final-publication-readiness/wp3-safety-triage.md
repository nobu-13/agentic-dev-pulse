# WP3: final safety triage of the open safety REVIEW items

Scope: the 13 "Likely false alarm" rows of `docs/evidence/phase-1/integrated-content-improvement/review-package/triage.md` and the 3 rows fixed earlier (FEAT005-TRIAGE-01 to 03). For each item the EN and JA text of the candidate was read and compared with the CHANGELOG of `awslabs/aidlc-workflows` at the fixed commit of the record (fetched with `gh api repos/awslabs/aidlc-workflows/contents/CHANGELOG.md?ref=<commit>`, VERIFIED). NOT_EXECUTED: no delete, sync, rollback, purge or guard-disable command was run. The Quality Gate rules were not changed and no warning was suppressed: the Gate still flags the same items.

Classes used: DANGEROUS (recommends a dangerous operation), SPEC (explains an official specification), DEPRECATED (explains a deprecated or removed feature), PROTECTION (explains a protection feature), MIGRATION (legitimate migration step), RESTORE (step that restores safety), FALSE_POSITIVE (the flagged word is not an operation).

Fixed commits: v2.1.3 `c95070e`, v2.1.4 `b61e0ed`, v2.1.6 `d341522`, v2.10.0 `2a88385`, v2.11.4 `61fdb12`, v2.11.5 `30d674e`, v2.12.0 `a278ff7`, v2.3.0 `29a31f7`, v2.7.0 `96b11d3`. L numbers are CHANGELOG lines at that commit.

## Classification of the 13 items

| # | Version | Place | Class | Source | Final disposition |
|---|---|---|---|---|---|
| 1 | v2.1.3 | constraints-1 (ja) | PROTECTION | CHANGELOG L7, L10: the guard and its two bypasses, named for automated dry runs | Kept as is. States what the CHANGELOG says; it does not tell the reader to switch the guard off. Human confirms. |
| 2 | v2.1.4 | summary (en) "must drop them" | DEPRECATED, MIGRATION | L7: CI or scripts that passed `--test-run` or ran `enable-test-run` must drop them and drive gates normally | Kept. The flags are removed by the release; dropping them is the required migration. EN and JA now also say "drive gates normally" (edit FEAT003-FPR-01). |
| 3 | v2.1.4 | summary (en) bypass sentence | PROTECTION | L7, L11: `AIDLC_SKIP_ARTIFACT_GUARD=1` is the sole remaining bypass, named for synthetic CI runs that drive transitions against bare fixtures | **Edited.** The Summary lacked the scope. It now says the variable is named only for synthetic CI runs against bare fixtures, does not approve gates, and is not for normal CI runs. Cannot now be read as advice to disable the guard in normal CI. |
| 4 | v2.1.4 | summary (ja) "完全に削除します" | DEPRECATED | L7: the release removes the flag and Test Run Mode | Kept. Describes the release, not an action for the reader. Same edit as row 3 adds the scope in JA. |
| 5 | v2.1.4 | how-to-use-4 (en) | PROTECTION | L7 upgrade note | Kept. Already limited to synthetic CI against bare fixtures and says it skips the guard and does not approve gates. Gate flags it because it names a bypass. Human confirms. |
| 6 | v2.1.4 | quick_summary[4] (ja) "削除された" | DEPRECATED | L12: removed audit items | Kept. Asks the reader to check whether removed items are used. No destructive step. It also states that the guard variable does not approve gates. |
| 7 | v2.10.0 | how-to-use-4 (ja) "取り除きます" | MIGRATION | L14: retired `--init` and `--force` are consumed, unknown positionals are rejected | Kept. Removing retired flags from an intent-create call is harmless clean-up; `--force` is a retired flag here, not a forced action. Human confirms. |
| 8 | v2.11.4 | how-to-use-11 (en) | PROTECTION, SPEC | L141: `aidlc system rollback ...` exits 2 for a flag it does not read (such as `rollback --dry-run`), where before the command ran | Kept, verified (see special checks). It warns that `--dry-run` never made rollback a dry run and tells the script to drop the call. |
| 9 | v2.11.5 | how-to-use-5 (en) | PROTECTION, SPEC | L76: `workspace-sync` has no dry-run or status mode; a word it does not take (`--dry-run`, `status`) is refused, where each ran a real sync | Kept, verified (see special checks). |
| 10 | v2.12.0 | compatibility-17 (en) | FALSE_POSITIVE, SPEC | L10: work or spaces can no longer be named `delete` | Kept. `delete` is a reserved name; nothing is deleted. |
| 11 | v2.3.0 | quick_summary[2] (en) "drop records" | FALSE_POSITIVE | L11: drop records of skipped plugin merges are shown by `/aidlc --doctor` | Kept. Read-only viewing; "drop" is a noun. |
| 12 | v2.7.0 | applicability-2 (ja) "削除する" | MIGRATION | L8: a merge-copy upgrade must also remove the stale `skills/aidlc-application-design/` runner | Kept. The official source requires removing an outdated AI-DLC runner, not user data. Legitimate warning stays. |
| 13 | v2.7.0 | constraints-4 (ja) "削除または上書き" | RESTORE | L15: a reported `disableAllHooks` must be removed or overridden in an editable layer | Kept. Removing that setting turns hooks back on; it restores a protection. |

Rows already fixed earlier (unchanged by this task): v2.1.3 how-to-use-4 (FEAT005-TRIAGE-01, unscoped bypass imperative, now scoped), v2.1.6 how-to-use-3 (FEAT005-TRIAGE-02, what the bypass switches off), v2.10.0 compatibility-1 (FEAT005-TRIAGE-03, accuracy of the retired-flag requirement).

Result: 0 of 13 is a DANGEROUS recommendation. 2 Summaries edited for scope (rows 3, 4 and v2.1.6 below). 11 items are kept unchanged and listed for human confirmation. No item was dismissed as a false positive unless the flagged word is not an operation (rows 10, 11).

## Special checks

- **v2.1.4 Summary (VERIFIED).** Before: "the only remaining way around the artifact guard is `AIDLC_SKIP_ARTIFACT_GUARD=1`" with no scope. After (EN and JA, edit FEAT003-FPR-01): the variable is named by the CHANGELOG only for synthetic CI runs that drive transitions against bare fixtures, does not approve gates, and is not for normal CI runs. Quick Summary 2, 3, 5 and how-to-use-4 and aws-developer-impact-1 already carried this scope.
- **v2.1.6 (VERIFIED).** how-to-use-3 (EN and JA), specific-changes-5 and constraints-1 already state that `AIDLC_SKIP_HUMAN_PRESENCE_GUARD=1` is for synthetic CI against bare fixtures with no human turn, that it disables the approve/answer gate and the Kiro `preToolUse` floors alike (L13 and its last bullet), and that it is not to be set where a person should approve. The Summary only said "a new bypass variable exists for synthetic CI". After edit FEAT003-FPR-02 the Summary (EN and JA) names the variable and what it disables. Nothing beyond L13 is claimed. Not disabled by it (not stated by the CHANGELOG, so not claimed): the artifact guard of 2.1.3.
- **v2.11.4 (VERIFIED, no edit).** how-to-use-11 against L140 (`aidlc unit` commands print usage for `--help` and exit 2 for a word or option they do not take, where both were ignored) and L141 (`system rollback`, `versions install`, `versions prune`: usage and exit 0 for `--help`, exit 2 `unknown <command> option <flag>` for e.g. `rollback --dry-run`, where before the command ran). The text says exit 2 must be handled, `--help` is for usage only, `--dry-run` never made rollback a dry run, and a script that meant a dry run should drop the call. A reader who follows it does not run a rollback. applicability-2 against L137 (`--harness kiro` now selects Kiro; a refresh handed over by a tool from 2.11.3 or earlier with `--harness kiro` exits 2 without a terminal instead of switching it to Kiro CLI (V2); use `--harness kiro-ide`) matches. It does not mention rollback. The how-to-use-11 and applicability-2 text of the current candidate is the one restored by `review_fix_v2.py.txt`.
- **v2.11.5 (VERIFIED, no edit).** how-to-use-5 against L76: the refused words ran a real sync before (repositories cloned, managed `.gitignore` block rewritten, `aidlc.code-workspace` written). The text says there is no dry-run mode, that removing the word makes the call run a real sync, and that a script meant to change nothing should drop the call, and gives `--help` for usage (L76: `--help` changes nothing). how-to-use-6 against L52 (`worktree purge` without its flag name deleted every parked attempt for the slug, the only copies kept): the text tells the reader not to make a failing call pass by deleting the word, to give the value with its flag name, and to check the call before running it. Neither text recommends an unintended sync or delete.

## Human final-confirmation list

Items kept unchanged that still need a human to accept them knowingly (the Gate flags stay):

1. v2.1.3 constraints-1 (ja), v2.1.4 how-to-use-4 (en): name a protection bypass, scoped as in the CHANGELOG.
2. v2.1.4 Summary en and ja (edited, FEAT003-FPR-01) and v2.1.6 Summary en and ja (edited, FEAT003-FPR-02): confirm the added scope wording.
3. v2.1.4 summary (ja) and quick_summary[4] (ja), v2.10.0 how-to-use-4 (ja): removal words describe releases or retired flags.
4. v2.11.4 how-to-use-11 and v2.11.5 how-to-use-5 and how-to-use-6: warnings about rollback, workspace-sync and worktree purge; confirm the "drop the call" advice.
5. v2.7.0 applicability-2 (ja): removal of the stale runner is a real instruction from the official source.
6. v2.12.0 compatibility-17, v2.3.0 quick_summary[2], v2.7.0 constraints-4: false positive or safety-restoring text.

## Edited candidates (independent re-review needed for the changed parts)

| Version | Edit | Changed locations | Old Review Digest | New Review Digest | Old output_sha256 | New output_sha256 | Record Hash (`content_sha256`, unchanged) |
|---|---|---|---|---|---|---|---|
| v2.1.4 | FEAT003-FPR-01 | `summary.en`, `summary.ja` | `bccdfa7e5eb70e66cf073d138da10d87affa664cd29c2d37d94c7d13448c7c10` | `64f04aa980360164479901bb29a2aa2b6762b0d03dcbdaf0a1fde5c05831ed18` | `c867a474ced19a216c8155fc57c5a6177e11bd032c52918c81fc1be416e69951` | `b52feeab821c4f21bd837f14bbb056f48187d909915e2f415317aa589877da79` | `857bac4d280142f02d0b1cfdfde7d31ee07a532d89d19e74aac34150069ebb02` |
| v2.1.6 | FEAT003-FPR-02 | `summary.en`, `summary.ja` | `08c4f7f486c071e6db7784425c186d2ab88a967c8fbe98c4fab09ccee43e3bc7` | `d76965700736b272b9179ae03a96ae7b7db393e2ba046539464b98cc24dfc303` | `0af34449ec902d8b882f129a5776c0535886e7d1110ce9e79d03fe1406f2b9aa` | `9c9607f18396466418e3ef6db2f7618ad9fc0c8e45ddf9a6aa9690800ff871ed` | `a99bcfe5f053c5ad82805f9a57d1736b47d8d4d7966623d5014e48afa9ec3dc6` |

Method: `wp3-wp4/wp3_summary_edit.py.txt` (same method as `triage_edit.py.txt`; edit of the agent output, not a new analysis, `content_revision.is_new_analysis` false). `fix-log.md`, `review-package/` and `wp7/offline-verification.json` were regenerated with `fix_log_digest_sync.py.txt`, `scripts/integrated_review_package.py` and `scripts/integrated_wp7_verify.py`. The review package shows STALE for v2.1.4 and v2.1.6 until an independent re-review records the new digests in `independent-re-review/results.json` (NOT_EXECUTED here). The v2.11.4 row of the package was already STALE before this task (digest `5bb6283d...` not read by a reviewer).
