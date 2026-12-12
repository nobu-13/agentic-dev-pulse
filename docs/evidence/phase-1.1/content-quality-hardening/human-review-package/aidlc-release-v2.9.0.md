# aidlc-release-v2.9.0 (REVIEW_REQUIRED)

Old record hash: `33ea98d7a9a59036146d67c7a5c6af6ea953ec0c06ae302dbd9aba1b3a70e698`
New record hash: `4a7aa86c564a3be7500db7dc62998c051e079e4103e7e125fb2cd6a02840bf0b`
Old approved review digest: `bacc26cf4dfec7dbe92544aceb12ba6874523c0836359d279b3d74cb812233ef`
New review digest: `4a7aa86c564a3be7500db7dc62998c051e079e4103e7e125fb2cd6a02840bf0b`

Classification: renderer_fix, common_content, language_field_fix, claim_fix

## Change reason

- Renderer and UI fixes (WP5 marked English fallback, WP6 reader view and approval wording, WP7 UI hardening) apply to every article through the site code. They change no record. The rendered page text changes, so a reader must approve them as a template change.
- Shared content (glossary packages/aidlc/glossary.json, analysis note wording, package pages) is fixed once, not per article. The English-only analysis note is shown with a marked English fallback (WP5) until a Japanese note is approved.
- 5 claim(s) had an English-only `basis`; the candidate adds basis_i18n {en: same text, ja: machine-drafted translation of that text}.
- 1 claim(s) declared DIRECT_IMPACT but the claim text does not support it (WP4 consistency rule: a service name alone is not DIRECT). The candidate sets aws_impact_class to the heuristic suggestion. A reader must confirm it.

Finding IDs: RC-JA-ENGLISH, RC-STATUS-LINE, RC-AWS-BADGE

## Approval needed

- Template and renderer changes alter reader-visible content: human approval is required before they are released.
- Human review of 5 machine-drafted Japanese basis translation(s) (not verified).
- Human semantic review of 1 AWS impact class change(s) (heuristic, not verified).
- A new Approval Manifest entry and registry entry are needed before any publication. None is created here.

## Diff (24 field changes; full list in candidates/aidlc-release-v2.9.0/diff.json)

- `/approval/approval_ref`: remove (approval and publication management metadata)
- `/approval/approved_at`: remove (approval and publication management metadata)
- `/approval/approved_by`: remove (approval and publication management metadata)
- `/claims/15/aws_impact_class`: add
  - new: "PRODUCT_AWS_DEPENDENCY"
- `/claims/16/basis_i18n/en`: add
  - new: "The CHANGELOG says new Classic intents run 18 stages through Build and Test and that the `workshop` scope is needed for the earlier graph with CI Pipeline and Operation stages. Whether a given AWS team depends on those stages is an assumption about its setup."
- `/claims/16/basis_i18n/ja`: add
  - new: "CHANGELOG は、新しい Classic の intent は Build and Test までの 18 ステージを実行し、CI Pipeline と Operation のステージを含む以前のグラフには `workshop` スコープが必要だと述べている。特定の AWS チームがそれらのステージに依存しているかどうかは、そのチームの環境についての仮定である。"
- `/claims/17/basis_i18n/en`: add
  - new: "The CHANGELOG says the route is removed and unknown flags now fail. It does not say whether any AWS automation calls them."
- `/claims/17/basis_i18n/ja`: add
  - new: "CHANGELOG は、そのルートが削除され、未知のフラグは失敗するようになったと述べている。AWS の自動化がそれらを呼び出しているかどうかは書かれていない。"
- `/claims/18/basis_i18n/en`: add
  - new: "Derived from the stated behavior of mapping a commit or range to reviewed Units and recording commit pointers in the audit trail."
- `/claims/18/basis_i18n/ja`: add
  - new: "コミットや範囲をレビュー済みの Unit に対応付け、監査証跡にコミットポインターを記録するという記述から導いたものである。"
- `/claims/19/basis_i18n/en`: add
  - new: "Derived from the statement that archiving retires an unfinished intent without deleting its record or audit trail."
- `/claims/19/basis_i18n/ja`: add
  - new: "アーカイブが、記録や監査証跡を削除せずに未完了の intent を退役させるという記述から導いたものである。"
- `/claims/20/basis_i18n/en`: add
  - new: "Derived from the description of a bounded read-only wait for collaborators, artifacts or reviews."
- `/claims/20/basis_i18n/ja`: add
  - new: "共同作業者、アーティファクト、レビューを対象とした、範囲を限定した読み取り専用の待機についての説明から導いたものである。"
- `/review_status`: change
  - old: "APPROVED"
  - new: "REVIEW_REQUIRED"
- `/source_metadata/phase1_1_revision/base_record_review_digest`: add
  - new: "33ea98d7a9a59036146d67c7a5c6af6ea953ec0c06ae302dbd9aba1b3a70e698"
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
- `/source_metadata/phase1_1_revision/reanalysis_run`: add
  - new: false
- `/source_metadata/phase1_1_revision/review_status`: add
  - new: "REVIEW_REQUIRED"
- `/source_metadata/phase1_1_revision/revision`: add
  - new: "phase-1.1/WP9"
