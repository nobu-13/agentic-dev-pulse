# aidlc-release-v2.11.0 (REVIEW_REQUIRED)

Old record hash: `e12f4fd5bde41e5df32e95f59abf16f22969c4565a50f0ec4afe029e3e5e0743`
New record hash: `8c28d48723fd15f076dbe5e569f8dfb826e1a12cc45b1ca4061641fe11263936`
Old approved review digest: `a687257fc7a9458911c7133ebdb307b483b4311a816f24e97f249e98f6c6a4c8`
New review digest: `8c28d48723fd15f076dbe5e569f8dfb826e1a12cc45b1ca4061641fe11263936`

Classification: renderer_fix, common_content, language_field_fix

## Change reason

- Renderer and UI fixes (WP5 marked English fallback, WP6 reader view and approval wording, WP7 UI hardening) apply to every article through the site code. They change no record. The rendered page text changes, so a reader must approve them as a template change.
- Shared content (glossary packages/aidlc/glossary.json, analysis note wording, package pages) is fixed once, not per article. The English-only analysis note is shown with a marked English fallback (WP5) until a Japanese note is approved.
- 10 claim(s) had an English-only `basis`; the candidate adds basis_i18n {en: same text, ja: machine-drafted translation of that text}.

Finding IDs: RC-JA-ENGLISH, RC-STATUS-LINE

## Approval needed

- Template and renderer changes alter reader-visible content: human approval is required before they are released.
- Human review of 10 machine-drafted Japanese basis translation(s) (not verified).
- A new Approval Manifest entry and registry entry are needed before any publication. None is created here.

## Diff (32 field changes; full list in candidates/aidlc-release-v2.11.0/diff.json)

- `/approval/approval_ref`: remove (approval and publication management metadata)
- `/approval/approved_at`: remove (approval and publication management metadata)
- `/approval/approved_by`: remove (approval and publication management metadata)
- `/claims/18/basis_i18n/en`: add
  - new: "The CHANGELOG states that infra was strict and the default is now off, and that a team memory with Mode: strict wins. Linking the infra scope to AWS infrastructure work is an assumption."
- `/claims/18/basis_i18n/ja`: add
  - new: "CHANGELOG は、infra が strict だったがデフォルトが off になったこと、Mode: strict を持つチームメモリが優先されることを述べている。infra スコープを AWS インフラ作業に結び付けるのは仮定である。"
- `/claims/19/basis_i18n/en`: add
  - new: "The CHANGELOG states the minimum Kiro versions for the kiro-ide install. That a team uses Kiro for AWS development is an assumption."
- `/claims/19/basis_i18n/ja`: add
  - new: "CHANGELOG は kiro-ide のインストールに必要な Kiro の最小バージョンを述べている。チームが AWS 開発に Kiro を使っているというのは仮定である。"
- `/claims/20/basis_i18n/en`: add
  - new: "The CHANGELOG marks these three changes as breaking for scripts. Whether any AWS pipeline calls these commands is not stated and is assumed here."
- `/claims/20/basis_i18n/ja`: add
  - new: "CHANGELOG は、これら 3 つの変更をスクリプトにとって破壊的変更としている。AWS パイプラインがこれらのコマンドを呼び出しているかどうかは書かれておらず、ここでは仮定している。"
- `/claims/22/basis_i18n/en`: add
  - new: "The CHANGELOG states the resume, answer-from-any-chat and finished-Unit behaviors. Which teams benefit most is a consideration and not a statement of the source."
- `/claims/22/basis_i18n/ja`: add
  - new: "CHANGELOG は、再開、任意のチャットからの回答、完了した Unit の動作を述べている。どのチームが最も恩恵を受けるかは検討事項であり、ソースの記述ではない。"
- `/claims/34/basis_i18n/en`: add
  - new: "The CHANGELOG states the retirement, the failure and the pointer to next. Changing scripts before updating is the integration agent's recommendation, and which scripts use the call is not stated."
- `/claims/34/basis_i18n/ja`: add
  - new: "CHANGELOG は廃止、失敗、next への案内を述べている。更新前にスクリプトを変更することは統合エージェントの推奨であり、どのスクリプトがその呼び出しを使っているかは書かれていない。"
- `/claims/35/basis_i18n/en`: add
  - new: "The CHANGELOG states that composed plans write no scope file and that the save command writes one. Which scripts depend on the old behavior is not stated."
- `/claims/35/basis_i18n/ja`: add
  - new: "CHANGELOG は、composed プランがスコープファイルを書かず、save コマンドが書くと述べている。どのスクリプトが古い動作に依存しているかは書かれていない。"
- `/claims/36/basis_i18n/en`: add
  - new: "The CHANGELOG states that a non-interactive run stops unless it passes -Yes and that the variable is no longer read. Which automation is affected is not stated."
- `/claims/36/basis_i18n/ja`: add
  - new: "CHANGELOG は、非対話実行は -Yes を渡さない限り停止し、その変数はもう読まれないと述べている。どの自動化が影響を受けるかは書かれていない。"
- `/claims/37/basis_i18n/en`: add
  - new: "The CHANGELOG states the version string the command reports. Using it as an update check is a consideration and not a statement of the source."
- `/claims/37/basis_i18n/ja`: add
  - new: "CHANGELOG はコマンドが報告するバージョン文字列を述べている。これを更新確認に使うことは検討事項であり、ソースの記述ではない。"
- `/claims/38/basis_i18n/en`: add
  - new: "The CHANGELOG says a team memory holding Mode: strict still wins over the new default. Using it as a way to keep the earlier behavior is a reading of that statement, not a documented procedure."
- `/claims/38/basis_i18n/ja`: add
  - new: "CHANGELOG は、Mode: strict を持つチームメモリが新しいデフォルトより優先されると述べている。これを以前の動作を保つ方法として使うのは、その記述の解釈であり、文書化された手順ではない。"
- `/claims/52/basis_i18n/en`: add
  - new: "Inferred from the stated change of default from strict to off and from the statement that a team memory with Mode: strict still wins. The CHANGELOG does not say what Guard Policy off skips in practice."
- `/claims/52/basis_i18n/ja`: add
  - new: "strict から off へのデフォルト変更と、Mode: strict を持つチームメモリが引き続き優先されるという記述から推測したものである。Guard Policy off が実際に何を省略するかは CHANGELOG に書かれていない。"
- `/review_status`: change
  - old: "APPROVED"
  - new: "REVIEW_REQUIRED"
- `/source_metadata/phase1_1_revision/base_record_review_digest`: add
  - new: "e12f4fd5bde41e5df32e95f59abf16f22969c4565a50f0ec4afe029e3e5e0743"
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
