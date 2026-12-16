# aidlc-tag-v2.1.7 (REVIEW_REQUIRED)

Old record hash: `74b68f1e6d0ad26f0a14c594003e7d1a9835439ff4d56b48d2d131e241b3cf84`
New record hash: `fdf1840779937ce9eacbf1c308f8326cec554144c84299bcd42a1c6c9a734136`
Old approved review digest: `dd99eebd406c0669fd3e9b907a217dd9678fa6a69d72bbf276b9f927149cb72d`
New review digest: `fdf1840779937ce9eacbf1c308f8326cec554144c84299bcd42a1c6c9a734136`

Classification: renderer_fix, common_content, language_field_fix, title_fix, text_fix

## Change reason

- Renderer and UI fixes (WP5 marked English fallback, WP6 reader view and approval wording, WP7 UI hardening) apply to every article through the site code. They change no record. The rendered page text changes, so a reader must approve them as a template change.
- Shared content (glossary packages/aidlc/glossary.json, analysis note wording, package pages) is fixed once, not per article. The English-only analysis note is shown with a marked English fallback (WP5) until a Japanese note is approved.
- 8 claim(s) had an English-only `basis`; the candidate adds basis_i18n {en: same text, ja: machine-drafted translation of that text}.
- Round 1 independent review (EN O-L1): the generic title 'Main technical changes' is replaced by the main change, restated from the first Quick Summary item or summary of this record. Machine drafted, not verified.
- Round 2 independent review text fixes (R2 JA F-M5): literal sentence replacements (and, for the v2.12.0 `intent delete` key point, a changed action label) that add nothing the record's own claims do not already state. Machine drafted, not verified.
- FEAT-004 pass 2 text fixes from the adjudication of the audit findings (F4 JA-086): literal sentence replacements, one edited claim and added claims that restate the CHANGELOG text the record already cites or say what this analysis did not read (the 2.11.3 section of the same CHANGELOG for the v2.8.1 security note). Machine drafted, not verified.
- Round 5 independent review text fixes (R5 EN C7): literal sentence replacements, one regex (決定的 to 決定論的), one claim kind change (v1.0.1 FACT to INFERENCE), one changed action label (v2.6.18), added claims and one added key point (v2.11.0 Security, v2.7.0 UNKNOWN) that add nothing the record's own claims or the pinned CHANGELOG lines named in them do not already state. Machine drafted, not verified.
- Round 4 independent review text fixes (R4 JA C4): literal sentence replacements, spelling and term fixes, three changed action labels (v2.8.0 two items, v2.2.0 one item) and one added evidence reference (v2.7.0 security-considerations-1 gains r5, an existing reference of the same record) that add nothing the record's own claims or cited CHANGELOG lines do not already state. Machine drafted, not verified.
- Round 3 independent review text fixes (R3 JA S-M1): literal sentence replacements, wording and spelling fixes, one changed action label (v2.1.6 Kiro hook) and one added UNKNOWN claim (v2.11.1) that add nothing the record's own claims do not already state. Machine drafted, not verified.

Finding IDs: RC-JA-ENGLISH, RC-STATUS-LINE, R1-TITLE, F4-JA-086, R2-JA-F-M5, R3-JA-S-M1, R4-JA-C4, R5-EN-C7

## Approval needed

- Template and renderer changes alter reader-visible content: human approval is required before they are released.
- Human review of 8 machine-drafted Japanese basis translation(s) (not verified).
- Human review of the round 1, 2, 3, 4, 5 and 6 title and text fixes (machine drafted, EN and JA, not verified).
- A new Approval Manifest entry and registry entry are needed before any publication. None is created here.

## Diff (58 field changes; full list in candidates/aidlc-tag-v2.1.7/diff.json)

