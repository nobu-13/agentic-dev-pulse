# aidlc-release-v2.10.0 (REVIEW_REQUIRED)

Old record hash: `fa32982bb28ab01654882eb99be130e089e13e41613b962924774f02d7d2e4d0`
New record hash: `800a4bc1e70f45302788b3c53c32970f635563e7c3bc831bf3abc64078142fcd`
Old approved review digest: `20bc38403f6f3ec1aacddfad11095f8d0dcfcad0589bb1ecb5588d9a741973f5`
New review digest: `800a4bc1e70f45302788b3c53c32970f635563e7c3bc831bf3abc64078142fcd`

Classification: renderer_fix, common_content, language_field_fix, claim_fix, title_fix, text_fix

## Change reason

- Renderer and UI fixes (WP5 marked English fallback, WP6 reader view and approval wording, WP7 UI hardening) apply to every article through the site code. They change no record. The rendered page text changes, so a reader must approve them as a template change.
- Shared content (glossary packages/aidlc/glossary.json, analysis note wording, package pages) is fixed once, not per article. The English-only analysis note is shown with a marked English fallback (WP5) until a Japanese note is approved.
- 6 claim(s) had an English-only `basis`; the candidate adds basis_i18n {en: same text, ja: machine-drafted translation of that text}.
- 1 claim(s) declared DIRECT_IMPACT but the claim text does not support it (WP4 consistency rule: a service name alone is not DIRECT). The candidate sets aws_impact_class to the heuristic suggestion. A reader must confirm it.
- Round 1 independent review (EN O-L1): the generic title 'Main technical changes' is replaced by the main change, restated from the first Quick Summary item or summary of this record. Machine drafted, not verified.
- Round 2 independent review text fixes (R2 EN 23): literal sentence replacements (and, for the v2.12.0 `intent delete` key point, a changed action label) that add nothing the record's own claims do not already state. Machine drafted, not verified.
- Round 4 independent review text fixes (R4 EN S-14, R4 EN S-4): literal sentence replacements, spelling and term fixes, three changed action labels (v2.8.0 two items, v2.2.0 one item) and one added evidence reference (v2.7.0 security-considerations-1 gains r5, an existing reference of the same record) that add nothing the record's own claims or cited CHANGELOG lines do not already state. Machine drafted, not verified.
- Round 3 independent review text fixes (R3 EN C19, R3 EN C6, R3 EN C8): literal sentence replacements, wording and spelling fixes, one changed action label (v2.1.6 Kiro hook) and one added UNKNOWN claim (v2.11.1) that add nothing the record's own claims do not already state. Machine drafted, not verified.

Finding IDs: RC-JA-ENGLISH, RC-STATUS-LINE, RC-AWS-BADGE, R1-TITLE, R2-EN-23, R3-EN-C19, R3-EN-C6, R3-EN-C8, R4-EN-S-14, R4-EN-S-4

## Approval needed

- Template and renderer changes alter reader-visible content: human approval is required before they are released.
- Human review of 6 machine-drafted Japanese basis translation(s) (not verified).
- Human review of the round 1, 2, 3 and 4 title and text fixes (machine drafted, EN and JA, not verified).
- Human semantic review of 1 AWS impact class change(s) (heuristic, not verified).
- A new Approval Manifest entry and registry entry are needed before any publication. None is created here.

## Diff (57 field changes; full list in candidates/aidlc-release-v2.10.0/diff.json)

- `/approval/approval_ref`: remove (approval and publication management metadata)
- `/approval/approved_at`: remove (approval and publication management metadata)
- `/approval/approved_by`: remove (approval and publication management metadata)
- `/claims/10/basis`: change
  - old: "Derived from the stated coexistence of non-colliding harnesses and the list of supported harnesses. The changelog does not mention AWS workloads for this change."
  - new: "Derived from the stated coexistence of non-colliding harnesses and the list of supported harnesses. The CHANGELOG does not mention AWS workloads for this change."
