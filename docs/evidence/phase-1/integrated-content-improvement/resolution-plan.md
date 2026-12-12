# Resolution plan (FEAT-002 / WP1)

Which later work package fixes what. Targets: ARTICLE (limited candidate revision, FEAT-003), PROMPT (agent prompt, FEAT-004), QUALITY_GATE (deterministic check in `src/adp/quality.py`, FEAT-004), HUMAN_CHECKLIST (Human Review Package, FEAT-005), RECORD_DISPLAY / INPUT_MANIFEST (FEAT-005). Every revised candidate stays REVIEW_REQUIRED; nothing is approved here.

## Order of work

1. P0 (CRITICAL/HIGH, fix first): INT-047 (v2.1.4 aws-developer-impact-1), INT-185 (v2.11.5 how-to-use-6), INT-204 (v2.12.0 compatibility-8).
2. P1 (mandatory MEDIUM, CONFIRMED or PARTIALLY_CONFIRMED): 49 records, listed below by version.
3. P1 mandatory LOW (v2.11.1-F06, v2.11.1-F09 and the CGPT-5 item): include in the same revision as their version.
4. RECOMMENDED: non-mandatory records whose category changes facts, conditions or scope; fix when the version is revised anyway.
5. OPTIONAL: wording, title and style records; do together with the title/glossary prompt rule.

## Counts by fix required

- MANDATORY: 54
- NO: 1
- OPTIONAL: 70
- RECOMMENDED: 89

## Recurrence-prevention targets (records per target)

- PROMPT: 201
- QUALITY_GATE: 107
- HUMAN_CHECKLIST: 94
- RECORD_DISPLAY / INPUT_MANIFEST: 13

## Mandatory records by version