- `/approval/approval_ref`: remove (approval and publication management metadata)
- `/approval/approved_at`: remove (approval and publication management metadata)
- `/approval/approved_by`: remove (approval and publication management metadata)
- `/claims/0/text/ja`: change
  - old: "CHANGELOG によると、run-stage ディレクティブは宣言された入力をディスク上の存在で分ける。`consumes` には存在する入力だけを載せる。欠落している REQUIRED 入力は新しい任意フィールド `consumes_absent` に載り、各項目に `expected: true`(アクティブなスコープが生成ステージを省略しており、欠落は設計どおり)か `expected: false`(生成ステージは経路上にあるがファイルがない)が付く。コンダクターは、想定内の欠落にはステージ文書のフォールバックで進み、想定外のギャップはリカバリプロトコルで報告するよう指示される。
  - new: "CHANGELOG によると、run-stage ディレクティブは宣言された入力をディスク上の存在で分ける。`consumes` には存在する入力だけを載せる。欠落している REQUIRED 入力は新しい任意フィールド `consumes_absent` に載り、各項目に `expected: true`(アクティブなスコープが生成ステージを省略しており、欠落は設計どおり)か `expected: false`(生成ステージは経路上にあるがファイルがない)が付く。Conductor(コンダクター)は、想定内の欠落にはステージ文書のフォールバックで進み、想定外のギャップはリカバリプロトコルで報
- `/claims/10/text/ja`: change
  - old: "`consumes_absent` の `expected: true` の項目では、コンダクターはステージ文書のフォールバックで進むよう指示される。`expected: false` の項目は想定外のギャップであり、リカバリプロトコルで報告される。"
  - new: "`consumes_absent` の `expected: true` の項目では、Conductor(コンダクター)はステージ文書のフォールバックで進むよう指示される。`expected: false` の項目は想定外のギャップであり、リカバリプロトコルで報告される。"
- `/claims/11/basis_i18n/en`: add
  - new: "Derived from the statement that the advisory edge set is pinned in the test suite; the CHANGELOG does not describe how the set is updated."
- `/claims/11/basis_i18n/ja`: add
  - new: "advisory edge の集合がテストスイートで固定されているという記述から導いたものである。CHANGELOG は、その集合がどう更新されるかを説明していない。"
- `/claims/11/text/en`: change
  - old: "If you author or edit scopes, expect CI to fail when you add a new dangling required consume, and decide whether the pinned advisory edge set should be updated deliberately."
  - new: "If you author or edit scopes, expect CI to fail when you add a new required consume with no producer (a dangling consume), and decide whether the pinned advisory edge set should be updated deliberately."
- `/claims/11/text/ja`: change
  - old: "スコープを作成・編集する場合、新たに必須の consume を宙に浮かせると CI が失敗する前提で、固定された助言エッジ集合を意図的に更新するかどうかを判断するとよい。"
  - new: "スコープを作成・編集する場合、新たに必須の consume を生成元のないまま残すと CI が失敗する前提で、固定された助言エッジ集合を意図的に更新するかどうかを判断するとよい。"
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
- `/claims/20/basis`: change
  - old: "Inferred from the narrowed meaning of `consumes` (see specific-changes-1); the CHANGELOG does not mention external parsers."
  - new: "Inferred from the narrowed meaning of `consumes` (see the first item under \"Specific changes\"); the CHANGELOG does not mention external parsers."
- `/claims/20/basis_i18n/en`: add
  - new: "Inferred from the narrowed meaning of `consumes` (see the first item under \"Specific changes\"); the CHANGELOG does not mention external parsers."
- `/claims/20/basis_i18n/ja`: add
  - new: "`consumes` の意味が狭くなったこと(「具体的な変更」の 1 件目を参照)から推論したものである。CHANGELOG は外部パーサーに言及していない。"
- `/claims/21/basis_i18n/en`: add
  - new: "Inferred from the removal of false audit rows; the CHANGELOG does not describe downstream consumers of those rows."
- `/claims/21/basis_i18n/ja`: add
  - new: "誤った監査行が削除されたことから推論したものである。CHANGELOG は、それらの行の下流の利用側を説明していない。"
- `/claims/4/text/en`: change
  - old: "The CHANGELOG says the exact per-scope set of advisory edges (the deliberate producer-skipped shortcuts) is pinned in the test suite. A new dangling required consume therefore fails CI as a scope-authoring error and does not hide among the accepted advisories."
  - new: "The CHANGELOG says the exact per-scope set of advisory edges (the deliberate producer-skipped shortcuts) is pinned in the test suite. A new required consume with no producer (a dangling consume) therefore fails CI as a scope-authoring error and does not hide among the accepted advisories."
