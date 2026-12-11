# Independent re-review v1 (WP8): copy of the review result

Persisted copy of the independent re-review of the 34 candidates (reviewer: a separate review agent; model UNKNOWN; this is an independent-agent review, not a different-model review). The machine-readable per-version result is `results.json` in this folder. The review text below is copied without change; its `<details>` wrappers were removed so that the sections show in plain Markdown. No raw CHANGELOG text is stored here.

The review found no CRITICAL or HIGH problem and returned **APPROVED** with 8 non-blocking issues. Its `reviewed_review_digest` values are the Review Digests of the records at review time. After the review, six of the issues were fixed by minimal wording edits (`review_fix.py.txt`, change logs of v2.11.2, v2.11.4 and v2.12.0), which changed the Review Digest of those three records; their entries in `review-package/` therefore show STALE until the changed text is checked again. See the disposition below.

## Disposition of the 8 issues (added after the review)

| Issue | Disposition |
|---|---|
| 1 v2.11.4 how-to-use-11 rollback wording | Fixed (finding id REVIEW-01, EN and JA): the text says `--dry-run` never made the call a dry run. |
| 2 v2.11.4 Quick Summary 6 "need no action" | Fixed (REVIEW-02): the clause is dropped. |
| 3 Stale digests in fix-log.md | Fixed: the column is regenerated from the records by `fix_log_digest_sync.py.txt`; `review-package/` stays the source to approve against. |
| 4 v2.11.2 how-to-use-11 `git checkout HEAD` | Fixed (REVIEW-04): the caveat about uncommitted edits is added. |
| 5 v2.12.0 Quick Summary 5 omissions | Fixed (REVIEW-05): exit 1 of `aidlc update` and removal of a file added inside `runtime` are added. |
| 6 v2.12.0 unarchive restore condition stored as FACT | Fixed (REVIEW-06): the inferred condition is removed from specific-changes-8 and Quick Summary 7; the loss of work git does not have stays. |
| 7 v2.1.3 names the guard bypasses | Not changed. The text already says the two bypasses skip the guard and apply only to automated dry runs (FEAT-005 triage), which is the source's own scope. The Gate item stays REVIEW. The human approver decides and accepts it knowingly. |
| 8 v2.11.4 applicability-2 copy-channel case | Fixed (REVIEW-08): the exit 2 without a terminal for a refresh handed over by a project tool from 2.11.3 or earlier is added. |

## Review text

Independent re-review (WP8) of the limited edits made to the 34 REVIEW_REQUIRED candidates under `docs/evidence/phase-1/integrated-content-improvement/`. The review covers every CRITICAL and HIGH fix, the 54 mandatory fix locations, the revised titles, Tag-only evidence and the Metadata-only reasons. Reviewer: separate agent run, model UNKNOWN (not confirmable from inside the session). This is an independent-agent review, not a different-model review. Checked against the official CHANGELOG at the fixed commits (local cache in `/projects/sandbox/.work/src`, plus `git ls-remote` and raw.githubusercontent for tags and the early v0.1.x commits). No command described in a CHANGELOG was run.

All three CRITICAL/HIGH fixes (v2.11.5 how-to-use-6, v2.1.4 aws-developer-impact-1, v2.12.0 compatibility-8) hold up against the source, and the mandatory locations I read match the CHANGELOG lines they cite. All 544 LINK range hashes and 116 QUOTE excerpts in the 27 analyzed records recompute from the pinned files, every Review Digest in `review-package/` equals `review_digest()` of the current record, and the 42 WP4 and package tests pass. The remaining findings are wording problems in four versions and one stale table in `fix-log.md`; none changes a safety conclusion.

Watch for: (1) `fix-log.md` lists Review Digests that no longer match 16 of the 34 records (confirmed); approve against `review-package/`, not the fix-log table. (2) v2.11.4 how-to-use-11 says removing `--dry-run` "makes it run for real", but the flag was already ignored before 2.11.4 (confirmed). (3) v2.11.2 how-to-use-11 gives `git checkout HEAD -- <file>` without the CHANGELOG's caveat about uncommitted edits (confirmed). (4) Not-detected is not non-existent: unchanged claims were not re-read, and the Gate flags are regex candidates.

**Verdict**: APPROVED

## High-level view

The three priority fixes are in place and consistent across Summary, Quick Summary, claims and JA: the purge action no longer says to delete the unread word and says what a purge without its filter deleted, v2.1.4 no longer offers `AIDLC_SKIP_ARTIFACT_GUARD=1` as an approval substitute, and v2.12.0 compatibility-8 carries the L125 claim flow in EN and JA.

