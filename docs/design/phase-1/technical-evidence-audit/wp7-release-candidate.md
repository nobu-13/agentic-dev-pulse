# WP7: Release candidate (AI-DLC v2.11.5 and v2.11.4)

## What this is

- A **candidate**, not published data. `review_status` stays `REVIEW_REQUIRED`; `HUMAN_APPROVED` is not set; no `human_review` marker exists; labels keep `preview_not_published: true` and add `candidate_not_published: true`.
- It lives under `docs/evidence/phase-1/technical-evidence-audit/aidlc-candidate/`. `data/site-data/` was not created and no data was registered there. The Publication Gate refuses anything under `docs/evidence` by design.
- The original analyses in `docs/evidence/phase-1/final-refinement/aidlc-final/` are unchanged. The candidate is a new revision with 6 claim edits and 1 removal.
- The Kiro official site sources stay disabled. The AI-DLC early publication is a separate step from the original two-package MVP (Kiro and AI-DLC); finishing it does not complete that MVP.
- All checks are AI checks. No human has reviewed the facts, the Japanese or the licence.

## Files and hashes

Record hash = sha256 of `adp.util.canonical_json(record)` (sorted keys, separators `,` and `:`, `ensure_ascii` false, UTF-8), the same function as `publish_check.review_digest`, so a reviewer's marker can later quote it. File hash = sha256 of the file bytes. Machine-readable: `candidate-hashes.json`.

| update_id | record sha256 | file sha256 | file |
|---|---|---|---|
| aidlc-release-v2.11.5 | `8e3ad7056f4cf230f811dd0e1fbe00f22853fd95f73448a2275d12b4ae847853` | `3afbdd250a8935f98169462ff5f787f03c2fd2c38d8e596c0f4a431ceec0fbd6` | aidlc-candidate/candidate-site-data/updates/aidlc-release-v2.11.5.json |
| aidlc-release-v2.11.4 | `271e32995e5ea80668898b07dd73ac76c70b7c51f3b5fa02a73d806dffacbaa3` | `7246497b2c4dfbcb3e2cea4114611a1dff61770ef2c5078452c5041daf5f2222` | aidlc-candidate/candidate-site-data/updates/aidlc-release-v2.11.4.json |

Verify: `python3 -m pytest -q tests/adp/test_adp_technical_evidence_audit.py` recomputes both hashes.

## Gate results for the candidate

Applied directly to each candidate record (VERIFIED, `scripts/phase1_technical_audit.py`): `record.validate_record` (schema), `urlcheck.external_url_problems` (HTTPS), analysis digest (`output_sha256` equals `analysis_digest`), `quality.pin_problems`, `unknown_record_problems`, `aws_record_problems`, `coverage_record_problems`, JA/EN presence. Problems found: v2.11.5 0, v2.11.4 0. Mechanical flags (`condition_record_flags`, `parity_record_flags`): v2.11.5 0, v2.11.4 0.

- Quality Gate `run_gate` on a full run directory: NOT_EXECUTED. A revision has no `plan.json` or analysis-input bundle (the bundles are not in git), so the record-level checks above were applied directly. This is the stated limit of the check.
- Publication Gate `check_published` on a temp copy: refused, as required. Codes: `LOCAL_DRY_RUN, NOT_MARKED_PUBLISHED, NO_HUMAN_REVIEW, PREVIEW, REVIEW_STATUS`. `EXTERNAL_URL_NOT_HTTPS` among them: False. `RECORD_SCHEMA` among them: False. The refusals are the missing human approval and preview labels, which is the intended state.

## Before and after

### v2.11.5 `specific-changes-2`

- Before (EN): Work whose record a newer AI-DLC wrote now offers the update instead of a refusal in engine words: a native install asks only once, and a yes updates AI-DLC, refreshes the project and carries on with what you typed. Other installs and unattended runs get one line with their own step. `aidlc doctor`, `aidlc unit claim` and `aidlc unit release` say the same, and no Unit of such work is claimed from the older release.
- After (EN): Work whose record a newer AI-DLC wrote now offers the update instead of a refusal in engine words: a native install asks only once, and a yes updates AI-DLC, refreshes the project and carries on with what you typed. A copied install, a pinned project, a package manager's install and an unattended run get one line with their own step. `aidlc doctor`, `aidlc unit claim` and `aidlc unit release` say the same, and no Unit of such work is claimed from the older release.
- After (JA): 新しい AI-DLC が記録を書いた作業は、エンジンの言葉での拒否ではなく、更新の提案を出すようになりました。ネイティブのインストールでは一度だけ尋ね、はいと答えると AI-DLC を更新し、プロジェクトを更新して、入力した内容で続けます。コピーしたインストール、ピン留めしたプロジェクト、パッケージマネージャーのインストール、無人実行には、それぞれの手順を示す1行が出ます。`aidlc doctor`、`aidlc unit claim`、`aidlc unit release` も同じことを述べ、そのような作業の Unit は古いリリースから claim されません。

