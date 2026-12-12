# aidlc-tag-v2.1.1 (REVIEW_REQUIRED)

Old record hash: `c8726fd220999bc0d3650ba05db15f7fa3d57e4bc72d96f8bb37abbb2b652802`
New record hash: `89d9171efcaf848ada6ab3c75365ddce4f0bf614f796b0c133f8d85f73f2ff82`
Old approved review digest: `1c74c4a14ea979b981bac23053dbde300cca28186e55101c72ae83dc0bf6ff66`
New review digest: `89d9171efcaf848ada6ab3c75365ddce4f0bf614f796b0c133f8d85f73f2ff82`

Classification: renderer_fix, common_content, language_field_fix, title_fix, text_fix

## Change reason

- Renderer and UI fixes (WP5 marked English fallback, WP6 reader view and approval wording, WP7 UI hardening) apply to every article through the site code. They change no record. The rendered page text changes, so a reader must approve them as a template change.
- Shared content (glossary packages/aidlc/glossary.json, analysis note wording, package pages) is fixed once, not per article. The English-only analysis note is shown with a marked English fallback (WP5) until a Japanese note is approved.
- 3 claim(s) had an English-only `basis`; the candidate adds basis_i18n {en: same text, ja: machine-drafted translation of that text}.
- Round 1 independent review (EN O-L1): the generic title 'Main technical changes' is replaced by the main change, restated from the first Quick Summary item or summary of this record. Machine drafted, not verified.
- Round 2 independent review text fixes (R2 JA F-M5): literal sentence replacements (and, for the v2.12.0 `intent delete` key point, a changed action label) that add nothing the record's own claims do not already state. Machine drafted, not verified.
- Round 3 independent review text fixes (R3 EN C8, R3 JA S-L4, R3 JA S-M1): literal sentence replacements, wording and spelling fixes, one changed action label (v2.1.6 Kiro hook) and one added UNKNOWN claim (v2.11.1) that add nothing the record's own claims do not already state. Machine drafted, not verified.

Finding IDs: RC-JA-ENGLISH, RC-STATUS-LINE, R1-TITLE, R2-JA-F-M5, R3-EN-C8, R3-JA-S-L4, R3-JA-S-M1

## Approval needed

- Template and renderer changes alter reader-visible content: human approval is required before they are released.
- Human review of 3 machine-drafted Japanese basis translation(s) (not verified).
- Human review of the round 1, 2, 3, 4, 5 and 6 title and text fixes (machine drafted, EN and JA, not verified).
- A new Approval Manifest entry and registry entry are needed before any publication. None is created here.

## Diff (43 field changes; full list in candidates/aidlc-tag-v2.1.1/diff.json)

- `/approval/approval_ref`: remove (approval and publication management metadata)
- `/approval/approved_at`: remove (approval and publication management metadata)
- `/approval/approved_by`: remove (approval and publication management metadata)
- `/claims/0/text/en`: change
  - old: "Per the CHANGELOG, the runtime resolves stages only from the compiled stage-graph.json. A stage .md placed under aidlc-common/stages/<phase>/ without a recompile was therefore silently never executed, and aidlc-graph compile rejected it until a {slug, number, name} row was added to the JSON by hand
  - new: "According to the CHANGELOG, the runtime resolves stages only from the compiled stage-graph.json. A stage .md placed under aidlc-common/stages/<phase>/ without a recompile was therefore silently never executed, and aidlc-graph compile rejected it until a {slug, number, name} row was added to the JSO
- `/claims/1/text/en`: change
  - old: "Per the CHANGELOG, aidlc-graph.ts compile now auto-seeds a stage .md that has no stage-graph.json row, instead of failing with \"Pre-seed new rows\". The number is the next free index in the stage's phase and the name defaults to the title-cased slug. Both are pinned into the regenerated JSON, whic
  - new: "According to the CHANGELOG, aidlc-graph.ts compile now auto-seeds a stage .md that has no stage-graph.json row, instead of failing with \"Pre-seed new rows\". The number is the next free index in the stage's phase and the name defaults to the title-cased slug. Both are pinned into the regenerated J