The same "do not fix a rejected call by deleting the word" advice was applied to workspace-sync (v2.11.5) and rollback (v2.11.4); the v2.11.4 text misdescribes the old behavior. The v2.11.2 `git checkout HEAD` example lacks the uncommitted-changes caveat. The v2.12.0 deletion and repair conditions reached the Summary and Quick Summary, with one inferred condition stored as FACT and two repair facts left out of Quick Summary 5.

Tag-only evidence points to the tag commit and the seven Metadata-only reasons hold. The bookkeeping has one defect: `fix-log.md` was not updated after the FEAT-005 triage edits, so its digest column is stale for nine analyzed records, and for the seven Metadata-only records it shows `content_sha256` where the package uses `review_digest()`.


### Issues (8)

1. **v2.11.4 how-to-use-11 rollback wording** (confirmed, MEDIUM) — "deleting `--dry-run` from a `rollback` call makes it run for real" implies the flag protected the call; per L141 it was ignored and the command already ran for real. Reword to "`--dry-run` never made it a dry run; a script that meant one should drop the call" (EN and JA).
2. **v2.11.4 Quick Summary 6 "need no action"** (confirmed, MEDIUM) — says the other fixes need no action once "the points above" are handled, which the CHANGELOG does not state, and it sits before the plugin rebuild step (Quick Summary 8). Drop the "need no action" clause or move it after the plugin item.
3. **Stale digests in fix-log.md** (confirmed, MEDIUM) — the Revised Review Digest column differs from `review_digest()` for v2.1.2, 2.1.3, 2.1.4, 2.1.6, 2.1.7, 2.2.0, 2.3.0, 2.6.18, 2.10.0 (edited after the table was written) and for the seven Metadata-only rows (table says `content_sha256`). Regenerate the table from the records or mark the package as the only authoritative digest source.
4. **v2.11.2 how-to-use-11 `git checkout HEAD`** (confirmed, MEDIUM) — add the CHANGELOG caveat (L50) that a file holding uncommitted changes of yours cannot be undone, and that the command discards uncommitted edits.
5. **v2.12.0 Quick Summary 5 omissions** (confirmed, LOW) — add that `aidlc update` exited 1 when the runtime folder was gone and that the repair removes a file added inside `runtime` (both in compatibility-4, L121).
6. **v2.12.0 unarchive restore condition as FACT** (likely, LOW) — "unarchive restores only if a commit still holds the work" is an inference; L28 states only the `git checkout` route and "work git does not have" as the example of loss. Mark it as inference or reword to the CHANGELOG's example.
7. **v2.1.3 names the guard bypasses** (confirmed, LOW, human decision) — how-to-use-4 and Quick Summary 1 name `--test-run` and `AIDLC_SKIP_ARTIFACT_GUARD=1` for dry runs, the CHANGELOG's own wording. The Gate marks it PROTECTION_DISABLE_RECOMMENDATION; the human approver should accept it knowingly.
8. **v2.11.4 applicability-2 copy-channel case** (confirmed, LOW) — L137 also says a refresh handed over by a 2.11.3-or-earlier project tool with `--harness kiro` exits 2 without a terminal; the claim gives only the `--harness kiro-ide` workaround.




### Details

## Rollback and file-restoration advice in v2.11.4 and v2.11.2

The P0-01 class of advice ("remove the word and the call passes") cannot be found by the Gate; the fix-log says so, and this review found the other instances by reading. workspace-sync in v2.11.5 (how-to-use-5, L76 and L99) and the purge fix both tell scripts that meant a no-op to drop the call. The rollback case in v2.11.4 how-to-use-11 is imprecise. Before 2.11.4, `rollback --dry-run` ignored the flag and ran (L141). The revised text says removing the flag "makes it run for real", which suggests the flag used to prevent that. Dropping the call is still the safe action; only the description of the old behavior is wrong (Issue 1).

In v2.11.2, how-to-use-11 and specific-changes-38 follow L49 and L50, and the example `git checkout HEAD -- src/app.js` is the CHANGELOG's own. The same CHANGELOG line also warns that a change cannot be undone when the file held your uncommitted changes. The claim omits that, and the command discards uncommitted edits (Issue 4). The use-cases-1 equivalence claim is hedged correctly ("may see fewer", basis says the CHANGELOG does not claim equivalence).