### v2.11.5 `compatibility-2`

- Before (EN): As implemented in the code at the pinned commit (`core/tools/aidlc-doctor.ts`, lines 703 to 723; not executed): the JSON carries `schemaVersion: 1`, `ok`, `code`, `status`, `message` (`<n> passed, <n> warnings, <n> failed`) and `data`. `code` is 2 when the update state is `invalid-config`, otherwise 1 when the report has failed checks, otherwise 0, and `ok` is true only when `code` is 0. `status` is `failed` when there are failed checks, `warning` when there are warnings, otherwise `ok`. So warnings alone give `status: warning` with `ok: true` and exit 0, and an `invalid-config` update state gives exit 2 with `ok: false`, while `status` still follows the counts. Usage errors (`--output` without `--export`, or `--export` with `--json` or `--quiet`) print JSON with `code: 2`, `status: usage` and `ok: false`.
- After (EN): As implemented in the code at the pinned commit (`core/tools/aidlc-doctor.ts`, lines 703 to 723; not executed): the JSON carries `schemaVersion: 1`, `ok`, `code`, `status`, `message` (`<n> passed, <n> warnings, <n> failed`) and `data`. `code` is 2 when the update state is `invalid-config`, otherwise 1 when the report has failed checks, otherwise 0, and `ok` is true only when `code` is 0. `status` is `failed` when there are failed checks, `warning` when there are warnings, otherwise `ok`. So warnings alone give `status: warning` with `ok: true` and exit 0, and an `invalid-config` update state gives exit 2 with `ok: false`, while `status` still follows the counts. Usage errors (`--output` without `--export`, or `--export` with `--json` or `--quiet`) exit 2. With `--json` they print JSON with `code: 2`, `status: usage` and `ok: false`; without `--json` they print the message as plain text.
- After (JA): 固定したコミットのコードでの実装としては(`core/tools/aidlc-doctor.ts` の 703〜723 行目。実行はしていません): JSON は `schemaVersion: 1`、`ok`、`code`、`status`、`message`(`<n> passed, <n> warnings, <n> failed`)、`data` を持ちます。`code` は、更新の状態が `invalid-config` なら 2、そうでなく失敗したチェックがあれば 1、それ以外は 0 で、`ok` は `code` が 0 のときだけ true です。`status` は、失敗したチェックがあれば `failed`、警告があれば `warning`、それ以外は `ok` です。したがって、警告だけなら `status: warning`、`ok: true`、終了コード 0 になり、更新の状態が `invalid-config` なら `ok: false` で終了コード 2 になりますが、`status` は件数に従います。使い方の誤り(`--export` なしの `--output`、`--json` や `--quiet` と `--export` の併用)は終了コード 2 になります。`--json` を付けた場合は `code: 2`、`status: usage`、`ok: false` の JSON を出力し、付けない場合はメッセージをプレーンテキストで出力します。

### v2.11.5 `applicability-1`

- Before (EN): People and scripts that run `aidlc config` (a refreshing section too) in a project set up with a newer AI-DLC than their computer has. Only a native install asks about the update.
- After (EN): People and scripts that run `aidlc config` (a refreshing section too) in a project set up with a newer AI-DLC than their computer has. Only a native install at a terminal asks about the update.
- After (JA): コンピューターより新しい AI-DLC で設定されたプロジェクトで `aidlc config`(更新を行うセクションを含む)を実行する人とスクリプト。更新について尋ねるのは、端末でのネイティブのインストールだけです。

### v2.11.5 `aws-developer-impact-2` (removed)

- Before (EN): A CI or deployment job of an AWS project that runs `aidlc config`, `aidlc unit pin`, `aidlc system workspace-sync`, `aidlc engine worktree`, `aidlc engine plugin sync` or reads `aidlc doctor --json` may behave differently after the upgrade, in the situations listed under compatibility. This is an inference about how the listed script changes reach such a job; no source mentions AWS.
- Reason: The AWS link is an assumption of the analysis itself; no source mentions AWS.