- `/claims/4/text/ja`: change
  - old: "CHANGELOG によると、スコープごとの助言エッジ(意図的な生成ステージ省略の近道)の正確な集合がテストスイートに固定された。そのため、新たに必須の consume が宙に浮くと、承認済みの助言に紛れず、スコープ作成上のエラーとして CI が失敗する。"
  - new: "CHANGELOG によると、スコープごとの助言エッジ(意図的な生成ステージ省略の近道)の正確な集合がテストスイートに固定された。そのため、新たに必須の consume が生成元のないまま残ると、承認済みの助言に紛れず、スコープ作成上のエラーとして CI が失敗する。"
- `/claims/6/basis_i18n/en`: add
  - new: "The CHANGELOG names these stages and the fallback to existing workspace configuration but contains no AWS term. The AWS link is a reasoned application of the confirmed change, not a statement of the source."
- `/claims/6/basis_i18n/ja`: add
  - new: "CHANGELOG はこれらのステージと、既存のワークスペース設定へのフォールバックを挙げているが、AWS に関する語は含まない。AWS との結び付きは、確認された変更を推論で当てはめたものであり、ソースの記述ではない。"
- `/claims/6/text/en`: change
  - old: "If you use AI-DLC for AWS infrastructure or delivery pipelines, infrastructure-design, ci-pipeline, deployment-pipeline and deployment-execution may now proceed in a lean scope without upstream artifacts by falling back to the workspace's existing configuration or similar sources. This may reduce p
  - new: "If you use AI-DLC for infrastructure or delivery pipelines (including AWS ones), infrastructure-design, ci-pipeline, deployment-pipeline and deployment-execution may now proceed in a lean scope without upstream artifacts by falling back to the workspace's existing configuration or similar sources.
- `/claims/6/text/ja`: change
  - old: "AWS 上のインフラや配信パイプラインを AI-DLC で進める場合、infrastructure-design、ci-pipeline、deployment-pipeline、deployment-execution は、上流成果物のない軽量スコープでも、ワークスペース既存の設定などへのフォールバックで進められる可能性がある。実行ごとの場当たり的な対応が減り、再現しやすくなる可能性がある。CHANGELOG に AWS 固有の記述はない。"
  - new: "インフラや配信パイプライン(AWS 向けを含む)を AI-DLC で進める場合、infrastructure-design、ci-pipeline、deployment-pipeline、deployment-execution は、上流成果物のない軽量スコープでも、ワークスペース既存の設定などへのフォールバックで進められる可能性がある。CHANGELOG に AWS 固有の記述はない。"
- `/claims/8/basis_i18n/en`: add
  - new: "Combines the stated security-patch scope change (auditable statement for a CVE response) and the sensor fix; the use case is a reasoned restatement, not a source statement."
- `/claims/8/basis_i18n/ja`: add
  - new: "述べられているセキュリティパッチのスコープ変更(CVE 対応のための監査可能な記述)と、センサーの修正を組み合わせたものである。ユースケースは推論に基づく言い換えであり、ソースの記述ではない。"
- `/claims/9/text/ja`: change
  - old: "CHANGELOG は更新手順として、`dist/<harness>/` シェルをプロジェクトへ再コピーすることを挙げている。"
  - new: "CHANGELOG は更新手順として、`dist/<harness>/` のハーネスファイル一式をプロジェクトへ再コピーすることを挙げている。"
- `/review_status`: change
  - old: "APPROVED"
  - new: "REVIEW_REQUIRED"
- `/source_metadata/analysis/quick_summary/0/text/en`: change
  - old: "The run-stage directive separates existing inputs from missing required ones. Expected absences proceed with the documented fallback and unexpected ones go to recovery."
  - new: "The run-stage directive now lists the inputs that exist under `consumes` and the missing required ones under a new field, `consumes_absent`. Expected absences proceed with the documented fallback and unexpected ones go to recovery."
