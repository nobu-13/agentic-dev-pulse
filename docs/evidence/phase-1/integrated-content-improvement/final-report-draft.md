# Final report draft: integrated content improvement (WP1 to WP8)

Branch `feat/phase1-autonomous-mvp`, base `4fbc8ef`. Labels: VERIFIED, REPORTED, INFERENCE, UNKNOWN, NOT_EXECUTED, NOT_MEASURED. "Not detected" is never read as "does not exist": the Quality Gate and the reviews below find what their patterns or readers can see, nothing more.

## 1. Integration result of Claude, Amazon Ergo and ChatGPT findings

204 Claude findings, 45 Amazon Ergo findings (commit `f2051fd3`, read through `git show`, Ergo branch untouched) and 5 ChatGPT hypotheses were integrated into one set; all 254 original ids are mapped (`coverage-check.txt`). Each record was checked against the official CHANGELOG at the fixed commit where the commit has one. VERIFIED (`integrated-findings.md`, `.json`). The findings themselves are REPORTED by the reviewers; the validity labels are VERIFIED by reading the official lines (54 CRITICAL/HIGH/mandatory records) or INFERENCE by deterministic text checks (the rest, as noted per record).

## 2. Deduplicated finding count

214 integrated records from 254 original ids; 40 original ids were merged into another record. VERIFIED.

## 3. Counts by validity

CONFIRMED 179, PARTIALLY_CONFIRMED 16, NOT_CONFIRMED 1, UNVERIFIABLE 18 (total 214). By severity: CRITICAL 1, HIGH 2, MEDIUM 50, LOW 137, SUGGESTION 24. By fix required: MANDATORY 54, RECOMMENDED 89, OPTIONAL 70, NO 1. VERIFIED. All 54 mandatory records are CONFIRMED.

## 4. Model agreement and differences

