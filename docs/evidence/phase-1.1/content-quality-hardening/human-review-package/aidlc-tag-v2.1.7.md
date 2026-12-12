# aidlc-tag-v2.1.7 (REVIEW_REQUIRED)

Old record hash: `74b68f1e6d0ad26f0a14c594003e7d1a9835439ff4d56b48d2d131e241b3cf84`
New record hash: `3027f24ffb5477a47da3c63ab0d80756e517acec973db079eaeb98e0afa673a0`
Old approved review digest: `dd99eebd406c0669fd3e9b907a217dd9678fa6a69d72bbf276b9f927149cb72d`
New review digest: `3027f24ffb5477a47da3c63ab0d80756e517acec973db079eaeb98e0afa673a0`

Classification: renderer_fix, common_content, language_field_fix, title_fix

## Change reason

- Renderer and UI fixes (WP5 marked English fallback, WP6 reader view and approval wording, WP7 UI hardening) apply to every article through the site code. They change no record. The rendered page text changes, so a reader must approve them as a template change.
- Shared content (glossary packages/aidlc/glossary.json, analysis note wording, package pages) is fixed once, not per article. The English-only analysis note is shown with a marked English fallback (WP5) until a Japanese note is approved.
- 8 claim(s) had an English-only `basis`; the candidate adds basis_i18n {en: same text, ja: machine-drafted translation of that text}.
- Round 1 independent review (EN O-L1): the generic title 'Main technical changes' is replaced by the main change, restated from the first Quick Summary item or summary of this record. Machine drafted, not verified.

Finding IDs: RC-JA-ENGLISH, RC-STATUS-LINE, R1-TITLE

## Approval needed

- Template and renderer changes alter reader-visible content: human approval is required before they are released.
- Human review of 8 machine-drafted Japanese basis translation(s) (not verified).
- Human review of the round 1 title and text fixes (machine drafted, EN and JA, not verified).
- A new Approval Manifest entry and registry entry are needed before any publication. None is created here.

## Diff (36 field changes; full list in candidates/aidlc-tag-v2.1.7/diff.json)

- `/approval/approval_ref`: remove (approval and publication management metadata)
- `/approval/approved_at`: remove (approval and publication management metadata)
- `/approval/approved_by`: remove (approval and publication management metadata)
- `/claims/11/basis_i18n/en`: add
  - new: "Derived from the statement that the advisory edge set is pinned in the test suite; the CHANGELOG does not describe how the set is updated."
- `/claims/11/basis_i18n/ja`: add
  - new: "advisory edge の集合がテストスイートで固定されているという記述から導いたものである。CHANGELOG は、その集合がどう更新されるかを説明していない。"
- `/claims/12/basis_i18n/en`: add
  - new: "Follows from the scope gaining the stage; the CHANGELOG does not give a verification procedure."
- `/claims/12/basis_i18n/ja`: add
  - new: "スコープにそのステージが加わったことから導かれる。CHANGELOG は確認手順を示していない。"
- `/claims/13/basis_i18n/en`: add
  - new: "Action derived from the meanings the CHANGELOG gives for the two `expected` values; it does not prescribe an investigation step."
- `/claims/13/basis_i18n/ja`: add
  - new: "CHANGELOG が 2 つの `expected` 値に与えている意味から導いた対応である。調査の手順は定めていない。"
- `/claims/14/basis_i18n/en`: add
  - new: "Inferred from the narrowed meaning of `consumes`; the CHANGELOG does not say whether external tooling exists."
- `/claims/14/basis_i18n/ja`: add
  - new: "`consumes` の意味が狭くなったことから推論したものである。外部のツールが存在するかどうかは、CHANGELOG に書かれていない。"
- `/claims/20/basis_i18n/en`: add
  - new: "Inferred from the narrowed meaning of `consumes` (see specific-changes-1); the CHANGELOG does not mention external parsers."
- `/claims/20/basis_i18n/ja`: add
  - new: "`consumes` の意味が狭くなったこと(specific-changes-1 を参照)から推論したものである。CHANGELOG は外部パーサーに言及していない。"
- `/claims/21/basis_i18n/en`: add
  - new: "Inferred from the removal of false audit rows; the CHANGELOG does not describe downstream consumers of those rows."
- `/claims/21/basis_i18n/ja`: add
  - new: "誤った監査行が削除されたことから推論したものである。CHANGELOG は、それらの行の下流の利用側を説明していない。"
- `/claims/6/basis_i18n/en`: add
  - new: "The CHANGELOG names these stages and the fallback to existing workspace configuration but contains no AWS term. The AWS link is a reasoned application of the confirmed change, not a statement of the source."
- `/claims/6/basis_i18n/ja`: add
  - new: "CHANGELOG はこれらのステージと、既存のワークスペース設定へのフォールバックを挙げているが、AWS に関する語は含まない。AWS との結び付きは、確認された変更を推論で当てはめたものであり、ソースの記述ではない。"
- `/claims/8/basis_i18n/en`: add
  - new: "Combines the stated security-patch scope change (auditable statement for a CVE response) and the sensor fix; the use case is a reasoned restatement, not a source statement."
- `/claims/8/basis_i18n/ja`: add
  - new: "述べられているセキュリティパッチのスコープ変更(CVE 対応のための監査可能な記述)と、センサーの修正を組み合わせたものである。ユースケースは推論に基づく言い換えであり、ソースの記述ではない。"
- `/review_status`: change
  - old: "APPROVED"
  - new: "REVIEW_REQUIRED"
- `/source_metadata/phase1_1_revision/base_record_review_digest`: add
  - new: "74b68f1e6d0ad26f0a14c594003e7d1a9835439ff4d56b48d2d131e241b3cf84"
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
  - new: "independent-review-round-1"
- `/source_metadata/phase1_1_revision/review_status`: add
  - new: "REVIEW_REQUIRED"
- `/source_metadata/phase1_1_revision/revision`: add
  - new: "phase-1.1/WP9"
- `/source_metadata/phase1_1_revision/round1_fixes/0`: add
  - new: "EN O-L1 title"
- `/title/en`: change
  - old: "AI-DLC v2.1.7: Main technical changes"
  - new: "AI-DLC v2.1.7: run-stage directive separates existing and missing inputs"
- `/title/ja`: change
  - old: "AI-DLC v2.1.7: 主な技術的変更"
  - new: "AI-DLC v2.1.7: run-stage ディレクティブが存在する入力と欠落した入力を分ける"