### v2.11.5 quick_summary[6] (replaced)

- Before (EN): AWS relevance is indirect: no change names an AWS service. A CI/CD job that wraps the commands above may see a different exit code or a refusal after the upgrade.
- After (EN): AWS relevance: not shown. No change names an AWS service, so no AWS-specific impact is claimed. The script-facing changes above apply to any CI/CD job that runs those commands, whether or not it belongs to an AWS project.

### v2.11.4 `specific-changes-10`

- Before (EN): Existing behavior, not new in 2.11.4: the `infra` scope file at this commit declares `guard_policy: off`, `plan_approval: on`, `summary_confirmation: on`, `skeleton: on`, `sensors: on` and `collaborators: off`. Guard Policy `off` for `infra` has been the default since 2.11.0: the 2.11.0 entry in the CHANGELOG at this commit (line 379) changed the default to `off` on every shipped scope except `enterprise`, where `security-patch` and `infra` were `strict`.
- After (EN): Existing behavior, not new in 2.11.4: the `infra` scope file at this commit declares `guard_policy: off`, `plan_approval: on`, `summary_confirmation: on`, `sensors: on` and `collaborators: off`. Guard Policy `off` for `infra` has been the default since 2.11.0: the 2.11.0 entry in the CHANGELOG at this commit (line 379) changed the default to `off` on every shipped scope except `enterprise`, where `security-patch` and `infra` were `strict`.
- After (JA): 2.11.4 で新しくなったものではありません。既存の動作です。このコミットの `infra` スコープのファイルは、`guard_policy: off`、`plan_approval: on`、`summary_confirmation: on`、`sensors: on`、`collaborators: off` を宣言しています。`infra` の Guard Policy `off` は 2.11.0 からの既定値です。このコミットの CHANGELOG の 2.11.0 の項(379行目)が、`enterprise` を除くすべての出荷済みスコープで既定値を `off` に変更しており、`security-patch` と `infra` はそれまで `strict` でした。

### v2.11.4 `how-to-use-2`

- Before (EN): In scripts that refresh a Kiro CLI (V2) project, pass `--harness kiro-v2`, for example `aidlc config --harness kiro-v2 --yes`.
- After (EN): A script that passes `--harness kiro` to refresh a Kiro CLI (V2) project must pass `--harness kiro-v2` instead, for example `aidlc config --harness kiro-v2 --yes`. A refresh without `--harness` keeps the project's harness.
- After (JA): Kiro CLI (V2) のプロジェクトを更新するために `--harness kiro` を渡しているスクリプトは、代わりに `--harness kiro-v2` を渡します。たとえば `aidlc config --harness kiro-v2 --yes` です。`--harness` なしの更新は、プロジェクトのハーネスをそのまま保ちます。

- Evidence added: r1

### v2.11.4 `security-considerations-2`

- Before (EN): Data loss and installs: before 2.11.4, `aidlc system versions prune --help` deleted the retained releases, and it now prints its usage. An unattended job no longer installs a system package nobody asked for on finished or archived work. A background helper's record is kept in `aidlc/.aidlc-sessions/`, so `git add -A` cannot commit it, and `/aidlc-issue-report` replaces names and project details with labels and never sends anything.
- After (EN): Data loss and installs: before 2.11.4, `aidlc system versions prune --help` deleted the retained releases, and it now prints its usage. A system package install the agent starts on finished or archived work, which no approved plan names, is held in unattended runs too. A background helper's record is kept in `aidlc/.aidlc-sessions/`, so `git add -A` cannot commit it, and `/aidlc-issue-report` replaces names and project details with labels and never sends anything.
- After (JA): データ消失とインストール: 2.11.4 より前は、`aidlc system versions prune --help` が保持していたリリースを削除しており、今は使い方を表示します。終了済みまたはアーカイブ済みの作業でエージェントが開始する、承認したどのプランにも挙がっていないシステムパッケージのインストールは、無人実行でも保留されます。バックグラウンドのヘルパーの記録は `aidlc/.aidlc-sessions/` に保存されるため、`git add -A` はコミットできず、`/aidlc-issue-report` は名前とプロジェクトの詳細をラベルに置き換え、何も送信しません。

Full before and after text in both languages: `aidlc-candidate/before-after-diff.json`. The summaries and all other claims are unchanged.

## Previews and tables