ALL_THREE 27, CLAUDE_AND_ERGO 9, CLAUDE_ONLY 168, ERGO_ONLY 9, CHATGPT_ONLY 1. Scores of the two reviewers are shown side by side and not averaged. Where severities differ the highest is kept and the originals are listed. A Claude finding was not rejected because Ergo marked the claim SUPPORTED (Ergo checks that the cited line backs the claim; Claude's CONDITION_LOSS findings say the Quick Summary or action drops a condition). VERIFIED (`model-agreement.md`). Why the models differ in what they find is INFERENCE and UNKNOWN (no run of either model was repeated).

## 5. CRITICAL/HIGH fix results

All three are fixed in the candidates and re-read against the official lines (VERIFIED, `fix-log.md`):

- INT-185 (CRITICAL) v2.11.5 how-to-use-6: advice to remove a word from `purge --slug payments 30` would have turned a refused call into a purge of every parked attempt. Now states the command refuses the word, warns about deletion; same correction in two related actions. No deletion command was run.
- INT-047 (HIGH) v2.1.4 aws-developer-impact-1: stopped offering `AIDLC_SKIP_ARTIFACT_GUARD=1` as a CI workaround, removed unsupported CodeBuild and CodePipeline names.
- INT-204 (HIGH) v2.12.0 compatibility-8: EN now matches JA and the evidence (claim flow L125; first-run refresh kept only in compatibility-10).

Unresolved confirmed CRITICAL: 0. Unresolved confirmed HIGH: 0. The independent re-reviews (item 16) confirmed the three fixes against the official lines.

## 6. Mandatory fixes completed

54 of 54 applied; mandatory not applied: 0 (VERIFIED, `fix-log.md`, `revision-results.json`). Unresolved confirmed mandatory fixes: 0.

## 7. Rejected findings and reasons

- NOT_CONFIRMED 1: INT-057 (ERGO-v2.1.6-F02), a crude 3-word-prefix repetition measure that found one repeated opener in 26 claims; not a readability problem.
- UNVERIFIABLE 18: no checkable anchor, or the official CHANGELOG is unavailable (the pinned commits of v0.1.0 and v0.1.1 return HTTP 404 for CHANGELOG.md). Kept as UNVERIFIABLE, not rejected as false.
- 119 non-mandatory records (OPTIONAL 67, RECOMMENDED 52) were deferred, not rejected (see item 19).
VERIFIED.

## 8. Agent Prompt improvements

New section R "Content rules" in `docs/ops/agentic-analysis-instructions.md` (evidence-first order, INFERENCE parts, action classes, strict rules for destructive and protection-disabling steps, no invented commands or flags, AWS Developer Impact classes, EN/JA checklist, title and Summary rules, large-section rule); the run prompt and both scheduled-task twins read section R; eight rules added to `adp.dual.REQUIREMENTS`; workspace brief names section R. The Dual-Agent method (Agent A, Agent B, Integration) is unchanged. VERIFIED (`prompt-and-gate-changes.md`). Whether the new prompt raises the quality of future runs is NOT_EXECUTED (no agent run).

## 9. Quality Gate improvements

New deterministic BLOCK rules (EVIDENCE_REF_INVALID, QUOTE_MISMATCH, QUOTE_NOT_VERBATIM, ENJA_CODE_TOKEN_SWAP, RELEASE_CLASS_WRONG, REQUIRED_INFO_MISSING, TITLE_VERSION_ONLY, EDIT_MARKER_INVALID), REVIEW rules for semantic candidates (dangerous or protection-disabling recommendation, missing exception, weak AWS relevance, missing mandatory action in Summary, EN/JA semantic candidates, overclaim) and WARNING rules for style. The Publication Gate is not relaxed. The rules are patterns and do not prove semantic correctness (INFERENCE). VERIFIED (`prompt-and-gate-changes.md`, `quality-gate-after.md`). Result on the 34 candidates: BLOCK 0, 34 REVIEW_REQUIRED, 116 QUOTE excerpts compared with cached official lines, 0 mismatches (REPORTED from the committed FEAT-004/FEAT-005 output).

## 10. Regression case results

`tests/adp/test_adp_content_review_wp4.py` holds the cases from the confirmed findings (v2.11.5 deletion advice, v2.1.4 artifact guard against approval, v2.12.0 token swap, v2.1.6 synthetic CI, v2.11.2 over-claimed equivalence, Tag-only invalid QUOTE, Metadata-only valid title, legitimate EN/JA differences, grounded CONTEXTUAL_IMPACT, edited revision marker). All pass; with `quality.py`, `gate.py`, `agentic.py`, `dual.py` restored to the previous state 28 of 29 fail (REPORTED by FEAT-004, not rerun here). Whole-suite and subset results: `regression-results.md` (VERIFIED).

## 11. Limited validation of Complexity-aware Analysis

Deterministic part EXECUTED on v2.11.4 (37,717 characters, 92 change units): mode UNIT_SPLIT, 15-unit worksheet, every one of 107 lines in exactly one unit, nothing cut by character count (VERIFIED, `wp5-limited-validation.md`). The unit-split Agent A, Agent B and Integration run was NOT_EXECUTED. No claim is made that the method raises scores; the 20,000 character threshold is provisional. Time and credits of an agent run: NOT_EXECUTED / NOT_MEASURED.

## 12. Number of corrected candidates

34 of 34 candidates carry limited edits (309 logged edits in total; 27 analyzed, of which 10 Tag-only, and 7 Metadata-only). All 34 retained. The edited text is not a new analysis (`content_revision.is_new_analysis: false`). VERIFIED (`review-package/index.md`, `wp7/offline-verification.json`).

## 13. Number of re-analyzed candidates and reasons

0. Every mandatory and selected recommended finding could be fixed by a limited edit that keeps EN, JA, Evidence and Quick Summary consistent, so no re-analysis was required. VERIFIED (`fix-log.md`). The independent re-review found no candidate that needs re-analysis (REPORTED, item 16).

## 14. Ingestion status of all 34

All 34 remain the formally ingested records of `docs/evidence/phase-1/reproducible-recovery/`; the 34 revised candidates sit only under `docs/evidence/phase-1/integrated-content-improvement/candidates/` and are all REVIEW_REQUIRED. Formal Registry ingestion holds: only `aidlc-git-files`, `aidlc-release-meta`, `aidlc-tags` are enabled, no other aidlc source (VERIFIED, WP7 offline check, `sources_formal_and_enabled` 34 of 34). No `HUMAN_APPROVED`, nothing registered in `data/site-data`, `site/` and `data/` unchanged versus `4fbc8ef`; Publication Gate refuses all 34 (VERIFIED).

## 15. Latest Record Hash and Review Digest (all 34)

Values from `review-package/index.md` (generated by `scripts/integrated_review_package.py`; `--check` reports no stale files, VERIFIED). Update ids and Review Digests are unique, and none of the digests appears in earlier evidence (2818 earlier 64-hex tokens scanned). Each candidate has a Review Digest of its latest revision; earlier digests are superseded for approval. No candidate shows STALE: all 34 digests equal the `reviewed_review_digest` of `independent-re-review/results.json` (v2.11.4 by the v3 review, v2.11.2 and v2.12.0 by the v2 review, the other 31 by the v1 review). The v2.11.4 row digest `5bb6283d...` is the one the v3 reviewer recomputed (item 16). The `output_sha256` of v2.11.2, v2.11.4 and v2.12.0 was recomputed with `adp.analysis.analysis_digest` and equals `analysis.output_sha256` and `content_revision.revised_output_sha256` (VERIFIED).

| Version | Kind | Edits | Record Hash (content) | Review Digest |
|---|---|---|---|---|
| v0.1.0 | Metadata-only | 1 | `4cae160d9f77f9f5316f79efe768c2ba4175d6ddf08845fd7c56efa4347bae5a` | `6694ee8c01366b4845a2c6e2ff6645e09b008e99ce4a499affcaaff447c9aa90` |
| v0.1.1 | Metadata-only | 1 | `086122bafb68fb7707b651bc027a9fa7ed78d946e1c842ecd1aed16b1ad47a88` | `9cac3216d4629687f0c45ad8314e892fc2f3af4f4f0af7b5e4c8ba7569a42275` |
| v0.1.2 | Metadata-only | 1 | `5e3448cbeb68fc34ec2cbcf0bd11a142c9cc611dbcbd3b2004dfe43ea4ba31b5` | `1b72754e0258d260c4a6e079d8303d99390cd5716aa32095627e1d4d176ad3da` |
| v0.1.3 | Metadata-only | 1 | `341db5784a4536ba6398498020fbc4976ab6b6a92ae8ffcef68124e5db1d5ddf` | `b25d3ff5c41968f31346eb2af9ebbcc95d30f4308e3f7ec999b2b7372743e0a6` |
| v0.1.4 | Metadata-only | 1 | `32658376c7edd9388ca367c1dcda563c381f7aa18c505837fe3de770108b94f1` | `264900d25ac1bea046f73f18861e275a4bf94ef8d2fe313c7f6b84922c597cd3` |
| v0.1.5 | Metadata-only | 1 | `d89b272327d9cace6c572402132af414402d162f358d10190ea9403d17a2c247` | `85b6e5b37b3786a406ab1d5cb8042f96944f6bb9282c9306e94266aee52c6dd9` |
| v0.1.6 | Metadata-only | 1 | `446eee9a48734f861b3d5c5b4dda20940039d4185119c7a116dba27019cf2cef` | `43e0d043847dfde0dab6b4c18572ed7e3a7e839bef82574554cffbc2d31c77c1` |
| v0.1.7 | Release | 2 | `19d9e93d673b7ce7bc60d88a68edc9c5f0001e09ab907994791accbbf30b7414` | `64cf5ed2e585f57b9c38a0998fe6a39bb8ea1abe80ccaf6cbc86378774381290` |
| v0.1.8 | Release | 6 | `f9f5983fc1a9faadb1b5ea1dc3da37e8e0e98b5ede6f6bb756e840e8c4d56067` | `68237148faab992dac11746fc2718ad26f5c3f65a3a0079c0af4fc65fd9e3b23` |
| v1.0.0 | Release | 19 | `2da679fbe4eaa93bf7bdc5dd5c4cdeefb19f9c3ce58fd622fab4b7e8889abc14` | `66afc6882bf0ef89e861ec3798e14e1fd96a89242ecdbbb6334aa806ac9ea763` |
| v1.0.1 | Release | 2 | `321390c20cb692ed32930ce2842af334e50e7dc33a49a8ce82257b3434b31892` | `90d673b3ae1d75d0dc2174258bdb5096a9a7458295dd04586b03afe3d3251feb` |
| v2.1.1 | Tag-only | 2 | `85d4aaefc2e67f8bcec269910affcb6946c40e41583d2f85e68b89255b3a6b32` | `1c74c4a14ea979b981bac23053dbde300cca28186e55101c72ae83dc0bf6ff66` |
| v2.1.2 | Tag-only | 7 | `715829131a3b43d7aa63b5ff58d97c4c0620e4ec76eca76c897c4d1861576be5` | `9040444be67fe9365f2ef45d9797ce6b21c9457570993534f3267279f433ed6a` |
| v2.1.3 | Tag-only | 4 | `9cb6cef0597a458ff0b3de6b83019a51abac401045f19b3f38e36b90e59d72d9` | `ad93cf183d7a1f925d764faffe901e98bcf4550832321e0c9ca6aff2e5b3e76c` |
| v2.1.4 | Tag-only | 19 | `857bac4d280142f02d0b1cfdfde7d31ee07a532d89d19e74aac34150069ebb02` | `bccdfa7e5eb70e66cf073d138da10d87affa664cd29c2d37d94c7d13448c7c10` |
| v2.1.5 | Tag-only | 2 | `760294163be35e4c99d1490c5e67e942f81b452dce974eb9ce97db9e13ae6bb9` | `c6facafc54a265500cbe494ce41a216a5db57eba74f835ea8889dff0e47ca4d3` |
| v2.1.6 | Tag-only | 23 | `a99bcfe5f053c5ad82805f9a57d1736b47d8d4d7966623d5014e48afa9ec3dc6` | `08c4f7f486c071e6db7784425c186d2ab88a967c8fbe98c4fab09ccee43e3bc7` |
| v2.1.7 | Tag-only | 9 | `7492c1cf9ebf578e439acd12a722a6b6f8aaa6117661daf384befb5329361c44` | `dd99eebd406c0669fd3e9b907a217dd9678fa6a69d72bbf276b9f927149cb72d` |
| v2.2.0 | Tag-only | 7 | `5cc9b6cbeb3d8c05c03e16bbbcf4014f98d345820295b30b28aac8e54fde642b` | `67f4ae66a187433f3c2f7162a4f7804a1246310e1011b4cdb02c6775b1bb2e51` |
| v2.3.0 | Tag-only | 12 | `23ff349de643408d20185530adc21e05f14ed164ba923bd75e6143ef6c789044` | `8299d1b744603b0380b44a5238b4a31678440a2830d80afd360ee87d30725704` |
| v2.6.18 | Tag-only | 11 | `bf8f769bce9bcd5700c134146b1ef227bef00f115f0a4505185686f4d73e5f14` | `63b694d3ad4d093d665aa402d797a7234effe8438f69a664828f4f86147dfa0a` |
| v2.7.0 | Release | 10 | `4eb94ad21cc2de7f2c78312315093b9cb8c863d537ed9c7898b7b19056948af2` | `d9e57391f8038b8c3f3c87252434c63804a0dbe686eb1e38d3b6609c3f33b0a0` |
| v2.8.0 | Release | 2 | `ece1f1f72b3714d9f36b872d957ea8244c9a12959836a3d9ffef1644cfd90417` | `488d63fb87661d4290e60691572af3890918f159125c120d9b60d90fde8c46c6` |
| v2.8.1 | Release | 4 | `7a6da165d97542fff603dc88a10338676329ef98fab516cd699c2d8fe10e1550` | `879b8f11ec71364c6804bf4e8287ca870f08cabc6da7ef4556c4829bf3f03a50` |
| v2.8.2 | Release | 6 | `8c1f39c54f48eedd09ff9494c3f8c24bfccfc3c9d75404757cb17a215dd570b2` | `15de75c713d1fb958f07672419deb3e4e6be027a5357d5fd2070fe343172799f` |
| v2.9.0 | Release | 4 | `8cd3d9c920f583e846dc6f8015f4333476d46dfca61878538e095a0f9d23ac3d` | `bacc26cf4dfec7dbe92544aceb12ba6874523c0836359d279b3d74cb812233ef` |
| v2.10.0 | Release | 12 | `a4e24f0d6519ada017af1f81b2671ebab2484076eac1ba1bbfead15976aa0071` | `20bc38403f6f3ec1aacddfad11095f8d0dcfcad0589bb1ecb5588d9a741973f5` |
| v2.11.0 | Release | 6 | `160dc98f3f0e7534899ab0601ec81fc264c7434691fb4781e93e177b787d939e` | `a687257fc7a9458911c7133ebdb307b483b4311a816f24e97f249e98f6c6a4c8` |
| v2.11.1 | Release | 17 | `a6cb0d83d61b1d10cae7724c7f9ebd368282260948a07eb2131346e5a837b47b` | `9b498daf63a1134072b4e710439c6d35dc8530945fbca601e52b270f0426db51` |
| v2.11.2 | Release | 25 | `6a158b0bd8a6e7a3328e1281db87c2396e5846da7b2b657d379202b42eaca095` | `dd7425cc4850bc74bee154ad43d94c2c81eec544fd16d53af408a73233424bd5` |
| v2.11.3 | Release | 10 | `0ebdfa717f83cfe1aad68e2b54c7ed748366339dec52c8e0511195d6188204ee` | `4b77d322e9294e2f61af6d31a12d256bfd6f783f4652885cded787f8bac0c820` |
| v2.11.4 | Release | 27 | `d9f9242a6a25dadafbe3ecf22c65633e200152104c92e1ea12ec390c67f94f13` | `5bb6283d84665f821c6c688cfe6e3311ea55b09d4f4db566046f9827a861977b` |
| v2.11.5 | Release | 28 | `2c5a37741c95d3e05ab25b5fcececd0f5815a7b499822cab722cd55db53e62ac` | `a9579523cd9ec1e4e50c4434a74a41a76963ac7aadf01c4ac7a1e41f3652d660` |
| v2.12.0 | Release | 30 | `0c2cd722620e1219b678f896e8b6624829a99d28bfebf3d5845fba28b0f442c0` | `5f73615dcdd57eb51713240b08a91a27d357eb850dfc5b139c3477cab263c07f` |

## 16. Independent re-review result

**COMPLETED by a separate review agent (independent-agent review, not a different-model review). Reviewer model: UNKNOWN (not confirmable from inside the session).** Verdict APPROVED; per-candidate result PASS 30, PASS_WITH_NOTES 4 (v2.1.3, v2.11.2, v2.11.4, v2.12.0), FAIL 0 (v2.11.4 is the v3 result; its v2 result FAIL is superseded). Confirmed CRITICAL, HIGH and mandatory unresolved: 0; new serious factual errors: 0. Files: `independent-re-review/results.json` (`{versions: {<v>: {result, reviewer, model, notes, reviewed_review_digest}}}`, 34 entries) and `independent-re-review/review-v1.md` (copy of the review and the disposition of its 8 issues). The review checked the CRITICAL/HIGH fixes and the mandatory locations it read against the official CHANGELOG at the fixed commits, recomputed 544 LINK hashes and 116 QUOTE excerpts, and re-ran 42 tests. It did not re-read unchanged claims, `wp5-limited-validation.md`, `wp7/` or the 119 deferred findings; not detected is not the same as absent.

Eight non-blocking issues were raised. Six were fixed by minimal wording edits (`review_fix.py.txt`, finding ids REVIEW-01, 02, 04, 05, 06, 08, logged in the change logs of v2.11.2, v2.11.4 and v2.12.0; no analysis rerun): v2.11.4 how-to-use-11 rollback wording, v2.11.4 Quick Summary 6, v2.11.4 applicability-2 exit 2 case, v2.11.2 how-to-use-11 uncommitted-edits caveat, v2.12.0 Quick Summary 5 omissions, v2.12.0 unarchive condition stored as FACT (removed). The `fix-log.md` digest column (issue 3) was regenerated from the records (`fix_log_digest_sync.py.txt`). Issue 7 (v2.1.3 names the guard bypasses for dry runs) is left unchanged: the text already states the scope and what the bypass skips, it is the CHANGELOG's own wording, and a human approver should accept it knowingly (Gate item stays REVIEW).

**Second independent re-review (v2)** of the six edits, by a separate review agent, model UNKNOWN (independent-agent review, not a different-model review); copy and disposition in `independent-re-review/review-v2.md`. Results: v2.11.2 PASS_WITH_NOTES, v2.12.0 PASS, v2.11.4 FAIL. Issue 1 (v2.11.4 how-to-use-11 lost its first sentence) and issue 2 (applicability-2 should use the CHANGELOG wording "instead of switching it to Kiro CLI (V2)") were fixed by minimal edits (`review_fix_v2.py.txt`, finding ids REVIEW-V2-01 and REVIEW-V2-02, EN and JA, logged in `candidates/v2.11.4/change-log.json`). Issue 3 (stale package digests) was fixed by updating `results.json` and regenerating `review-package/`, `fix-log.md` and `wp7/offline-verification.json` with their existing scripts.

**Third independent re-review (v3)** of v2.11.4 (how-to-use-11 and applicability-2 after REVIEW-V2-01 and REVIEW-V2-02), by a separate review agent, model UNKNOWN (independent-agent review, not a different-model review); copy and disposition in `independent-re-review/review-v3.md`. Verdict APPROVED; v2.11.4 PASS_WITH_NOTES at Review Digest `5bb6283d84665f821c6c688cfe6e3311ea55b09d4f4db566046f9827a861977b`, recomputed by the reviewer from `record.json`. Both v2 fixes were confirmed against CHANGELOG L137, L140 and L141 in EN and JA. `results.json` now holds this digest and result, and the package shows no STALE candidate. The text was not changed after the review.

**One LOW note, kept by decision for the human approver:** the closing advice in v2.11.4 how-to-use-11, "a script that meant a dry run should drop the call instead", is an INFERENCE. The CHANGELOG (L141) only says the flag now exits 2 where the command ran before. The advice is the safe direction, replaced the original unsafe wording, and was accepted in v1, v2 and v3. Rewording it would change the Review Digest and make the v3 result STALE, so it was not changed. A human approver should accept it knowingly.

**Which text the reviewers have not read:** nothing edited after its review remains. v2.11.2 and v2.12.0 were not edited after the v2 review, v2.11.4 was not edited after the v3 review, and the other 31 candidates were not edited after the v1 review. The reviewers did not re-read unchanged claims, so absence of a finding is not proof of absence.

## 17. Regression test result

Full pytest 1674 passed, 2 skipped, 789 subtests passed (29.0 s, run on commit `b9163df` with the test expectation of `test_independent_re_review_results_file` updated to the single STALE candidate v2.11.4; the first run on `b9163df` alone gave 1 failed, 1673 passed, only because that test still expected three STALE candidates) (rerun on the committed evidence after the v2 re-review integration; 1674 after the v1 integration, 1673 before it); all named subsets green; `git diff --check 4fbc8ef HEAD` clean; past evidence immutable; `site/` and `data/` unchanged. VERIFIED, details in `regression-results.md`. One earlier run failed only because of my uncommitted whitespace edit under `docs/evidence` (the audit test requires a clean `git status` there); resolved by committing. The final confirmation run after the FEAT-006 commit is stated in the FEAT-006 hand-over message (a result written here would dirty the tree again).

## 18. Execution time and credit consumption

- Wall clock (REPORTED from git author dates, task clock): first task commit 2026-12-11 12:41 UTC to FEAT-005 last commit about 13:42 UTC, roughly 1 hour in total across WP1 to WP7 (INFERENCE as to what the gaps contain). FEAT-006 regression runs: full suite 29 to 30 s (VERIFIED). WP7 live bundle rebuild executed at 2026-12-11T13:29:07Z (REPORTED).
- Credits: NOT_MEASURED (the platform shows none to the agent).
- Agent runs of Agent A, B, Integration: NOT_EXECUTED (0 re-analysis runs).

## 19. Residual risks

1. **Integration generator fingerprint changed `079813d4` to `43e869dd`.** FEAT-004 changed `adp.dual.REQUIREMENTS`, so all 27 manifests bind the old fingerprint. VERIFIED: bound integration inputs rebuild only with `4fbc8ef` code (27 of 27 match; 0 with current code). A re-ingest or `manifest-verify --bindings` with current code is refused (`INTEGRATION_GENERATOR_MISMATCH`) and would require a new Integration run. The check is not relaxed.
2. **13 likely-false-alarm safety REVIEW items** are left for a human to confirm (16 safety items triaged: 3 real issues fixed, 13 likely false alarms; INFERENCE that they are false alarms, from reading the sentences). See `review-package/triage.md`.
3. **119 deferred optional or recommended findings** (OPTIONAL 67, RECOMMENDED 52) remain open in `integrated-findings.json`.
4. **WP5 unit-split agent run NOT_EXECUTED.** The benefit of the method is unproven; threshold provisional.
5. Quality Gate rules are patterns; a wrong claim in fluent wording or a missed change is not detected by them (not detected is not the same as absent). Independent semantic re-review is completed for 31 candidates and STALE for 3 after the follow-up edits (item 16).
6. The v0.1.0 and v0.1.1 pinned commits have no CHANGELOG.md, so those two Metadata-only candidates cannot be checked against one (UNVERIFIABLE, not shown wrong).
7. Tag-only link decision B: identifiers kept, link displayed as git tag page (`tag-only-link-decision.md`); a human may choose otherwise.
8. Whitespace of the two files fixed, but the generator scripts would reproduce the old whitespace if rerun (INFERENCE).

## 20. Location of the latest Human Review Package

`docs/evidence/phase-1/integrated-content-improvement/review-package/` (`index.md`, `triage.md`, one `<version>.md` per candidate, 34). VERIFIED (`--check`: no stale files). Superseded: the earlier packages under `reproducible-recovery/review-package/` and `source-registry-activation/review-package/`.

## 21. Final HEAD SHA

Evidence commits `6c7bcc2` (v1 integration) and `b9163df` (v2 integration; the docs commit after it only records the regression results, items 17 and 21 and `state.json`). The architect fills the final HEAD SHA after that docs commit and any merge; it is not stated here because a commit cannot contain its own SHA. Recorded commits: see `state.json`.

## 22. GO / NO-GO for moving to human article approval

**GO (conditional), meaning only: the 34 candidates may be handed to the human article approval process.** Basis (VERIFIED): unresolved confirmed CRITICAL 0, HIGH 0, mandatory 0; no new serious factual error was found by the checks run (INFERENCE: limited to what the checks and my reading can see; the independent re-review in item 16 is completed with verdict APPROVED, except that the edited text of v2.11.2, v2.11.4 and v2.12.0 is not yet re-read by the reviewer); all 34 candidates retained; formal Registry ingestion holds; Quality Gate BLOCK 0; latest Review Digest for all 34; Publication Gate refuses unapproved candidates; regression green. Not approved by this report: formal publication, `HUMAN_APPROVED`, merge, deployment, any `data/site-data` registration, and any re-ingest (which needs a new Integration run, item 19.1).
