# aidlc-release-v2.8.0 (REVIEW_REQUIRED)

Old record hash: `8985de878105e006c090ee7f77db177f81bd844718b7ec90027f55f8951d8e32`
New record hash: `1b77fcaa720a43d407ab2c192283ba94b1d22e78986c4793d8022a310af9529b`
Old approved review digest: `488d63fb87661d4290e60691572af3890918f159125c120d9b60d90fde8c46c6`
New review digest: `1b77fcaa720a43d407ab2c192283ba94b1d22e78986c4793d8022a310af9529b`

Classification: renderer_fix, common_content, language_field_fix, title_fix, text_fix

## Change reason

- Renderer and UI fixes (WP5 marked English fallback, WP6 reader view and approval wording, WP7 UI hardening) apply to every article through the site code. They change no record. The rendered page text changes, so a reader must approve them as a template change.
- Shared content (glossary packages/aidlc/glossary.json, analysis note wording, package pages) is fixed once, not per article. The English-only analysis note is shown with a marked English fallback (WP5) until a Japanese note is approved.
- 3 claim(s) had an English-only `basis`; the candidate adds basis_i18n {en: same text, ja: machine-drafted translation of that text}.
- Round 1 independent review (EN O-L1): the generic title 'Main technical changes' is replaced by the main change, restated from the first Quick Summary item or summary of this record. Machine drafted, not verified.
- Round 1 independent review text fixes (EN O-L6): literal sentence replacements that add nothing the record's own claims do not already state. Machine drafted, not verified.
- Round 5 independent review text fixes (R5 EN C2, R5 EN C7): literal sentence replacements, one regex (決定的 to 決定論的), one claim kind change (v1.0.1 FACT to INFERENCE), one changed action label (v2.6.18), added claims and one added key point (v2.11.0 Security, v2.7.0 UNKNOWN) that add nothing the record's own claims or the pinned CHANGELOG lines named in them do not already state. Machine drafted, not verified.
- Round 4 independent review text fixes (R4 EN S-7): literal sentence replacements, spelling and term fixes, three changed action labels (v2.8.0 two items, v2.2.0 one item) and one added evidence reference (v2.7.0 security-considerations-1 gains r5, an existing reference of the same record) that add nothing the record's own claims or cited CHANGELOG lines do not already state. Machine drafted, not verified.
- Round 3 independent review text fixes (R3 EN C1): literal sentence replacements, wording and spelling fixes, one changed action label (v2.1.6 Kiro hook) and one added UNKNOWN claim (v2.11.1) that add nothing the record's own claims do not already state. Machine drafted, not verified.

Finding IDs: RC-JA-ENGLISH, RC-STATUS-LINE, R1-TITLE, R1-EN-O-L6, R3-EN-C1, R4-EN-S-7, R5-EN-C2, R5-EN-C7

## Approval needed

- Template and renderer changes alter reader-visible content: human approval is required before they are released.
- Human review of 3 machine-drafted Japanese basis translation(s) (not verified).
- Human review of the round 1, 2, 3, 4, 5 and 6 title and text fixes (machine drafted, EN and JA, not verified).
- A new Approval Manifest entry and registry entry are needed before any publication. None is created here.

## Diff (41 field changes; full list in candidates/aidlc-release-v2.8.0/diff.json)

- `/approval/approval_ref`: remove (approval and publication management metadata)
- `/approval/approved_at`: remove (approval and publication management metadata)
- `/approval/approved_by`: remove (approval and publication management metadata)
- `/claims/16/text/en`: change
  - old: "The CHANGELOG lines do not describe the concrete provenance and verification steps (signature method, verification command, failure behavior). The section also gives no security assessment of this release."
  - new: "The 2.8.0 section does not describe the concrete provenance and verification steps. The 2.7.2 section of the same pinned CHANGELOG (lines 13 to 20) describes tag binding, rejection of a tag that does not match `AIDLC_VERSION`, and attestation verification with the optional GitHub CLI, but it names 
- `/claims/16/text/ja`: change
  - old: "来歴と検証の具体的な手順(署名方式、検証コマンド、失敗時の挙動)は、CHANGELOGの該当行に記載がない。このセクションにはこのリリースに対するセキュリティ上の評価もない。"
  - new: "2.8.0 のセクションには、来歴と検証の具体的な手順の記載がない。同じ固定 CHANGELOG の 2.7.2 のセクション(13〜20 行目)には、タグへの結び付け、`AIDLC_VERSION` と一致しないタグの拒否、任意の GitHub CLI によるアテステーション検証が書かれているが、検証コマンドや署名方式の名前はない。この分析はそのセクションを読んでおらず、このリリースに対するセキュリティ上の評価はどのセクションにもない。"
- `/claims/17/basis_i18n/en`: add
  - new: "The CHANGELOG states only the hook behavior. It does not call the fix a security change or describe who the approver is, so the recommendation to check is a reasoned consideration, not a source statement."
- `/claims/17/basis_i18n/ja`: add
  - new: "CHANGELOG はフックの動作のみを述べている。この修正をセキュリティ変更と呼んでおらず、承認者が誰かも説明していないため、確認の推奨は推論に基づく検討事項であり、ソースの記述ではない。"
- `/claims/18/text/en`: change
  - old: "The details of the earlier 2.7.x releases, including 2.7.1 and 2.7.2, are not in this bundle, which holds only the 2.8.0 section, so they are not determined here."
  - new: "The details of the earlier 2.7.x releases, including 2.7.1 and 2.7.2, are not described here. Only the 2.8.0 section of the pinned CHANGELOG was analyzed (the file also holds the 2.7.2, 2.7.1 and 2.7.0 sections, which were not analyzed), so they are not determined."