- Final article previews (JA and EN, full text with labels and evidence links): `aidlc-candidate/preview/aidlc-release-v2.11.5.en.md`, `.ja.md`, `aidlc-release-v2.11.4.en.md`, `.ja.md`.
- Claim to evidence table with pinned permalinks: `aidlc-candidate/claim-evidence-table.md`.

## Unconfirmed items (UNKNOWN claims of the candidate and open points)

| version | claim | text (cut) | reason |
|---|---|---|---|
| v2.11.5 | aws-developer-impact-1 | No change in this release names an AWS service, an AWS-oriented path or an AWS term, so a direct effect on AWS development is not shown. The Kiro changes concern Kiro setup and model checks and are not classified as AWS-specific here. | NOT_DETERMINABLE_FROM_PRIMARY_SOURCES |
| v2.11.5 | unknowns-1 | The exit code of `aidlc config` for the case where it asks at a terminal on a native install whether to update this computer, and the answer is yes or no, is not stated in the CHANGELOG or in the documentation ranges read. | NOT_DETERMINABLE_FROM_PRIMARY_SOURCES |
| v2.11.5 | unknowns-2 | What "AI-DLC's bare first command" is, and whether other ways of narrowing an Always allow rule are affected, is not stated in the CHANGELOG or in the Kiro documentation range read. | NOT_DETERMINABLE_FROM_PRIMARY_SOURCES |
| v2.11.5 | unknowns-3 | Whether `status: failed` always goes with exit 1, and whether any value of `status` other than `failed`, `warning`, `ok` and `usage` exists, is not shown by the range read (`aidlc-doctor.ts` lines 584 to 739): the exit code comes from `report.failed` and `stat | NOT_DETERMINABLE_FROM_PRIMARY_SOURCES |
| v2.11.5 | unknowns-4 | AI-DLC was not run here. Upstream measurements in the CHANGELOG (such as 0.49 s to 0.23 s per call) were not reproduced, and every behavior in this analysis is as documented or as implemented in the code read. A human or an independent reviewer has not checked | OUT_OF_SCOPE |
| v2.11.4 | aws-developer-impact-3 | Which AWS account, credentials or tool (a CDK or Terraform command, for example) Environment Provisioning uses to apply the IaC, and whether a run with no person applies it, are not stated in the CHANGELOG, the two core files or the guide range. The other chan | NOT_DETERMINABLE_FROM_PRIMARY_SOURCES |
| v2.11.4 | unknowns-1 | Whether an unattended run of the `infra` plan (a job with no person present) counts as the "undirected work" for which the scope file lowers plan approval, and so what it does at the code plan approval (hold, stop or continue), is not stated. Checked: the CHAN | NOT_DETERMINABLE_FROM_PRIMARY_SOURCES |
| v2.11.4 | unknowns-2 | Whether `test-pro` is a plugin shipped by AI-DLC or by another party, and so who rebuilds it, is not stated in the CHANGELOG section read. The behavior of a project with no Way of Working words at all (neither the `Integration branch` line nor the words) is al | NOT_DETERMINABLE_FROM_PRIMARY_SOURCES |
| v2.11.4 | unknowns-3 | AI-DLC was not run here. Upstream measurements in the CHANGELOG (3 to 12 approval cards a run going to none, 22 or more dialogs going to 2 or fewer) were not reproduced, and every behavior in this analysis is as documented. A human or an independent reviewer h | OUT_OF_SCOPE |

Also open:

- Behavior of aidlc was never executed (NOT_EXECUTED). Upstream measurements are REPORTED.
- Terms of use: the `GRANTED` publication permission of the three sources is an agent proposal, not verified by a human. The `supplement_paths` allowlist widening is a recorded human decision still to confirm.
- The `AI_TOKEN_CHECK` claims (see WP3) were not compared line by line.
- Analysis body size is above the 0.5 to 0.7 guideline in English (metric only).
- Whether an unattended `infra` run counts as undirected work (v2.11.4) is not stated by any source read.
- The review text of the earlier Crew review is not in the repository (REPORTED only).

## Inference list (candidate)

| version | claim | classification | text (cut) | basis (cut) |
|---|---|---|---|---|
| v2.11.5 | use-cases-1 |  | Teams that share one project across computers on different AI-DLC versions are protected from a silent downgrade of the project files, and a Unit that conflicts with main is stopped when it is pinned  | Derived from the new exit 5 and the pin-time conflict check (lines 71, 97, 98); the CHANGELOG does not describe these as use cases. |
| v2.11.5 | how-to-use-2 |  | In a job that runs `aidlc config`, treat exit 5 as "action needed" and not as success or failure. `ok` is `true` in that case, so read the exit code or `status`. Clear it by updating the computer or p | Line 97 gives `"ok": true, "status": "action-needed"` with exit 5; treating it as a third state is my recommendation. |
| v2.11.4 | aws-developer-impact-2 | CONTEXTUAL_IMPACT | An unattended job that runs the `infra` plan for an AWS workload now has a code plan approval at Code Generation that the 13-stage plan did not have, unless the scope file's lowering of plan approval  | CHANGELOG line 10 lists unattended runs on the infra plan as affecting scripts and line 145 adds Code Generation with its code plan approval; the scope file declares plan_approval: on (line 14) and lo |
| v2.11.4 | use-cases-1 |  | The `infra` plan can be used to have AI-DLC draft infrastructure code (Terraform or CDK) for review, with the code plan approval as the human checkpoint; Build and Test only runs static checks, and En | Derived from the CHANGELOG line 56 and the scopes guide line 76 at this commit; they do not present this as a use case. |
| v2.11.4 | use-cases-2 |  | Teams that use both Kiro IDE and Kiro CLI on its v3 engine can keep one `--harness kiro` install for both; only a project that runs Kiro CLI on its V2 engine needs `--harness kiro-v2`. | Follows from line 24, which says Kiro serves Kiro IDE, Kiro CLI on v3, or both on one project. |
| v2.11.4 | how-to-use-3 |  | If a script reads a stored harness id (the `--json` fields `harness` and `distribution`, `harness.json` or `AIDLC_HARNESS_NAME`) and passes it back as `--harness`, map a stored `kiro` of an existing K | Line 137 says these ids keep their meaning (`kiro` is Kiro CLI (V2)) while the argument `kiro` now selects Kiro; the mapping is my recommendation. |
| v2.11.4 | how-to-use-9 |  | Before moving an unattended `infra` job to 2.11.4, run it once with a person present on a test project and watch what happens at the code plan approval of Code Generation. | The sources do not say what an unattended run does at the approval (see unknowns); a trial run is the only way to see it. This is my recommendation. |
| v2.11.4 | how-to-use-10 |  | Before the first real `infra` run against an AWS account, read the questions of the Environment Provisioning stage (VPCs, subnets, security groups, NACLs, secrets injection, cross-account connectivity | The stage file lists these questions and does not name the account or credentials (see unknowns); the preparation step is my recommendation. |
| v2.11.4 | how-to-use-12 |  | Plugin authors rebuild an affected plugin with `aidlc plugin build <harness>` and ship the rebuilt version; people who use the plugin install it again. | Line 20 says the plugins take the fixes once built again and installed again; who does which step is my reading. |
| v2.11.4 | constraints-2 |  | The `infra` stage counts of the scopes guide are consistent once Initialization is counted: the stage matrix marks 15 stages for `infra` (Initialization's 3 plus 12), the scope card's "12 of 30" leave | I counted the rows of the guide's stage matrix for infra at this commit; the guide does not state this reconciliation itself. |

## Human review procedure

1. Check out this branch at the commit named in the final report. Run `python3 -m pytest -q tests/adp/test_adp_technical_evidence_audit.py` and confirm the hashes in `candidate-hashes.json` match.
2. Read the two English and two Japanese previews. For each claim open the pinned permalink and the lines around it. Start with the claims marked Layer 1 and the exit code and Breaking items; use `claim-audit.json` for the `AI_TOKEN_CHECK` tier.
3. Decide the open questions above: terms of use for quoting and summarising, the allowlist widening, whether to keep v2.11.4 `aws-developer-impact-2`, and whether the English length is acceptable.
4. Compare before and after (WP7 section, `before-after-diff.json`) and accept or reject each correction.
5. If you approve: a person, not an agent, adds the `human_review` marker (`decision: APPROVED`, `reviewed_by`, `reviewed_at`, `reviewed_content_sha256`, `reviewed_record_sha256` equal to the record hash above) and sets `review_status` in a separate pull request that creates `data/site-data/`. The Publication Gate re-checks the marker against the record. This audit does none of that.
6. If you change any claim, the record hash changes and the marker must be made again. Re-run this script's checks after edits.
7. Do not enable any Kiro official site source for this. That remains a separate decision.