- `/source_metadata/analysis/quick_summary/0/text/ja`: change
  - old: "run-stage ディレクティブは存在する入力と欠落した必須入力を分ける。想定内の欠落は文書化されたフォールバックで進み、想定外はリカバリへ回る。"
  - new: "run-stage ディレクティブは、存在する入力を `consumes` に、欠落した必須入力を新しい `consumes_absent` フィールドに分けて並べる。想定内の欠落は文書化されたフォールバックで進み、想定外はリカバリへ回る。"
- `/source_metadata/analysis/quick_summary/3/text/ja`: change
  - old: "記載されている更新手順は、`dist/<harness>/` シェルをプロジェクトへ再コピーすることである。"
  - new: "記載されている更新手順は、`dist/<harness>/` のハーネスファイル一式をプロジェクトへ再コピーすることである。"
- `/source_metadata/analysis/quick_summary/4/text/en`: change
  - old: "9 stage bodies now read inputs `(if exists)` with a named fallback, and recovery gains a branch for a skipped producer."
  - new: "9 stage instructions now read each input only if it exists (marked `(if exists)`) and name a fallback, and recovery gains a branch for a skipped producer."
- `/source_metadata/analysis/quick_summary/4/text/ja`: change
  - old: "9 つのステージ本文が入力を `(if exists)` と明示的なフォールバックで読み、リカバリには生成ステージが SKIP の場合の分岐が加わる。"
  - new: "9 つのステージ本文が、各入力を存在する場合にだけ(`(if exists)` と表記)読み、明示的なフォールバックを定め、リカバリには生成ステージが SKIP の場合の分岐が加わる。"
- `/source_metadata/phase1_1_revision/base_record_review_digest`: add
  - new: "74b68f1e6d0ad26f0a14c594003e7d1a9835439ff4d56b48d2d131e241b3cf84"
- `/source_metadata/phase1_1_revision/feat004_fixes/0`: add
  - new: "F4 JA-086"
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
  - new: "R3 JA S-M1"
- `/source_metadata/phase1_1_revision/round4_fixes/0`: add
  - new: "R4 JA C4"
- `/source_metadata/phase1_1_revision/round5_fixes/0`: add
  - new: "R5 EN C7"
- `/summary/en`: change
  - old: "v2.1.7 (tag only) closes dangling-consume gaps for lean (incremental) scopes that skip upstream producer stages. The CHANGELOG states that the run-stage directive now splits existing inputs (`consumes`) from missing required ones (`consumes_absent`), the upstream-coverage sensor checks only existin
  - new: "v2.1.7 (tag only) fixes a gap in lean (incremental) scopes that skip an earlier stage: later stages still expected the skipped stage's output as an input (the CHANGELOG calls this a dangling consume). The CHANGELOG states that the run-stage directive now splits existing inputs (`consumes`) from mis
- `/summary/ja`: change
  - old: "v2.1.7(タグのみ)は、上流の生成ステージを省略する軽量(増分)スコープで起きていた「宙に浮く consume」を解消する。CHANGELOG によると、run-stage ディレクティブは存在する入力(`consumes`)と欠落した必須入力(`consumes_absent`)を分け、upstream-coverage センサーは存在する成果物だけを検査し、ステージ本文は入力を `(if exists)` とフォールバック付きで読む。`security-patch` には `requirements-analysis` が加わる。更新手順は `dist/<harness>/` シェル
  - new: "v2.1.7(タグのみ)は、上流の生成ステージを省略する軽量(増分)スコープで、後のステージが、省略されたステージの出力を入力として求め続けていた問題(CHANGELOG は dangling consume と呼ぶ)を解消する。CHANGELOG によると、run-stage ディレクティブは存在する入力(`consumes`)と欠落した必須入力(`consumes_absent`)を分け、upstream-coverage センサーは存在する成果物だけを検査し、ステージ本文は各入力を、存在する場合にだけ(`(if exists)` と表記)読み、フォールバックを定める。`security
- `/title/en`: change
  - old: "AI-DLC v2.1.7: Main technical changes"
  - new: "AI-DLC v2.1.7: Run-stage directive separates existing and missing inputs"
- `/title/ja`: change
  - old: "AI-DLC v2.1.7: 主な技術的変更"
  - new: "AI-DLC v2.1.7: run-stage ディレクティブが存在する入力と欠落した入力を分ける"
