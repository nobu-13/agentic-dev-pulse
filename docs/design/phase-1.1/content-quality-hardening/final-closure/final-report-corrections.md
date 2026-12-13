# 旧最終報告 `final-report.md` の訂正 (最終クロージャ、FEAT-006)

## 関係

- 旧報告: `docs/design/phase-1.1/content-quality-hardening/final-report.md` (Recovery の 0 節と FEAT-006 時点の履歴。最終コミット `6b22219`)。**変更していない**。登録済み索引 `artifact-hashes.json` と `artifact-hashes-r2.json` がこのファイルのハッシュを持つため、上書きせずに残す。
- 後継: `final-closure/final-closure-report.md` (日本語の最終クロージャ報告)。現在の状態はこちらが正で、旧報告と食い違う場合は後継を優先する。
- この文書: 旧報告に残る矛盾とプレースホルダを 1 件ずつ挙げ、後継での扱いを示す。

## 訂正一覧

| # | 旧報告の箇所 | 旧の記述 | 問題 | 訂正 (後継での扱い) |
|---|---|---|---|---|
| C1 | 0.8 節 | 「(orchestrator が実行する独立レビュアーの結果をここに記入する。現在は NOT_EXECUTED)」 | プレースホルダが残っている | 独立再監査は NOT_EXECUTED。セッション A から D の手順を `audit-session-briefs.md` に書いた。スコアは付けない |
| C2 | 1 節 | Draft PR URL「(プレースホルダ: orchestrator が記入する)」 | プレースホルダ | PR #19: [nobu-13/agentic-dev-pulse#19](https://github.com/nobu-13/agentic-dev-pulse/pull/19) (Draft、open) |
| C3 | 0.11 節、1 節 | 最終 HEAD は「コミット後に orchestrator が確認する」 | 未確定のまま | 旧報告の最終コミットは `6b22219` (PR #19 の head と一致)。最終クロージャの開始 HEAD は `6b22219`、終了 HEAD は後継の 1 節 |
| C4 | 0.10 節、0.13 節 | CI「NOT_EXECUTED」 | `6b22219` は push 済みで CI が実行されている | `6b22219` の CI は python と site が success (push と pull_request の 2 回)。最終クロージャのコミットは push していないので CI は NOT_EXECUTED。ローカルで CI と同じ手順を実行した (後継の 3 節) |
| C5 | 0.9 節、0.13 節 | 「5 件失敗、3438 件成功」「手順 7 のパッチは全体では未確認」 | 原因の一部が未確認で、その後の Phase 1.1 の変更で状況が変わった | 再試行の結果: パッチなしで 9 件失敗。原因はすべて Phase 2 側の固定値と許可リスト。パッチ候補 r3 で 3600 件成功、失敗 0 (`content-quality-hardening-r3/phase2-trial-r3.json`) |
| C6 | 0.1 節 と `final-closure/execution-plan.md` 2 節 | 0.1 節「原本を取得して全件を再判定」、計画「原本はワークスペースにない」 | 両方とも正しいが、時点が違う | Recovery は非公開リポジトリ `d11db4f` から原本を読んだ (sha256 は `audit-input-manifest.json`)。最終クロージャでは原本がワークスペースになく、原本を使う作業は NOT_EXECUTED |
| C7 | 0.5 節 | 「Quality Gate `adp.gate` は未変更でこのルールを実行しない」 | 現在は Candidate Gate が候補生成と Draft PR の段階でルールを実行する | `adp.gate` は今も未変更 (blob `24cdebeb`)。Phase 1.1 のルールは `src/adp/candidate_gate.py` で実行する (`quality-gate-enforcement.md`) |
| C8 | 0.6 節、11 節 2 | 日本語の文字列 120 件 | 最終クロージャで 127 件 (120 件と追加 7 件) に広げた | 127 件のです・ます調の候補 (`basis-ja-desumasu-candidates-r2.json`)。実装担当者のレビューだけ |
| C9 | 11 節 4 | 「`PHASE11_RULES` を Gate に接続するか」 | 接続は実装済み | 判断事項は「Candidate Gate を受け入れるか」(Human Review Package r3 の D9) |
| C10 | 11 節 13 | 「BLOCK 7 件 `MISSING_LANGUAGE_FIELD`」 | 0.4 節で BLOCK 0 になっている | BLOCK 7 件は解消済み。残るのは REVIEW 1 件 (D4) |
| C11 | 0.2 節 | FIXED_IN_CODE 53、FIXED_IN_DOCS 1 | 最終クロージャで判定名を変えた | r2 の判定: FIXED_RECHECKED 54 (= 53 + 1)、FIXED_IN_CANDIDATE_RECHECKED 111、HUMAN_DECISION_REQUIRED 19、OPEN 346。件数は同じ |
| C12 | 0.10 節 | pytest 2003 passed、Vitest 545 | 数が古い | 最終クロージャでの値は後継の 3 節 (pytest 2139 passed 前後、Vitest 552) |
| C13 | 7 節、13 節 | 成果物ハッシュ `artifact-hashes.json` | FEAT-002 が登録前にその場で再生成し、`artifact-hashes-r2.json` は FEAT-005 の後の変更を含まない (`check` は MISMATCH) | 現行の索引は `content-quality-hardening-r4/artifact-hashes-r4.json` (r3 は設計文書の訂正で不一致になったため置き換えた)。古い 3 つは履歴。登録済み `artifact-hashes.json` を書き換えたコミットは FEAT-002 ではなく `4742e3f` (WP1)。旧 blob `e53701c`、新 blob `a213ec9`。受け入れか戻すかは人の判断 (`content-quality-hardening-r4/review-correction-addendum-r4.md` の D18) |
| C15 | 0.10 節 | `git diff --check e2aea21` は PASS | 現在のブランチでは `git diff --check e2aea21 HEAD` が終了コード 2 になる。原因は登録済みの 6 件の `.log` (astro と vitest が書いた行末の空白) で、これらは後から強制追加されて追跡対象になった | 登録済みのログは編集できないので、失敗をそのまま記録する。最終クロージャのコミット範囲 (`6b22219` 以降) と FEAT-006 の作業ツリーは終了コード 0 (`content-quality-hardening-r3/wp9-git-diff-check.txt`) |
| C14 | 0.12 節 と 11 節 | 判断事項 1 から 19 | 重複と解消済みの項目が混ざっている | Human Review Package r3 (`content-quality-hardening-r3/human-review-package-r3.md`) の D1 から D19 に統合した。対応表はその 1 節 |