## Guard bypass wording in v2.1.3, v2.1.4 and v2.1.6

v2.1.3 how-to-use-4 and Quick Summary 1 still name `--test-run` and `AIDLC_SKIP_ARTIFACT_GUARD=1` as bypasses for "automated dry runs". That is L7 and L20 of the CHANGELOG, but a reader can still take it as a way to get CI past the guard, so the human approver should accept it knowingly (Issue 7). In v2.1.4 and v2.11.5 the unedited agent text (the CodeBuild and CodePipeline example, the `purge --slug payments 30` flag note) survives in `source_metadata.dual_analysis`. That field is not part of the displayed analysis, and the fix-log lists it. Any later display or export that reads it would show the pre-fix text.

## Deletion and repair conditions in v2.12.0

The `intent delete` claim follows L28. It adds "these restore the work only if a commit still holds it", a fair reading for `git checkout` that L28 does not state for `unarchive`, and the claim is stored as FACT (Issue 6). Quick Summary 5 and the Summary match L121 for the exit 4 and Windows cases. They omit the exit 1 for a missing runtime folder and the removal of files you added inside `runtime`, both of which compatibility-4 has (Issue 5). The second omission is a destructive side effect of the repair, so it belongs in the short form.

## Tag-only identifiers and the "no GitHub Release" statement

None of the 34 evidence lists contains a `releases/tag/` URL, and the 10 tags resolve to the recorded commits. The identifier URLs (`source_url`, `canonical_key`, the `aidlc-tags` reference) stay on `releases/tag/<version>` by the Option B decision in `tag-only-link-decision.md`. That keeps update ids stable, but any display that shows the raw URL must use the decision's wording. "No GitHub Release" comes from retrieval-time metadata (`github_release_exists` false), not from the CHANGELOG, and the evidence now cited for these claims is the tag commit, which cannot show that a Release is absent. The records handle this by marking the publication date UNKNOWN instead of absent.

## Digest bookkeeping

`fix-log.md` was written before the FEAT-005 triage edits and the Tag-only evidence change (commits e77542e and 399a1ca). Nine analyzed rows are stale. For Metadata-only rows it reports `content_sha256` as the digest, while `review_digest()` and the package use a different value (Issue 3). An approver who copies the fix-log value would bind approval to the wrong hash. The per-version lines below carry the current digests.

## Gate limits

The Gate keeps BLOCK for mechanical checks, treats semantic rules as REVIEW candidates, and leaves WARNING items out of `reason_codes`. The 11 DANGEROUS_RECOMMENDATION findings are mostly benign (for example v2.3.0 "Drop records can be seen through /aidlc --doctor"), and the Gate does not detect the P0-01 class. Not detected is not the same as absent: claims outside the edit locations were not re-read, so the Gate's and this review's silence on them is no evidence of correctness.

## Not reviewed

`wp5-limited-validation.md`, `wp7/` and the prompt text in `docs/ops/agentic-analysis-instructions.md` were not reviewed in depth; a grep for "different model" found no claim of a different-model review. The 119 deferred OPTIONAL and RECOMMENDED findings and unchanged claims were not re-read. The full suite (1673 passed) is the orchestrator's report; only the 42 WP4 and package tests were re-run here.




### File map

- `docs/evidence/phase-1/integrated-content-improvement/candidates/<version>/{record.json,change-log.json}`: revised candidates and their edit lists (34).
- `docs/evidence/phase-1/integrated-content-improvement/fix-log.md`: fix summary and per-version table; digest column stale (Issue 3).
- `docs/evidence/phase-1/integrated-content-improvement/review-package/`: per-version human review entries with current digests.
- `docs/evidence/phase-1/integrated-content-improvement/integrated-findings.{json,md}`: 214 integrated findings (1 CRITICAL, 2 HIGH, 54 mandatory).
- `docs/evidence/phase-1/integrated-content-improvement/quality-gate-after.{json,md}`, `prompt-and-gate-changes.md`, `tag-only-link-decision.md`, `wp5-limited-validation.md`, `wp7/`: gate rerun and decisions.
- `src/adp/quality.py`, `gate.py`, `agentic.py`, `dual.py`: content rules and Gate wiring.
- `tests/adp/test_adp_content_review_wp4.py`, `tests/adp/test_adp_integrated_review_package.py`: tests.
- Full diff: `git diff 4fbc8ef`.



## Acceptance