- `/claims/18/text/ja`: change
  - old: "2.7.1 や 2.7.2 を含む以前の 2.7.x系リリースの個別の変更内容は、2.8.0 のセクションしか含まないこのバンドルには入っておらず、ここでは判断しない。"
  - new: "2.7.1 や 2.7.2 を含む以前の 2.7.x系リリースの個別の変更内容は、ここでは記述しない。分析したのは固定した CHANGELOG の 2.8.0 のセクションだけで(このファイルには 2.7.2、2.7.1、2.7.0 のセクションもあるが、分析していない)、ここでは判断しない。"
- `/claims/4/basis_i18n/en`: add
  - new: "The CHANGELOG lines name no AWS service. They state that the only breaking item for CI and scripts is the new version and asset name. Whether a given AWS pipeline pins either is not stated, so this is a reasoned consideration and not a source statement."
- `/claims/4/basis_i18n/ja`: add
  - new: "CHANGELOG の行は AWS サービスを挙げていない。CI とスクリプトにとって唯一の破壊的項目は、新しいバージョン名とアセット名であると述べている。特定の AWS パイプラインがそのどちらかを固定しているかは書かれていないため、これはソースの記述ではなく、推論に基づく検討事項である。"
- `/claims/5/basis_i18n/en`: add
  - new: "The CHANGELOG states that runtime behavior is unchanged from 2.7.2 and that 2.7.2 records need no migration, so the move is a version alignment. It describes no usage scenarios, and team preferences are not in the source."
- `/claims/5/basis_i18n/ja`: add
  - new: "CHANGELOG は、ランタイムの動作は 2.7.2 から変わらず、2.7.2 の記録に移行は不要であると述べている。そのため、この移行はバージョンを揃えるものである。使用シナリオは説明されておらず、チームの好みはソースにない。"
- `/claims/9/text/en`: change
  - old: "If you upgrade from a release earlier than 2.7.2, read and apply the **Upgrade**, **Breaking** and migration notes of every intervening release (condition in applicability-2)."
  - new: "If you upgrade from a release earlier than 2.7.2, read and apply the **Upgrade**, **Breaking** and migration notes of every intervening release (the condition is in the \"Who this applies to\" section)."
- `/claims/9/text/ja`: change
  - old: "2.7.2 より前のリリースから上げる場合は、途中の各リリースの**Upgrade**、**Breaking**、移行の注記を読み、すべて適用する(条件はapplicability-2)。"
  - new: "2.7.2 より前のリリースから上げる場合は、途中の各リリースの**Upgrade**、**Breaking**、移行の注記を読み、すべて適用する(条件は「対象となる人」の項にある)。"
- `/review_status`: change
  - old: "APPROVED"
  - new: "REVIEW_REQUIRED"
- `/source_metadata/analysis/quick_summary/1/action_needed`: change
  - old: "RECOMMENDED"
  - new: "REQUIRED"
- `/source_metadata/analysis/quick_summary/2/action_needed`: change
  - old: "REQUIRED"
  - new: "RECOMMENDED"
- `/source_metadata/analysis/quick_summary/6/text/en`: change
  - old: "The concrete provenance and verification steps are not described in the CHANGELOG and cannot be determined here."
  - new: "The 2.8.0 section does not describe the concrete provenance and verification steps. The 2.7.2 section of the same pinned CHANGELOG (lines 13 to 20) does: tag binding, rejection of a tag that does not match `AIDLC_VERSION`, and attestation verification with the optional GitHub CLI. This analysis did
- `/source_metadata/analysis/quick_summary/6/text/ja`: change
  - old: "来歴と検証の具体的な手順はCHANGELOGに記載がなく、ここでは判断できない。"
  - new: "2.8.0 のセクションには、来歴と検証の具体的な手順の記載がない。同じ固定 CHANGELOG の 2.7.2 のセクション(13〜20 行目)には、タグへの結び付け、`AIDLC_VERSION` と一致しないタグの拒否、任意の GitHub CLI によるアテステーション検証が書かれている。この分析はそのセクションを読んでいない。"
- `/source_metadata/phase1_1_revision/base_record_review_digest`: add
  - new: "8985de878105e006c090ee7f77db177f81bd844718b7ec90027f55f8951d8e32"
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
  - new: "independent-review-round-6"
- `/source_metadata/phase1_1_revision/review_status`: add
  - new: "REVIEW_REQUIRED"
- `/source_metadata/phase1_1_revision/revision`: add
  - new: "phase-1.1/WP9"
- `/source_metadata/phase1_1_revision/round1_fixes/0`: add
  - new: "EN O-L6"
- `/source_metadata/phase1_1_revision/round1_fixes/1`: add
  - new: "EN O-L1 title"
- `/source_metadata/phase1_1_revision/round3_fixes/0`: add
  - new: "R3 EN C1"
- `/source_metadata/phase1_1_revision/round4_fixes/0`: add
  - new: "R4 EN S-7"
- `/source_metadata/phase1_1_revision/round5_fixes/0`: add
  - new: "R5 EN C2"
- `/source_metadata/phase1_1_revision/round5_fixes/1`: add
  - new: "R5 EN C7"
- `/title/en`: change
  - old: "AI-DLC v2.8.0: Main technical changes"
  - new: "AI-DLC v2.8.0: New minor baseline consolidating 2.7.x"
- `/title/ja`: change
  - old: "AI-DLC v2.8.0: 主な技術的変更"
  - new: "AI-DLC v2.8.0: 2.7.x をまとめた新しいマイナーのベースライン"