- `/claims/10/basis_i18n/en`: add
  - new: "Derived from the stated coexistence of non-colliding harnesses and the list of supported harnesses. The CHANGELOG does not mention AWS workloads for this change."
- `/claims/10/basis_i18n/ja`: add
  - new: "衝突しないハーネスの共存が明記されていることと、対応ハーネスの一覧から導いたものである。この変更について、CHANGELOG は AWS ワークロードに言及していない。"
- `/claims/11/basis`: change
  - old: "The changelog says configuration keeps the current provider unless Bedrock is explicitly selected, and the upgrade step runs the config command in each project. The combination is reasoning and the changelog does not state it for existing Bedrock setups."
  - new: "The CHANGELOG says configuration keeps the current provider unless Bedrock is explicitly selected, and the upgrade step runs the config command in each project. The combination is reasoning and the CHANGELOG does not state it for existing Bedrock setups."
- `/claims/11/basis_i18n/en`: add
  - new: "The CHANGELOG says configuration keeps the current provider unless Bedrock is explicitly selected, and the upgrade step runs the config command in each project. The combination is reasoning and the CHANGELOG does not state it for existing Bedrock setups."
- `/claims/11/basis_i18n/ja`: add
  - new: "CHANGELOG は、Bedrock が明示的に選択されない限り、設定は現在のプロバイダーを維持し、アップグレード手順では各プロジェクトで config コマンドを実行すると述べている。この組み合わせは推論であり、既存の Bedrock 環境について CHANGELOG は述べていない。"
- `/claims/11/contextual/reasoning/en`: change
  - old: "The upgrade steps run the config command in each project and the changelog says the current provider is kept. From this I infer that an existing Bedrock setup stays in place."
  - new: "The upgrade steps run the config command in each project and the CHANGELOG says the current provider is kept. From this the analysis infers that an existing Bedrock setup stays in place."
- `/claims/12/basis`: change
  - old: "Use case derived from the coexistence statement. The changelog gives no concrete scenario, so this is a suggestion."
  - new: "Use case derived from the coexistence statement. The CHANGELOG gives no concrete scenario, so this is a suggestion."
- `/claims/12/basis_i18n/en`: add
  - new: "Use case derived from the coexistence statement. The CHANGELOG gives no concrete scenario, so this is a suggestion."
- `/claims/12/basis_i18n/ja`: add
  - new: "ユースケースは共存の記述から導いたものである。CHANGELOG は具体的なシナリオを示していないため、これは提案である。"
- `/claims/13/basis`: change
  - old: "Use case derived from the checkpoint and recovery statement. The changelog gives no concrete scenario, so this is a suggestion."
  - new: "Use case derived from the checkpoint and recovery statement. The CHANGELOG gives no concrete scenario, so this is a suggestion."
- `/claims/13/basis_i18n/en`: add
  - new: "Use case derived from the checkpoint and recovery statement. The CHANGELOG gives no concrete scenario, so this is a suggestion."
- `/claims/13/basis_i18n/ja`: add
  - new: "ユースケースはチェックポイントと復旧の記述から導いたものである。CHANGELOG は具体的なシナリオを示していないため、これは提案である。"
- `/claims/17/basis`: change
  - old: "The changelog says retired flags are consumed rather than becoming intent text and unknown positionals are rejected. Which local scripts pass them is not in the changelog, so the check and the removal are precautions derived from that statement, not source instructions."
  - new: "The CHANGELOG says retired flags are consumed rather than becoming intent text and unknown positionals are rejected. Which local scripts pass them is not in the CHANGELOG, so the check and the removal are precautions derived from that statement, not source instructions."
- `/claims/17/basis_i18n/en`: add
  - new: "The CHANGELOG says retired flags are consumed rather than becoming intent text and unknown positionals are rejected. Which local scripts pass them is not in the CHANGELOG, so the check and the removal are precautions derived from that statement, not source instructions."