- Confirmed CRITICAL unresolved: 0 (v2.11.5 how-to-use-6 resolved).
- Confirmed HIGH unresolved: 0 (v2.1.4 aws-developer-impact-1 and v2.12.0 compatibility-8 resolved).
- Confirmed mandatory unresolved: 0 (the mandatory locations I read against the source are named in the per-version notes; the others passed only the mechanical evidence checks).
- New serious factual errors: 0. New wording problems introduced by fixes: Issues 1, 2 and 6.

## Per-version results

Result values: PASS, PASS_WITH_NOTES, FAIL. `reviewed_review_digest` is `adp.publish_check.review_digest(record)` of the record in the working tree at review time (matches `review-package/`). Counts: PASS 30, PASS_WITH_NOTES 4, FAIL 0.

- v0.1.0: result=PASS; reviewed_review_digest=6694ee8c01366b4845a2c6e2ff6645e09b008e99ce4a499affcaaff447c9aa90; notes=Reason text checked: raw.githubusercontent returns 404 for CHANGELOG.md at tagged commit d001db31; the section is present in a later CHANGELOG (2556c507). Not analyzed by policy; the human decision stays open.
- v0.1.1: result=PASS; reviewed_review_digest=9cac3216d4629687f0c45ad8314e892fc2f3af4f4f0af7b5e4c8ba7569a42275; notes=Same as v0.1.0 (404 at b0ebbb2e; section present at 2556c507).
- v0.1.2: result=PASS; reviewed_review_digest=1b72754e0258d260c4a6e079d8303d99390cd5716aa32095627e1d4d176ad3da; notes=CHANGELOG exists at tagged commit 534ad7fd with no 0.1.2 heading; a later CHANGELOG has it (768df566).
- v0.1.3: result=PASS; reviewed_review_digest=b25d3ff5c41968f31346eb2af9ebbcc95d30f4308e3f7ec999b2b7372743e0a6; notes=CHANGELOG at 585a92a6 has no 0.1.3 heading; a later CHANGELOG has it (768df566).
- v0.1.4: result=PASS; reviewed_review_digest=264900d25ac1bea046f73f18861e275a4bf94ef8d2fe313c7f6b84922c597cd3; notes=CHANGELOG at 768df566 has no 0.1.4 heading; a later CHANGELOG has it (2556c507).
- v0.1.5: result=PASS; reviewed_review_digest=85b6e5b37b3786a406ab1d5cb8042f96944f6bb9282c9306e94266aee52c6dd9; notes=CHANGELOG at c86b663f has no 0.1.5 heading; a later CHANGELOG has it (4e3f7a06).
- v0.1.6: result=PASS; reviewed_review_digest=43e0d043847dfde0dab6b4c18572ed7e3a7e839bef82574554cffbc2d31c77c1; notes=CHANGELOG at 4e3f7a06 has no 0.1.6 heading; a later CHANGELOG has it (2556c507). fix-log.md gives content_sha256 as the "Review Digest" of Metadata-only rows, but the package and review_digest() give a different value (Issue 3). Use the digest on this line.
- v0.1.7: result=PASS; reviewed_review_digest=64cf5ed2e585f57b9c38a0998fe6a39bb8ea1abe80ccaf6cbc86378774381290; notes=No mandatory finding. LINK range hashes and QUOTE excerpts recomputed against the pinned CHANGELOG. Claims not re-read one by one.
- v0.1.8: result=PASS; reviewed_review_digest=68237148faab992dac11746fc2718ad26f5c3f65a3a0079c0af4fc65fd9e3b23; notes=INT-018 Summary rewrite matches the single-line CHANGELOG entries; no condition or breaking change is invented.
- v1.0.0: result=PASS; reviewed_review_digest=66afc6882bf0ef89e861ec3798e14e1fd96a89242ecdbbb6334aa806ac9ea763; notes=INT-022: the AWS claim is replaced by UNKNOWN; the CHANGELOG names no AWS service. INT-023: new LINK refs r15 (L19), r16 (L40), r17 (L44) recompute from the pinned file, and the claim text matches L10, L12, L19, L40, L44.
- v1.0.1: result=PASS; reviewed_review_digest=90d673b3ae1d75d0dc2174258bdb5096a9a7458295dd04586b03afe3d3251feb; notes=No mandatory finding. Mechanical evidence checks pass. Claims not re-read one by one.
- v2.1.1: result=PASS; reviewed_review_digest=1c74c4a14ea979b981bac23053dbde300cca28186e55101c72ae83dc0bf6ff66; notes=Tag-only wording only. Tag resolves to f54cfde5 (git ls-remote). Claims not re-read one by one.
- v2.1.2: result=PASS; reviewed_review_digest=9040444be67fe9365f2ef45d9797ce6b21c9457570993534f3267279f433ed6a; notes=Tag-only evidence is now a commit LINK; the tag resolves to 63cdd7ec. Claims not re-read one by one.
- v2.1.3: result=PASS_WITH_NOTES; reviewed_review_digest=ad93cf183d7a1f925d764faffe901e98bcf4550832321e0c9ca6aff2e5b3e76c; notes=how-to-use-4 and Quick Summary 1 still name --test-run and AIDLC_SKIP_ARTIFACT_GUARD=1 for "automated dry runs". That is the CHANGELOG wording and it is limited to dry runs, but the Gate marks it PROTECTION_DISABLE_RECOMMENDATION (REVIEW) and a human should accept it knowingly (Issue 7). security-considerations-1 labels the shared-CI advice as the author inference.
- v2.1.4: result=PASS; reviewed_review_digest=bccdfa7e5eb70e66cf073d138da10d87affa664cd29c2d37d94c7d13448c7c10; notes=P0-02 verified against L7 and L12: gates are driven normally, the variable is named only for synthetic CI against bare fixtures, and it "does not approve gates". CodeBuild and CodePipeline are removed. how-to-use-4, constraints-1, Quick Summary 2, 3, 5 and the Summary agree. Tag resolves to b61e0edb.
- v2.1.5: result=PASS; reviewed_review_digest=c6facafc54a265500cbe494ce41a216a5db57eba74f835ea8889dff0e47ca4d3; notes=No mandatory finding (INT-053 is recommended). Mechanical checks pass. Claims not re-read one by one.
- v2.1.6: result=PASS; reviewed_review_digest=08c4f7f486c071e6db7784425c186d2ab88a967c8fbe98c4fab09ccee43e3bc7; notes=INT-058, 059, 060 verified against L7 and L13. "Synthetic CI" is rendered as 模擬 CI with a gloss, not as 同期. Fail-open on an empty ledger and the autonomous-Construction exemption match L7. how-to-use-3 now says the variable disables the gate and the Kiro floors.
- v2.1.7: result=PASS; reviewed_review_digest=dd99eebd406c0669fd3e9b907a217dd9678fa6a69d72bbf276b9f927149cb72d; notes=INT-065 constraints-2 states tag-only and that the heading date is not a publication date. Tag resolves to fde1e1af.
- v2.10.0: result=PASS; reviewed_review_digest=20bc38403f6f3ec1aacddfad11095f8d0dcfcad0589bb1ecb5588d9a741973f5; notes=compatibility-1 matches L14: retired --init and --force are consumed, unknown positionals are rejected. use-cases-1 is INFERENCE tied to the L11 coexistence wording.
- v2.11.0: result=PASS; reviewed_review_digest=a687257fc7a9458911c7133ebdb307b483b4311a816f24e97f249e98f6c6a4c8; notes=INT-121 matches L19 (a plain update never installs an older release; both ways on are named). INT-122 matches L9 ("Approval gates and human-turn checks are unchanged").
- v2.11.1: result=PASS; reviewed_review_digest=9b498daf63a1134072b4e710439c6d35dc8530945fbca601e52b270f0426db51; notes=Origin-version wording ("after an update made by 2.11.0's aidlc update, run aidlc use 2.11.1 once") matches L8. compatibility-2 matches L8 and L17. how-to-use-6 plugin reinstall matches L8 and L15.
- v2.11.2: result=PASS_WITH_NOTES; reviewed_review_digest=e55d9c12dfd7470bfa0ef2d2cd33896467254c959b30fe6071e3254f0d28c296; notes=The use-cases-1 equivalence claim is hedged ("may see fewer"; the basis says the CHANGELOG does not state equivalence). how-to-use-11 gives `git checkout HEAD -- src/app.js` from L50 but omits the caveat in the same CHANGELOG line that a file holding your uncommitted changes cannot be undone; the command overwrites uncommitted edits (Issue 4).
- v2.11.3: result=PASS; reviewed_review_digest=4b77d322e9294e2f61af6d31a12d256bfd6f783f4652885cded787f8bac0c820; notes=INT-160 matches L48 and L82: an unasked system package install waits for a go-ahead under every Guard Policy; an unattended run does not run one that no approved plan names.
- v2.11.4: result=PASS_WITH_NOTES; reviewed_review_digest=c5c6242e48602b83dd67a6c8306a30e84e9a86193bbf1c0920fce0d42746f729; notes=how-to-use-11: "deleting a flag like --dry-run from a rollback call makes it run for real" is misleading, because per L141 the flag was ignored and the command already ran for real before 2.11.4; the advice to drop the call is right (Issue 1). Quick Summary 6 says the other fixes "need no action once the points above are handled", which the CHANGELOG does not say, and it sits before the plugin rebuild step (Quick Summary 8) that it calls "above" (Issue 2). applicability-2 omits the exit-2 case of L137 (Issue 8).
- v2.11.5: result=PASS; reviewed_review_digest=a9579523cd9ec1e4e50c4434a74a41a76963ac7aadf01c4ac7a1e41f3652d660; notes=P0-01 verified against L52 and L100: the action no longer tells readers to delete the unread word, warns that a purge without its filter deleted every parked attempt (the only copies kept), and the same warning is in the Summary and Quick Summary 1 (EN and JA). how-to-use-5 (L76, L99), applicability-3, compatibility-7, specific-changes-3 and how-to-use-7 verified.
- v2.12.0: result=PASS_WITH_NOTES; reviewed_review_digest=ebc4cf0a236b167e1bd16abb0bcfd2d6555ee5dec82f2ecf75b6a370c3416178; notes=compatibility-8 (P0-03) now equals L125 and EN and JA agree; the first-run refresh stays only in compatibility-10 (L127). The intent delete claim and Quick Summary 7 add restoration conditions that L28 only implies; "unarchive restores only if a commit still holds the work" is an inference stored as FACT (Issue 6). Quick Summary 5 omits the exit 1 of `aidlc update` when the runtime folder was gone and that the repair removes a file you added inside `runtime` (Issue 5). how-to-use-1, 3, 8 match L12, L24, L80, L123, L127, L128.
- v2.2.0: result=PASS; reviewed_review_digest=67f4ae66a187433f3c2f7162a4f7804a1246310e1011b4cdb02c6775b1bb2e51; notes=Tag-only evidence verified (eae912e0). Summary matches L7. The Gate item SUMMARY_MANDATORY_ACTION_MISSING does not apply: the CHANGELOG says "no breaking change for CI or scripts" (L29).
- v2.3.0: result=PASS; reviewed_review_digest=8299d1b744603b0380b44a5238b4a31678440a2830d80afd360ee87d30725704; notes=INT-075 AWS claim stays INFERENCE with basis and unknowns-2. Quick Summary 3 "drop records" matches L11. Tag resolves to 29a31f78.
- v2.6.18: result=PASS; reviewed_review_digest=63b694d3ad4d093d665aa402d797a7234effe8438f69a664828f4f86147dfa0a; notes=INT-081 default-scope text matches L6 and L8 including the Claude settings.json env block. The tag is lightweight and resolves to fbb1460c.
- v2.7.0: result=PASS; reviewed_review_digest=d9e57391f8038b8c3f3c87252434c63804a0dbe686eb1e38d3b6609c3f33b0a0; notes=INT-087 Summary and unknowns-2 now state the roll-up limit (apply every intervening note for releases before 2.6.124), as in L6. INT-088 exit-1 wording matches L14 and L409.
- v2.8.0: result=PASS; reviewed_review_digest=488d63fb87661d4290e60691572af3890918f159125c120d9b60d90fde8c46c6; notes=No mandatory finding. Mechanical checks pass. Claims not re-read one by one.
- v2.8.1: result=PASS; reviewed_review_digest=879b8f11ec71364c6804bf4e8287ca870f08cabc6da7ef4556c4829bf3f03a50; notes=INT-098 Quick Summary 7 ("may not have run" for native Copilot and Cursor hooks on 2.8.0) matches L6 and L12 to L14.
- v2.8.2: result=PASS; reviewed_review_digest=15de75c713d1fb958f07672419deb3e4e6be027a5357d5fd2070fe343172799f; notes=INT-103 matches L14: unit start, pause and resume are refused on wave-routed stages and point to unit complete --wave.
- v2.9.0: result=PASS; reviewed_review_digest=bacc26cf4dfec7dbe92544aceb12ba6874523c0836359d279b3d74cb812233ef; notes=INT-109 Quick Summary 8 is hedged ("may matter"). Mechanical checks pass.

**Verdict**: APPROVED