- `/claims/10/basis_i18n/en`: add
  - new: "The CHANGELOG says the number and name of a seeded stage are assigned automatically. Reviewing the regenerated JSON afterwards is a reasonable precaution that the CHANGELOG does not state."
- `/claims/10/basis_i18n/ja`: add
  - new: "CHANGELOG は、シードされたステージの番号と名前は自動で割り当てられると述べている。その後に再生成された JSON を確認するのは妥当な予防措置だが、CHANGELOG には書かれていない。"
- `/claims/11/basis_i18n/en`: add
  - new: "Deduced from the stated unchanged exit code: a check that looks only at the doctor exit code cannot see an advisory row. The CHANGELOG does not mention CI use."
- `/claims/11/basis_i18n/ja`: add
  - new: "終了コードが変わらないという記述から導いたものである。doctor の終了コードだけを見るチェックは、advisory の行を検出できない。CHANGELOG は CI での使用に言及していない。"
- `/claims/12/text/ja`: change
  - old: "aidlc-common/stages/<phase>/ に独自のステージ .md を追加するプロジェクトが対象である。すでに進行中のワークフローは新しいステージを取り込まない。ディスク上のステージがすべてコンパイル済みグラフに含まれている場合、doctor の行も セッション開始の NOTE も報告する対象がない。"
  - new: "aidlc-common/stages/<phase>/ に独自のステージ .md を追加するプロジェクトが対象である。すでに進行中のワークフローは新しいステージを取り込まない。ディスク上のステージがすべてコンパイル済みグラフに含まれている場合、doctor の行もセッション開始の NOTE も報告する対象がない。"
- `/claims/2/text/en`: change
  - old: "Per the CHANGELOG, /aidlc --doctor gains an advisory \"Uncompiled stage files\" row. It names stage files on disk that are missing from the compiled graph and gives the aidlc-graph.ts compile command that would include them. It does not change the exit code."
  - new: "According to the CHANGELOG, /aidlc --doctor gains an advisory \"Uncompiled stage files\" row. It names stage files on disk that are missing from the compiled graph and gives the aidlc-graph.ts compile command that would include them. It does not change the exit code."
- `/claims/3/text/en`: change
  - old: "Per the CHANGELOG, session start now emits a non-blocking NOTE when a workflow is active and uncompiled stage files exist on disk. An in-flight workflow keeps its original stage set."
  - new: "According to the CHANGELOG, session start now emits a non-blocking NOTE when a workflow is active and uncompiled stage files exist on disk. An in-flight workflow keeps its original stage set."
- `/claims/5/basis_i18n/en`: add
  - new: "Reasoned from the described fix for custom stages. The example of an internal approval or verification step is an illustration, not stated in the CHANGELOG, and nothing was executed."
- `/claims/5/basis_i18n/ja`: add
  - new: "カスタムステージに対する修正の説明から推論したものである。内部の承認や検証ステップという例は説明のための例示であり、CHANGELOG には書かれておらず、何も実行していない。"
- `/claims/6/text/ja`: change
  - old: "更新するときは、プロジェクト内の dist/<harness>/ シェルを再コピーする(CHANGELOG の Upgrade 指示)。"
  - new: "更新するときは、プロジェクト内の dist/<harness>/ のハーネスファイル一式を再コピーする(CHANGELOG の Upgrade 指示)。"
- `/review_status`: change
  - old: "APPROVED"
  - new: "REVIEW_REQUIRED"
- `/source_metadata/analysis/quick_summary/0/text/en`: change
  - old: "Custom stages dropped in without a recompile were silently never run. Compile now auto-seeds a stage that has no stage-graph.json row."
  - new: "Custom stages dropped in without a recompile were silently never run. The compile step now adds a stage automatically when its file has no row in stage-graph.json (the list of stages the runtime runs)."