- `/claims/17/basis_i18n/ja`: add
  - new: "CHANGELOG は、廃止されたフラグは消費され、意図テキストにはならず、未知の位置引数は拒否されると述べている。どのローカルスクリプトがそれらを渡しているかは CHANGELOG にないため、確認と削除はこの記述から導いた予防措置であり、ソースの指示ではない。"
- `/claims/18/basis`: change
  - old: "The changelog states the version output. Using it as an upgrade check is a suggestion, not a documented step."
  - new: "The CHANGELOG states the version output. Using it as an upgrade check is a suggestion, not a documented step."
- `/claims/18/basis_i18n/en`: add
  - new: "The CHANGELOG states the version output. Using it as an upgrade check is a suggestion, not a documented step."
- `/claims/18/basis_i18n/ja`: add
  - new: "CHANGELOG はバージョン出力を述べている。これをアップグレード確認に使うことは提案であり、文書化された手順ではない。"
- `/claims/23/text/en`: change
  - old: "Intent creation now consumes the retired `--init` and `--force` flags instead of adding them to the intent text, and rejects unknown positional arguments; scripts that pass unknown positional arguments to intent creation must be updated."
  - new: "Intent creation now consumes the retired `--init` and `--force` flags instead of adding them to the intent text, and rejects unknown positional arguments."
- `/claims/23/text/ja`: change
  - old: "intent の作成は、廃止された `--init` と `--force` を intent テキストに入れず消費するようになり、未知の位置引数を拒否する。intent 作成に未知の位置引数を渡すスクリプトは更新が必要である。"
  - new: "intent の作成は、廃止された `--init` と `--force` を intent テキストに入れず消費するようになり、未知の位置引数を拒否する。"
- `/claims/28/text/en`: change
  - old: "The changelog does not say what makes a checkpoint verified or which operations are enforced differently."
  - new: "The CHANGELOG does not say what makes a checkpoint verified or which operations are enforced differently."
- `/claims/29/text/en`: change
  - old: "The changelog does not say which changes `aidlc config --yes` makes to an existing configuration."
  - new: "The CHANGELOG does not say which changes `aidlc config --yes` makes to an existing configuration."
- `/claims/9/aws_impact_class`: add
  - new: "PRODUCT_AWS_DEPENDENCY"
- `/claims/9/text/en`: change
  - old: "Configuration keeps the current provider and switches to Amazon Bedrock only when it is explicitly selected, so updating alone does not move a project to Bedrock."
  - new: "Configuration keeps the current provider and switches to Amazon Bedrock only when it is explicitly selected."
- `/claims/9/text/ja`: change
  - old: "設定は現在のプロバイダーを維持し、Amazon Bedrock が明示的に選ばれた場合に限って切り替えます。そのため、更新しただけでプロジェクトが Bedrock に移ることはありません。"
  - new: "設定は現在のプロバイダーを維持し、Amazon Bedrock が明示的に選ばれた場合に限って切り替えます。"
- `/review_status`: change
  - old: "APPROVED"
  - new: "REVIEW_REQUIRED"
- `/source_metadata/analysis/quick_summary/4/text/en`: change
  - old: "The AIDA pull-request and issue workflows were extended."
  - new: "The AIDA pull-request and issue workflows (the CHANGELOG does not say what AIDA stands for) were extended."
- `/source_metadata/analysis/quick_summary/4/text/ja`: change
  - old: "AIDA のプルリクエストと Issue のワークフローが拡張されました。"
  - new: "AIDA(CHANGELOG は正式名を示していません)のプルリクエストと Issue のワークフローが拡張されました。"
- `/source_metadata/phase1_1_revision/base_record_review_digest`: add
  - new: "fa32982bb28ab01654882eb99be130e089e13e41613b962924774f02d7d2e4d0"
- `/source_metadata/phase1_1_revision/heuristic_fields/0`: add
  - new: "claims[].aws_impact_class"
- `/source_metadata/phase1_1_revision/human_approved`: add
  - new: false
- `/source_metadata/phase1_1_revision/is_new_analysis`: add
  - new: false