| Id | Version | Claim | Sev | Validity | Fix plan (reviewer fix, shortened) | Recurrence-prevention target |
|---|---|---|---|---|---|---|
| INT-003 | v0.1.2 | reason_not_analyzable | MEDIUM | CONFIRMED | Claude: Keep NOT_ANALYZED, but word the display as 'No CHANGELOG section for this version at its tagged commit; the section appears in a later CHANGELOG (not analyzed under the one-commit-per-version policy)'. Whether to analyze from the later commit is a h... | RECORD_DISPLAY / INPUT_MANIFEST (WP7) + HUMAN_CHECKLIST |
| INT-005 | v0.1.3 | reason_not_analyzable | MEDIUM | CONFIRMED | Claude: Keep NOT_ANALYZED, but word the display as 'No CHANGELOG section for this version at its tagged commit; the section appears in a later CHANGELOG (not analyzed under the one-commit-per-version policy)'. Whether to analyze from the later commit is a h... | RECORD_DISPLAY / INPUT_MANIFEST (WP7) + HUMAN_CHECKLIST |
| INT-007 | v0.1.4 | reason_not_analyzable | MEDIUM | CONFIRMED | Claude: Keep NOT_ANALYZED, but word the display as 'No CHANGELOG section for this version at its tagged commit; the section appears in a later CHANGELOG (not analyzed under the one-commit-per-version policy)'. Whether to analyze from the later commit is a h... | RECORD_DISPLAY / INPUT_MANIFEST (WP7) + HUMAN_CHECKLIST |
| INT-009 | v0.1.5 | reason_not_analyzable | MEDIUM | CONFIRMED | Claude: Keep NOT_ANALYZED, but word the display as 'No CHANGELOG section for this version at its tagged commit; the section appears in a later CHANGELOG (not analyzed under the one-commit-per-version policy)'. Whether to analyze from the later commit is a h... | RECORD_DISPLAY / INPUT_MANIFEST (WP7) + HUMAN_CHECKLIST |
| INT-011 | v0.1.6 | reason_not_analyzable | MEDIUM | CONFIRMED | Claude: Keep NOT_ANALYZED, but word the display as 'No CHANGELOG section for this version at its tagged commit; the section appears in a later CHANGELOG (not analyzed under the one-commit-per-version policy)'. Whether to analyze from the later commit is a h... | RECORD_DISPLAY / INPUT_MANIFEST (WP7) + HUMAN_CHECKLIST |
| INT-018 | v0.1.8 | summary | MEDIUM | CONFIRMED | Claude: Add one specific_changes item for markdownlint and the dependency bumps, mention the CodeQL action version fix under security_considerations, or say 'mainly lists' in the summary. | PROMPT (coverage check of every section heading) + HUMAN_CHECKLIST |
| INT-022 | v1.0.0 | aws-developer-impact-1 | MEDIUM | CONFIRMED | Claude: Replace with an UNKNOWN: the CHANGELOG names no AWS service; what the resiliency extension covers, and whether it relates to AWS workloads, cannot be determined. Remove QS7 or rewrite it the same way, and drop the 'other than the resiliency extensio... | PROMPT (AWS impact classes) + QUALITY_GATE (AWS product name outside UNKNOWN) |
| INT-023 | v1.0.0 | security-considerations-1 | MEDIUM | CONFIRMED | Claude: Add the semgrep rule exclusion (stating only that rules producing false positives were excluded) and the Dependabot setup. | PROMPT (coverage check of every section heading) + HUMAN_CHECKLIST |
| INT-047 | v2.1.4 | aws-developer-impact-1 | HIGH | CONFIRMED | Claude: Replace with: 'the pipeline must drive gates normally (e.g. via the SDK or TUI driver). AIDLC_SKIP_ARTIFACT_GUARD=1 only skips the artifact guard for synthetic runs against bare fixtures; it does not approve gates.' Apply the same fix to ja. | PROMPT (AWS impact classes) + QUALITY_GATE (AWS product name outside UNKNOWN) |
| INT-058 | v2.1.6 | how-to-use-3 | MEDIUM | CONFIRMED | Claude: Use 「合成的な CI(人間の操作を伴わないテスト用 fixture で遷移を実行する CI)」 or 「テスト用の自動 CI」 everywhere. / Ergo: Replace '同期的な CI' with '合成 CI' or '模擬 CI(fixture を使う CI)' in all four occurrences and keep 'bare fixtures' as '最小限の fixture'. | PROMPT (JA/EN consistency checklist) + QUALITY_GATE (claim-pair check) |
| INT-059 | v2.1.6 | security-considerations-1 | MEDIUM | CONFIRMED | Claude: 'The gate now additionally requires a HUMAN_TURN record in the ledger; the conductor-supplied --user-input alone is no longer enough.' (ja: 「コンダクターが渡す --user-input だけでは通らず、台帳の HUMAN_TURN 記録も必要になった」) | PROMPT (evidence-first order, FACT/INFERENCE split) + QUALITY_GATE |
| INT-060 | v2.1.6 | aws-developer-impact-1 | MEDIUM | CONFIRMED | Claude: State that the CHANGELOG has no AWS-specific content; if kept, say: 'If your AI-DLC workflow covers AWS changes, approval checkpoints on any listed harness now need a real human prompt (except autonomous Construction); Kiro CLI/IDE additionally bloc... | PROMPT (AWS impact classes) + QUALITY_GATE (AWS product name outside UNKNOWN) |
| INT-065 | v2.1.7 | constraints-2 | MEDIUM | CONFIRMED | Claude: 'This version is a tag only with no GitHub Release; whether it is considered stable or pre-release is not stated.' ja: 「GitHub Release のないタグのみで、安定版かプレリリースかは記載がない」. | PROMPT + QUALITY_GATE (classification consistency) |
| INT-075 | v2.3.0 | aws-developer-impact-1 | MEDIUM | CONFIRMED | Claude: Drop the CI sentence (or restrict it to maintainers of the AIDLC repository), add the Kiro condition, and add an UNKNOWN that the section names no AWS service. | PROMPT (AWS impact classes) + QUALITY_GATE (AWS product name outside UNKNOWN) |
| INT-081 | v2.6.18 | how-to-use-2 | MEDIUM | CONFIRMED | Claude: Add to QS1 and summary (ja/en): 'On Claude, set it in the env block of `.claude/settings.json`, which now ships `classic`.' | PROMPT (QS/action keeps every condition of the claims it cites) + QUALITY_GATE (condition-word warning) |
| INT-087 | v2.7.0 | summary | MEDIUM | CONFIRMED | Claude: State that the bullets summarise the 2.6.x cycle; for 2.6.124 users the certain steps are full dist replacement and plugin sync; for older releases the listed actions plus intervening notes apply; add an UNKNOWN that the section does not map each ac... | PROMPT (evidence-first order, FACT/INFERENCE split) + QUALITY_GATE |
| INT-088 | v2.7.0 | how-to-use-8 | MEDIUM | CONFIRMED | Claude: e.g. 'Automation must treat exit 1 as an incomplete plugin installation when configured plugin roots are unusable.' / 「設定されたプラグインのルートが使えない場合、自動化は終了コード 1 を不完全なインストールとして扱う必要がある。」 | PROMPT (QS/action keeps every condition of the claims it cites) + QUALITY_GATE (condition-word warning) |
| INT-098 | v2.8.1 | security-considerations-2 | MEDIUM | CONFIRMED | Claude: 'If you used native GitHub Copilot or Cursor hooks on 2.8.0, the guard hook may not have run; consider reviewing controls for that period.' / 「2.8.0 のネイティブ版で GitHub Copilot または Cursor のフックを使っていた場合…」 | PROMPT (QS/action keeps every condition of the claims it cites) + QUALITY_GATE (condition-word warning) |
| INT-103 | v2.8.2 | how-to-use-2 | MEDIUM | CONFIRMED | Claude: 'On a stage routed as a wave, these commands are refused without changing state or audit, and the message directs callers to `unit complete --wave`; review such automation accordingly.' | PROMPT (QS/action keeps every condition of the claims it cites) + QUALITY_GATE (condition-word warning) |
| INT-109 | v2.9.0 | aws-developer-impact-3 | MEDIUM | CONFIRMED | Claude: e.g. en: 'Teams whose new Classic intents need the CI Pipeline and Operation stages should use the `workshop` scope, and scripts that call `aidlc-utility.ts change-control` or pass unknown `config-change` flags must be updated.' Apply the same condi... | PROMPT (QS/action keeps every condition of the claims it cites) + QUALITY_GATE (condition-word warning) |
| INT-115 | v2.10.0 | use-cases-1 | MEDIUM | CONFIRMED | Claude: e.g. en: 'A team that uses several agent tools can keep non-colliding harnesses side by side in one project.' ja: 「複数のエージェントツールを使うチームは、衝突しないハーネスであれば同じプロジェクトに並置できます。」 | PROMPT (QS/action keeps every condition of the claims it cites) + QUALITY_GATE (condition-word warning) |
| INT-121 | v2.11.0 | applicability-6 | MEDIUM | CONFIRMED | Claude: en: 'A plain `aidlc update` (without `--channel`) never installs ...'; ja: 「オプションなしの `aidlc update` は ...」 as in specific-changes-9. | PROMPT (QS/action keeps every condition of the claims it cites) + QUALITY_GATE (condition-word warning) |
| INT-122 | v2.11.0 | constraints-1 | MEDIUM | CONFIRMED | Claude: Scope it: 'The leaner defaults do not change approval gates or human-turn checks.' / 「より軽い既定は、承認ゲートと人間のターンの確認を変えない。」 | PROMPT (QS/action keeps every condition of the claims it cites) + QUALITY_GATE (condition-word warning) |
| INT-130 | v2.11.1 | how-to-use-6 | MEDIUM | CONFIRMED | Claude: Say 'for a plugin someone else built, once its author rebuilds it, reinstall under the new name and remove the old aidlc-<name>@aidlc-plugins copy', and add 'if you updated with 2.11.0's aidlc update, run aidlc use 2.11.1 once first'. Same in ja. | PROMPT (QS/action keeps every condition of the claims it cites) + QUALITY_GATE (condition-word warning) |
| INT-131 | v2.11.1 | how-to-use-2 | MEDIUM | CONFIRMED | Claude: Add '(for a project with several harnesses, run aidlc config --harness <name> --yes for each)' to QS1 en and ja. | PROMPT (QS/action keeps every condition of the claims it cites) + QUALITY_GATE (condition-word warning) |
| INT-132 | v2.11.1 | aws-developer-impact-2 | MEDIUM | CONFIRMED | Claude: Rephrase: 'Root-only containers and CI jobs that were refused before can now opt in with --allow-root or AIDLC_ALLOW_ROOT=1; under sudo root is still refused.' If an AWS example is kept, state it as a premise ('if your build image runs as root as it... | PROMPT (AWS impact classes) + QUALITY_GATE (AWS product name outside UNKNOWN) |
| INT-133 | v2.11.1 | constraints-2 | MEDIUM | CONFIRMED | Claude: Write 'until you add the `plugins` folder (on a native install, the AI-DLC catalogue folder) once' in en and ja. | PROMPT (evidence-first order) + HUMAN_CHECKLIST |
| INT-134 | v2.11.1 | compatibility-2 | MEDIUM | CONFIRMED | Claude: 「2.11.0 のフォルダから追加したプラグインは、後の更新でそのフォルダが削除されるまで動作し続ける。」 | PROMPT (JA/EN consistency checklist) + QUALITY_GATE (claim-pair check) |
| INT-135 | v2.11.1 | applicability-6 | LOW | CONFIRMED | Claude: Remove the sentence or mark it as an inference with its premise. | PROMPT (evidence-first order, FACT/INFERENCE split) + QUALITY_GATE |
| INT-138 | v2.11.1 | specific-changes-3 | LOW | CONFIRMED | Claude: Use 「ビルド」: 「ビルドの途中で会話が圧縮されても、記録済みのビルドステップ(…)から続行する」. / Ergo: Use 'ビルドの途中' and 'ビルドステップ'. | PROMPT (natural JA, small glossary) + HUMAN_CHECKLIST |
| INT-148 | v2.11.2 | specific-changes-38 | MEDIUM | CONFIRMED | Claude: Add '(on existing code, only files that are not code)' and 'when git holds a copy' to specific-changes-38, QS6 and how-to-use-11 in both languages. Attribute the example to the pre-Code-Generation notice (L50) or drop it. | PROMPT (QS/action keeps every condition of the claims it cites) + QUALITY_GATE (condition-word warning) |
| INT-149 | v2.11.2 | security-considerations-1 | MEDIUM | CONFIRMED | Claude: In security_considerations, add: on projects set up on 2.11.1 the values stay in the shared settings.json until re-answered; masking matches by shape only and does not rewrite earlier records or cover documents the agent writes. | PROMPT (QS/action keeps every condition of the claims it cites) + QUALITY_GATE (condition-word warning) |
| INT-150 | v2.11.2 | aws-developer-impact-3 | MEDIUM | CONFIRMED | Claude: Either drop the AWS service names or state the premise as 'any CI runner, including AWS-hosted ones, that ...' and list the L87 conditions. Use the L88 wording ('the turn ends; the Stop hook no longer carries the work on'). Consider removing unknown... | PROMPT (AWS impact classes) + QUALITY_GATE (AWS product name outside UNKNOWN) |
| INT-151 | v2.11.2 | use-cases-1 | MEDIUM | CONFIRMED | Claude: Reword to 'fewer tool-specific refusals and loops block approval', and mention that some per-tool differences remain. / Ergo: Soften to 'may make approval behavior more consistent across tools' and keep the claim explicitly conditional. | PROMPT (INFERENCE requirements) |
| INT-152 | v2.11.2 | quick_summary | MEDIUM | CONFIRMED | Claude: Add the keep-current step for CI jobs (and optionally the providers re-answer for 2.11.1 projects) to QS3 in both languages, and drop the count '3 つ' in ja. | PROMPT (coverage check of every section heading) + HUMAN_CHECKLIST |
| INT-159 | v2.11.3 | quick_summary | MEDIUM | CONFIRMED | Claude: Attach exit 4 to install.ps1 only, e.g. 'an earlier release's install.ps1 stops with exit 4, and its aidlc uninstall leaves aidlc.exe behind', and make the same change in ja. | PROMPT (evidence-first order) + HUMAN_CHECKLIST |
| INT-160 | v2.11.3 | security-considerations-2 | MEDIUM | CONFIRMED | Claude: Split the two cases: interactive runs wait for your go-ahead; in unattended runs (AIDLC_UNATTENDED=1) an install no approved plan names is not run and the command is named instead. | PROMPT (QS/action keeps every condition of the claims it cites) + QUALITY_GATE (condition-word warning) |
| INT-171 | v2.11.4 | quick_summary | MEDIUM | CONFIRMED | Claude: Merge QS6 and QS8. Add a QS item with action REQUIRED for affected plugins (test-pro, plugins adding Functional/Infrastructure Design outputs or Kiro agents): rebuild with aidlc plugin build <harness> and reinstall. | PROMPT (Recommended Action classes) + HUMAN_CHECKLIST |
| INT-172 | v2.11.4 | summary | MEDIUM | CONFIRMED | Claude: Name the three system commands (rollback, versions install, versions prune) in the summary, QS2 and how-to-use-11. Also note that --help/-h now prints usage and does not run the command. | PROMPT (QS/action keeps every condition of the claims it cites) + QUALITY_GATE (condition-word warning) |
| INT-173 | v2.11.4 | applicability-1 | MEDIUM | CONFIRMED | Claude: Drop 'only' ('Scripts are affected if they ...; see Script compatibility for the full list'), or add the missing cases. In ja, write 「`--help` や、そのコマンドが受け付けないオプション」 so that --help is not described as unaccepted. | PROMPT (evidence-first order) + HUMAN_CHECKLIST |
| INT-174 | v2.11.4 | security-considerations-5 | MEDIUM | CONFIRMED | Claude: security-considerations-5: add 'before 2.11.4, Codex CLI on Windows ran such calls anyway'. specific-changes-64 en: '... is now held with the same words as on Linux, instead of Codex CLI running it anyway.' | PROMPT (evidence-first order, FACT/INFERENCE split) + QUALITY_GATE |
| INT-185 | v2.11.5 | how-to-use-6 | CRITICAL | CONFIRMED | Claude: Drop the 'remove' option. Say the command now refuses such a word and prints the valid flags (L100), and tell scripts to pass the value with its flag name as shown by that message. Warn that a purge without the intended filter deletes every parked a... | PROMPT (evidence-first order, FACT/INFERENCE split) + QUALITY_GATE |
| INT-186 | v2.11.5 | how-to-use-5 | MEDIUM | CONFIRMED | Claude: State that workspace-sync has no dry-run or status mode, and that removing the word makes the call perform a real sync. Scripts that intended no change should drop the call instead. | PROMPT (QS/action keeps every condition of the claims it cites) + QUALITY_GATE (condition-word warning) |
| INT-187 | v2.11.5 | applicability-3 | MEDIUM | CONFIRMED | Claude: Split this into two statements: (1) `aidlc config` changes nothing and prints one line with both ways on, asking once at a terminal on a native install (L71); (2) for work records written by a newer AI-DLC, the per-channel behavior (L72). Keep the L... | PROMPT (evidence-first order, FACT/INFERENCE split) + QUALITY_GATE |
| INT-188 | v2.11.5 | quick_summary | MEDIUM | CONFIRMED | Claude: Say: 'At a terminal with Kiro CLI 2.24.1+, pressing Enter at the harness question now picks Kiro; --yes, --harness and existing projects are unchanged. Rebuild and reinstall plugins with their own Kiro agents to get the shorter start.' | PROMPT (QS/action keeps every condition of the claims it cites) + QUALITY_GATE (condition-word warning) |
| INT-189 | v2.11.5 | aws-developer-impact-1 | MEDIUM | CONFIRMED | Claude: Say: 'Any team whose CI reads `aidlc doctor` status should accept "warning" or gate on ok/exit code (on Kiro, unlisted agent models add warnings).' Drop the AWS framing or state it only as a premise. | PROMPT (AWS impact classes) + QUALITY_GATE (AWS product name outside UNKNOWN) |
| INT-190 | v2.11.5 | aws-developer-impact-1 | MEDIUM | CONFIRMED | Claude: Remove the clause from ja, or move it to both languages as an explicitly external premise outside the evidence-backed statements. / Ergo: Delete 'Kiro は AWS が提供する製品で' and keep the conditional sentence: 'AWS 上で開発するチームが AI-DLC を Kiro とともに使う場合にだけ影響します'. | PROMPT (JA/EN consistency checklist) + QUALITY_GATE (claim-pair check) |
| INT-191 | v2.11.5 | compatibility-7 | MEDIUM | CONFIRMED | Claude: 「進行中の作業では、Refined Mockups と Units Generation の変更について確認は求められません。」 Name the scope explicitly in both languages. | PROMPT (JA/EN consistency checklist) + QUALITY_GATE (claim-pair check) |
| INT-192 | v2.11.5 | specific-changes-3 | MEDIUM | CONFIRMED | Claude: 「以前は GitHub Copilot、Cursor、Kiro、opencode でレビュー設定が落ちることがありましたが、修正されました。」 In en, also write 'previously could be dropped'. | PROMPT (JA/EN consistency checklist) + QUALITY_GATE (claim-pair check) |
| INT-193 | v2.11.5 | how-to-use-7 | MEDIUM | CONFIRMED | Claude: Add 'in a Claude Code or Codex CLI project with no plugin installed and nothing composed' and name the command `aidlc engine plugin sync`. | PROMPT (QS/action keeps every condition of the claims it cites) + QUALITY_GATE (condition-word warning) |
| INT-203 | v2.12.0 | qs-7 (specific-changes-8) | MEDIUM | CONFIRMED | Add to Quick Summary item 7 and the claim: restoration with git checkout / unarchive works only when a commit still holds the work; deleting work that git does not have loses it for good (the tool asks once for that case). | PROMPT (QS/action keeps every condition of the claims it cites) + QUALITY_GATE (condition-word warning) |
| INT-204 | v2.12.0 | compatibility-8 | HIGH | CONFIRMED | Claude: Replace the en text of compatibility-8 with a translation of the ja text (L125 content): Unit records under refs/aidlc/claims/<intent-id8>/<unit> (or aidlc/claims/... where the host refuses the ref), plan under refs/aidlc/plans/<intent-id8>, no clai... | PROMPT (JA/EN consistency checklist) + QUALITY_GATE (claim-pair check) |
| INT-205 | v2.12.0 | quick_summary | MEDIUM | CONFIRMED | Claude: Add to QS5 (ja/en) and the summary: 'except when the active aidlc program itself is gone (still exit 4) or, on Windows, when a file is in use (exit 1)'. | PROMPT (QS/action keeps every condition of the claims it cites) + QUALITY_GATE (condition-word warning) |
| INT-206 | v2.12.0 | how-to-use-8 | MEDIUM | CONFIRMED | Claude: Restore the conditions in how-to-use-1/3/8 and QS4 in both languages. | PROMPT (QS/action keeps every condition of the claims it cites) + QUALITY_GATE (condition-word warning) |

## Non-mandatory records by category

### TITLE (27)

- Fix: Replace the version-only title with 'AI-DLC vX.Y.Z: <main change>' limited to what the section states.
- Recurrence target: PROMPT (title rule) + QUALITY_GATE (refuse version-only title)
- Fix required: RECOMMENDED 27
- Records: INT-014, INT-021, INT-025, INT-027, INT-034, INT-041, INT-044, INT-052, INT-053, INT-064, INT-069, INT-070, INT-076, INT-082, INT-091, INT-094, INT-101, INT-106, INT-113, INT-120, INT-123, INT-145, INT-155, INT-165, INT-184, INT-200, INT-213

### JA_WRITING (27)

- Fix: Rewrite the Japanese naturally and consistently; fix terms and stray spaces.
- Recurrence target: PROMPT (natural JA, small glossary) + HUMAN_CHECKLIST
- Fix required: OPTIONAL 27
- Records: INT-015, INT-033, INT-039, INT-051, INT-055, INT-062, INT-068, INT-071, INT-072, INT-079, INT-083, INT-092, INT-095, INT-102, INT-107, INT-112, INT-119, INT-128, INT-139, INT-156, INT-166, INT-179, INT-180, INT-181, INT-183, INT-197, INT-210

### CONDITION_LOSS (22)

- Fix: Restore the dropped condition from the cited line in the Quick Summary, action or claim, in both languages.
- Recurrence target: PROMPT (QS/action keeps every condition of the claims it cites) + QUALITY_GATE (condition-word warning)
- Fix required: RECOMMENDED 22
- Records: INT-030, INT-031, INT-067, INT-077, INT-104, INT-118, INT-124, INT-136, INT-137, INT-140, INT-141, INT-153, INT-161, INT-162, INT-163, INT-164, INT-175, INT-176, INT-177, INT-178, INT-199, INT-207

### COVERAGE (11)

- Fix: Add the omitted item, or record why it is left out; optional unless it changes an action.
- Recurrence target: PROMPT (coverage check of every section heading) + HUMAN_CHECKLIST
- Fix required: OPTIONAL 11
- Records: INT-017, INT-050, INT-061, INT-074, INT-105, INT-144, INT-146, INT-158, INT-169, INT-201, INT-212

### INFERENCE (11)

- Fix: Add basis, premises and scope to the inference, or demote to UNKNOWN.
- Recurrence target: PROMPT (INFERENCE requirements)
- Fix required: RECOMMENDED 11
- Records: INT-042, INT-056, INT-073, INT-093, INT-111, INT-116, INT-126, INT-127, INT-142, INT-154, INT-195

### STRUCTURE (9)

- Fix: Restructure or reword the item so FACT, action and process notes are separate.
- Recurrence target: PROMPT (Recommended Action classes) + HUMAN_CHECKLIST
- Fix required: OPTIONAL 9
- Records: INT-016, INT-020, INT-028, INT-040, INT-043, INT-049, INT-054, INT-063, INT-078

### OTHER (8)

- Fix: Adjust record display or evidence provenance wording as described.
- Recurrence target: RECORD_DISPLAY / INPUT_MANIFEST (WP7) + HUMAN_CHECKLIST
- Fix required: OPTIONAL 8
- Records: INT-001, INT-002, INT-004, INT-006, INT-008, INT-010, INT-012, INT-108

### FACT_EXTRACTION (8)

- Fix: Correct the FACT so it matches the cited line.
- Recurrence target: PROMPT (evidence-first order) + HUMAN_CHECKLIST
- Fix required: RECOMMENDED 8
- Records: INT-084, INT-086, INT-090, INT-099, INT-110, INT-194, INT-202, INT-208

### EN_WRITING (7)

- Fix: Rewrite the English plainly; drop source-mimicking phrases and pipeline jargon.
- Recurrence target: PROMPT (plain English, no pipeline jargon) + HUMAN_CHECKLIST
- Fix required: OPTIONAL 7
- Records: INT-038, INT-096, INT-129, INT-147, INT-157, INT-167, INT-198

### EVIDENCE_INTERPRETATION (6)

- Fix: Align the claim with what the cited line says; label judgment as INFERENCE.
- Recurrence target: PROMPT (evidence-first order, FACT/INFERENCE split) + QUALITY_GATE
- Fix required: RECOMMENDED 6
- Records: INT-019, INT-032, INT-066, INT-089, INT-100, INT-214

### JA_EN_CONSISTENCY (6)

- Fix: Make the ja and en text of the claim carry the same scope and facts.
- Recurrence target: PROMPT (JA/EN consistency checklist) + QUALITY_GATE (claim-pair check)
- Fix required: RECOMMENDED 6
- Records: INT-026, INT-168, INT-170, INT-182, INT-196, INT-211

### STRUCTURE (integrator-assigned) (6)

- Fix: Restructure or reword the item so FACT, action and process notes are separate.
- Recurrence target: PROMPT (Recommended Action classes) + HUMAN_CHECKLIST
- Fix required: NO 1, OPTIONAL 5
- Records: INT-029, INT-035, INT-046, INT-057, INT-080, INT-097

### AWS_IMPACT (5)

- Fix: Use DIRECT/CONTEXTUAL/UNKNOWN impact; no AWS product the section does not name.
- Recurrence target: PROMPT (AWS impact classes) + QUALITY_GATE (AWS product name outside UNKNOWN)
- Fix required: RECOMMENDED 5
- Records: INT-037, INT-048, INT-114, INT-117, INT-143

### SUMMARY (3)

- Fix: Make the summary cover or explicitly bound what it summarizes.
- Recurrence target: PROMPT (summary coverage) + HUMAN_CHECKLIST
- Fix required: RECOMMENDED 3
- Records: INT-024, INT-125, INT-209

### JA_WRITING (integrator-assigned) (2)

- Fix: Rewrite the Japanese naturally and consistently; fix terms and stray spaces.
- Recurrence target: PROMPT (natural JA, small glossary) + HUMAN_CHECKLIST
- Fix required: OPTIONAL 2
- Records: INT-036, INT-045

### INFERENCE (integrator-assigned) (1)

- Fix: Add basis, premises and scope to the inference, or demote to UNKNOWN.
- Recurrence target: PROMPT (INFERENCE requirements)
- Fix required: RECOMMENDED 1
- Records: INT-013

### RELEASE_CLASSIFICATION (1)

- Fix: Keep the release classification consistent across title, summary and unknowns.
- Recurrence target: PROMPT + QUALITY_GATE (classification consistency)
- Fix required: OPTIONAL 1
- Records: INT-085

## Prevention proposals (INFERENCE, to be decided in FEAT-004)

- QUALITY_GATE: warn when a condition word on the cited line (only, unless, when, until, plain, stable) is missing from a Quick Summary item or action that cites the claim (Claude measured 55% of recorded condition words absent from en claim text; a screening signal, not a defect count).
- QUALITY_GATE: flag actions containing `SKIP_`, `--force`, `purge`, `delete` or `rm` for mandatory human review; never advise removing an argument of a destructive command.
- QUALITY_GATE: refuse a version-only title; flag AWS product names outside an UNKNOWN claim when the section names none.
- PROMPT: JA/EN consistency checklist, natural Japanese with a small glossary (synthetic CI, bare fixtures, settlement, build), INFERENCE needs basis and scope, actions must come from the source or be labelled INFERENCE with their risk.
- HUMAN_CHECKLIST: derived recommended actions, destructive-command advice and restore conditions need an explicit human check.
- ChatGPT CGPT-5: add the restore-condition check for destructive features (v2.12.0 `intent delete`) to the checklist.

## Out of scope for this work package

No candidate text is revised here (FEAT-003). Past evidence is unchanged. No HUMAN_APPROVED, no publication, no push.