- `/source_metadata/analysis/quick_summary/0/text/ja`: change
  - old: "再コンパイルなしで置いたカスタムステージは無言で実行されなかった。compile は stage-graph.json に行のないステージを自動採番するようになった。"
  - new: "再コンパイルなしで置いたカスタムステージは無言で実行されなかった。compile(ステージ一覧を作り直す手順)は、stage-graph.json(実行時が参照するステージの一覧)に行のないステージを、自動で追加するようになった。"
- `/source_metadata/analysis/quick_summary/1/text/en`: change
  - old: "Doctor and session start now warn about uncompiled stage files. Neither blocks, the doctor exit code is unchanged, and compile stays manual."
  - new: "Doctor and session start now warn about stage files that are missing from the compiled stage list. Neither blocks, the doctor exit code is unchanged, and compile stays manual."
- `/source_metadata/analysis/quick_summary/1/text/ja`: change
  - old: "doctor とセッション開始が未コンパイルのステージファイルを警告するようになった。どちらもブロックせず、doctor の終了コードは変わらず、compile は手動のままである。"
  - new: "doctor とセッション開始が、コンパイル済みのステージ一覧にないステージファイルを警告するようになった。どちらもブロックせず、doctor の終了コードは変わらず、compile は手動のままである。"
- `/source_metadata/analysis/quick_summary/2/text/ja`: change
  - old: "破壊的変更はない。更新は dist/<harness>/ シェルの再コピーで行う。すでに実行中のワークフローは新しいステージを取り込まない。"
  - new: "破壊的変更はない。更新は dist/<harness>/ のハーネスファイル一式の再コピーで行う。すでに実行中のワークフローは新しいステージを取り込まない。"
- `/source_metadata/phase1_1_revision/base_record_review_digest`: add
  - new: "c8726fd220999bc0d3650ba05db15f7fa3d57e4bc72d96f8bb37abbb2b652802"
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
  - new: "EN O-L1 title"
- `/source_metadata/phase1_1_revision/round2_fixes/0`: add
  - new: "R2 JA F-M5"
- `/source_metadata/phase1_1_revision/round3_fixes/0`: add
  - new: "R3 EN C8"
- `/source_metadata/phase1_1_revision/round3_fixes/1`: add
  - new: "R3 JA S-L4"
- `/source_metadata/phase1_1_revision/round3_fixes/2`: add
  - new: "R3 JA S-M1"
- `/summary/en`: change
  - old: "v2.1.1 (a tag with no GitHub Release) fixes custom stages that were silently skipped when added without a recompile (issue #364). Per the CHANGELOG, compile now auto-seeds a new stage, and /aidlc --doctor and session start warn about stage files missing from the compiled graph. It states no breakin
  - new: "v2.1.1 (a tag with no GitHub Release) fixes custom stages that were silently skipped when added without a recompile (issue #364). According to the CHANGELOG, the compile step (which rebuilds the stage list) now adds a new stage automatically, and /aidlc --doctor and session start warn about stage f
- `/summary/ja`: change
  - old: "v2.1.1(GitHub Release のないタグ)は、再コンパイルせずに追加したカスタムステージが無言で実行されない問題(issue #364)を修正する。CHANGELOG によれば、compile が新規ステージを自動採番し、/aidlc --doctor とセッション開始がコンパイル済みグラフにないステージファイルを警告する。破壊的変更はないとされ、更新手順は dist/<harness>/ シェルの再コピーである。"
  - new: "v2.1.1(GitHub Release のないタグ)は、再コンパイルせずに追加したカスタムステージが無言で実行されない問題(issue #364)を修正する。CHANGELOG によれば、compile(ステージ一覧を作り直す手順)が新規ステージを自動で追加し、/aidlc --doctor とセッション開始がコンパイル済みグラフにないステージファイルを警告する。破壊的変更はないとされ、更新手順は dist/<harness>/ のハーネスファイル一式の再コピーである。"
- `/title/en`: change
  - old: "AI-DLC v2.1.1: Main technical changes"
  - new: "AI-DLC v2.1.1: Custom stages no longer silently skipped"
- `/title/ja`: change
  - old: "AI-DLC v2.1.1: 主な技術的変更"
  - new: "AI-DLC v2.1.1: カスタムステージが無言でスキップされなくなった"