- `/source_metadata/phase1_1_revision/kind`: add
  - new: "REMEDIATION_CANDIDATE"
- `/source_metadata/phase1_1_revision/machine_drafted_fields/0`: add
  - new: "claims[].basis_i18n.ja"
- `/source_metadata/phase1_1_revision/machine_drafted_fields/1`: add
  - new: "title"
- `/source_metadata/phase1_1_revision/machine_drafted_fields/2`: add
  - new: "summary"
- `/source_metadata/phase1_1_revision/machine_drafted_fields/3`: add
  - new: "quick_summary"
- `/source_metadata/phase1_1_revision/machine_drafted_fields/4`: add
  - new: "claims[].text"
- `/source_metadata/phase1_1_revision/reanalysis_run`: add
  - new: false
- `/source_metadata/phase1_1_revision/review_round`: add
  - new: "independent-review-round-4"
- `/source_metadata/phase1_1_revision/review_status`: add
  - new: "REVIEW_REQUIRED"
- `/source_metadata/phase1_1_revision/revision`: add
  - new: "phase-1.1/WP9"
- `/source_metadata/phase1_1_revision/round1_fixes/0`: add
  - new: "EN O-L1 title"
- `/source_metadata/phase1_1_revision/round2_fixes/0`: add
  - new: "R2 EN 23"
- `/source_metadata/phase1_1_revision/round3_fixes/0`: add
  - new: "R3 EN C19"
- `/source_metadata/phase1_1_revision/round3_fixes/1`: add
  - new: "R3 EN C6"
- `/source_metadata/phase1_1_revision/round3_fixes/2`: add
  - new: "R3 EN C8"
- `/source_metadata/phase1_1_revision/round4_fixes/0`: add
  - new: "R4 EN S-14"
- `/source_metadata/phase1_1_revision/round4_fixes/1`: add
  - new: "R4 EN S-4"
- `/summary/en`: change
  - old: "AI-DLC 2.10.0 rolls up the changes since 2.9.0. Updating needs `aidlc update` and `aidlc config --yes` in each project, and manual-copy users replace the whole runtime tree. The main changes are coexistence of harnesses, extended AIDA review, stronger human gates and recovery in Construction, and i
  - new: "AI-DLC 2.10.0 rolls up the changes since 2.9.0. Updating needs `aidlc update` and `aidlc config --yes` in each project, and manual-copy users replace the whole runtime tree. The main changes are coexistence of harnesses, an extended AIDA review (the CHANGELOG does not say what AIDA stands for), str
- `/summary/ja`: change
  - old: "AI-DLC 2.10.0 は 2.9.0 以降の変更をまとめたリリースです。更新には各プロジェクトでの `aidlc update` と `aidlc config --yes` が必要で、手動コピーの利用者はランタイムツリー全体を置き換えます。主な変更は、ハーネスの共存、AIDA レビューの拡張、Construction での人のゲートと復旧の強化、intent の作成が `--init` と `--force` を消費し、未知の位置引数を拒否するようになったことです。"
  - new: "AI-DLC 2.10.0 は 2.9.0 以降の変更をまとめたリリースです。更新には各プロジェクトでの `aidlc update` と `aidlc config --yes` が必要で、手動コピーの利用者はランタイムツリー全体を置き換えます。主な変更は、ハーネスの共存、AIDA レビューの拡張(CHANGELOG は AIDA の正式名を示していない)、Construction での人のゲートと復旧の強化、intent の作成が `--init` と `--force` を消費し、未知の位置引数を拒否するようになったことです。"
- `/title/en`: change
  - old: "AI-DLC v2.10.0: Main technical changes"
  - new: "AI-DLC v2.10.0: Harness coexistence, extended AIDA review, stronger Construction gates"
- `/title/ja`: change
  - old: "AI-DLC v2.10.0: 主な技術的変更"
  - new: "AI-DLC v2.10.0: ハーネスの共存、AIDA レビューの拡張、Construction のゲート強化"
