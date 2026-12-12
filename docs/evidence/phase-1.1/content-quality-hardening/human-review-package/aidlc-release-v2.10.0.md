# aidlc-release-v2.10.0 (REVIEW_REQUIRED)

Old record hash: `fa32982bb28ab01654882eb99be130e089e13e41613b962924774f02d7d2e4d0`
New record hash: `b149ad843574dec3cc4a053e591aa3d32c0b9dcdf3109d39085ae8e1d49a4c28`
Old approved review digest: `20bc38403f6f3ec1aacddfad11095f8d0dcfcad0589bb1ecb5588d9a741973f5`
New review digest: `b149ad843574dec3cc4a053e591aa3d32c0b9dcdf3109d39085ae8e1d49a4c28`

Classification: renderer_fix, common_content, language_field_fix, claim_fix, title_fix, text_fix

## Change reason

- Renderer and UI fixes (WP5 marked English fallback, WP6 reader view and approval wording, WP7 UI hardening) apply to every article through the site code. They change no record. The rendered page text changes, so a reader must approve them as a template change.
- Shared content (glossary packages/aidlc/glossary.json, analysis note wording, package pages) is fixed once, not per article. The English-only analysis note is shown with a marked English fallback (WP5) until a Japanese note is approved.
- 6 claim(s) had an English-only `basis`; the candidate adds basis_i18n {en: same text, ja: machine-drafted translation of that text}.
- 1 claim(s) declared DIRECT_IMPACT but the claim text does not support it (WP4 consistency rule: a service name alone is not DIRECT). The candidate sets aws_impact_class to the heuristic suggestion. A reader must confirm it.
- Round 1 independent review (EN O-L1): the generic title 'Main technical changes' is replaced by the main change, restated from the first Quick Summary item or summary of this record. Machine drafted, not verified.
- Round 2 independent review text fixes (R2 EN 23): literal sentence replacements (and, for the v2.12.0 `intent delete` key point, a changed action label) that add nothing the record's own claims do not already state. Machine drafted, not verified.

Finding IDs: RC-JA-ENGLISH, RC-STATUS-LINE, RC-AWS-BADGE, R1-TITLE, R2-EN-23

## Approval needed

- Template and renderer changes alter reader-visible content: human approval is required before they are released.
- Human review of 6 machine-drafted Japanese basis translation(s) (not verified).
- Human review of the round 1 and round 2 title and text fixes (machine drafted, EN and JA, not verified).
- Human semantic review of 1 AWS impact class change(s) (heuristic, not verified).
- A new Approval Manifest entry and registry entry are needed before any publication. None is created here.

## Diff (37 field changes; full list in candidates/aidlc-release-v2.10.0/diff.json)

- `/approval/approval_ref`: remove (approval and publication management metadata)
- `/approval/approved_at`: remove (approval and publication management metadata)
- `/approval/approved_by`: remove (approval and publication management metadata)
- `/claims/10/basis_i18n/en`: add
  - new: "Derived from the stated coexistence of non-colliding harnesses and the list of supported harnesses. The changelog does not mention AWS workloads for this change."
- `/claims/10/basis_i18n/ja`: add
  - new: "衝突しないハーネスの共存が明記されていることと、対応ハーネスの一覧から導いたものである。この変更について、CHANGELOG は AWS ワークロードに言及していない。"
- `/claims/11/basis_i18n/en`: add
  - new: "The changelog says configuration keeps the current provider unless Bedrock is explicitly selected, and the upgrade step runs the config command in each project. The combination is reasoning and the changelog does not state it for existing Bedrock setups."
- `/claims/11/basis_i18n/ja`: add
  - new: "CHANGELOG は、Bedrock が明示的に選択されない限り、設定は現在のプロバイダーを維持し、アップグレード手順では各プロジェクトで config コマンドを実行すると述べている。この組み合わせは推論であり、既存の Bedrock 環境について CHANGELOG は述べていない。"
- `/claims/12/basis_i18n/en`: add
  - new: "Use case derived from the coexistence statement. The changelog gives no concrete scenario, so this is a suggestion."
- `/claims/12/basis_i18n/ja`: add
  - new: "ユースケースは共存の記述から導いたものである。CHANGELOG は具体的なシナリオを示していないため、これは提案である。"
- `/claims/13/basis_i18n/en`: add
  - new: "Use case derived from the checkpoint and recovery statement. The changelog gives no concrete scenario, so this is a suggestion."
- `/claims/13/basis_i18n/ja`: add
  - new: "ユースケースはチェックポイントと復旧の記述から導いたものである。CHANGELOG は具体的なシナリオを示していないため、これは提案である。"
- `/claims/17/basis_i18n/en`: add
  - new: "The changelog says retired flags are consumed rather than becoming intent text and unknown positionals are rejected. Which local scripts pass them is not in the changelog, so the check and the removal are precautions derived from that statement, not source instructions."
- `/claims/17/basis_i18n/ja`: add
  - new: "CHANGELOG は、廃止されたフラグは消費され、意図テキストにはならず、未知の位置引数は拒否されると述べている。どのローカルスクリプトがそれらを渡しているかは CHANGELOG にないため、確認と削除はこの記述から導いた予防措置であり、ソースの指示ではない。"
- `/claims/18/basis_i18n/en`: add
  - new: "The changelog states the version output. Using it as an upgrade check is a suggestion, not a documented step."
- `/claims/18/basis_i18n/ja`: add
  - new: "CHANGELOG はバージョン出力を述べている。これをアップグレード確認に使うことは提案であり、文書化された手順ではない。"
- `/claims/9/aws_impact_class`: add
  - new: "PRODUCT_AWS_DEPENDENCY"
- `/review_status`: change
  - old: "APPROVED"
  - new: "REVIEW_REQUIRED"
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
  - new: "independent-review-round-2"
- `/source_metadata/phase1_1_revision/review_status`: add
  - new: "REVIEW_REQUIRED"
- `/source_metadata/phase1_1_revision/revision`: add
  - new: "phase-1.1/WP9"
- `/source_metadata/phase1_1_revision/round1_fixes/0`: add
  - new: "EN O-L1 title"
- `/source_metadata/phase1_1_revision/round2_fixes/0`: add
  - new: "R2 EN 23"
- `/summary/en`: change
  - old: "AI-DLC 2.10.0 rolls up the changes since 2.9.0. Updating needs `aidlc update` and `aidlc config --yes` in each project, and manual-copy users replace the whole runtime tree. The main changes are coexistence of harnesses, extended AIDA review, stronger human gates and recovery in Construction, and i
  - new: "AI-DLC 2.10.0 rolls up the changes since 2.9.0. Updating needs `aidlc update` and `aidlc config --yes` in each project, and manual-copy users replace the whole runtime tree. The main changes are coexistence of harnesses, an extended AIDA review (the CHANGELOG does not say what AIDA stands for), str
- `/summary/ja`: change
  - old: "AI-DLC 2.10.0 は 2.9.0 以降の変更をまとめたリリースです。更新には各プロジェクトでの `aidlc update` と `aidlc config --yes` が必要で、手動コピーの利用者はランタイムツリー全体を置き換えます。主な変更は、ハーネスの共存、AIDA レビューの拡張、Construction での人のゲートと復旧の強化、intent の作成が `--init` と `--force` を消費し、未知の位置引数を拒否するようになったことです。"
  - new: "AI-DLC 2.10.0 は 2.9.0 以降の変更をまとめたリリースです。更新には各プロジェクトでの `aidlc update` と `aidlc config --yes` が必要で、手動コピーの利用者はランタイムツリー全体を置き換えます。主な変更は、ハーネスの共存、AIDA レビューの拡張(CHANGELOG は AIDA の正式名を示していない)、Construction での人のゲートと復旧の強化、intent の作成が `--init` と `--force` を消費し、未知の位置引数を拒否するようになったことです。"
- `/title/en`: change
  - old: "AI-DLC v2.10.0: Main technical changes"
  - new: "AI-DLC v2.10.0: Harness coexistence, an extended AIDA review (the CHANGELOG does not say what AIDA stands for), stronger Construction gates"
- `/title/ja`: change
  - old: "AI-DLC v2.10.0: 主な技術的変更"
  - new: "AI-DLC v2.10.0: ハーネスの共存、AIDA レビューの拡張(CHANGELOG は AIDA の正式名を示していない)、Construction のゲート強化"
