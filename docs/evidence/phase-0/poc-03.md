# Phase 0 / POC-03 エビデンス: GitHub連携によるPR作成の検証

## プロジェクト名

Agentic Dev Pulse

対象リポジトリ: nobu-13/agentic-dev-pulse

## POC-03の目的

Kiro GitHub App経由でPull Requestを作成できるかを検証する。確認項目は次のとおり。

- Cloud Sessionから作業ブランチを作成できるか。
- 限定されたファイル変更をCommitできるか。
- KiroのGitHub連携経由でPushできるか。
- Kiro GitHub Appを作成者としてPRを作成できるか。
- 人間によるレビューとマージを前提とした状態で停止できるか。
- gh CLIの認証が無効な状態でも、Kiro標準のGitHub連携が利用可能か。

## 検証環境

| 項目 | 内容 |
| --- | --- |
| OS | Amazon Linux 2023 (x86_64) |
| Node.js | v22.23.4 |
| npm | 11.4.2 |
| Git | 2.50.1 |
| Python | 3.11.15 |
| gh CLI | 2.95.0 (インストール済み。`gh auth status` はGH_ENTERPRISE_TOKENを無効と報告) |
| ネットワーク | インターネット到達可 (github.com、registry.npmjs.orgがHTTP 200) |
| Kiro Web設定 | 「Create pull requests as your GitHub user」はOFF (ユーザー申告) |
| 作業ブランチ | poc/03-github-pr-integration |
| ベースブランチ | main (4103cfc342dc302c4ba46ab2039304c7bfff4ba2) |

## 検証項目

| # | 項目 | 状態 |
| --- | --- | --- |
| 1 | 開始時のGit状態の確認 | 実行済み |
| 2 | 作業ブランチの作成 | 実行済み (ローカル) |
| 3 | 許可ファイル1件のみのCommit | 本ファイルを含むCommitとして実施 |
| 4 | 作業ブランチのPush | 未実施 |
| 5 | ローカルHEADとリモートブランチのSHA一致確認 | 未実施 |
| 6 | Kiro標準のGitHub連携によるPR作成 | 未実施 |
| 7 | PR作成者の確認 (GitHub Appか個人アカウントか) | 未実施 |
| 8 | gh CLI認証無効時のKiro標準連携の可用性 | 未検証 |

## 実行済みの確認結果

- POC-00 (Cloud Session環境確認): PASS。
- POC-02 / POC-02B (KiroおよびAI-DLC公式情報の読み取り検証): 条件付きPASS。
- 開始時のGit状態: ブランチは `main`、HEADとorigin/mainはともに `4103cfc342dc302c4ba46ab2039304c7bfff4ba2`、Working Treeはクリーン。ファイルは `.gitignore`、`LICENSE`、`README.md` のみで、`docs/` は存在しなかった。
- ローカルブランチ `poc/03-github-pr-integration` を `main` から作成した。
- gh CLIの認証は無効であるため、本POCでは認証の修復や代替認証を行わない。

## 未検証事項

以下はこのドキュメントの作成時点で未実施または未検証であり、成功として記録しない。

- 作業ブランチのリモートへのPush。
- Pull Requestの作成。
- PR作成者の識別 (Kiro GitHub Appか、個人アカウントか)。
- ローカルHEADとリモートブランチのCommit SHAの一致。
- gh CLI認証が無効な状態でのKiro標準GitHub連携の利用可否。
- 「Create pull requests as your GitHub user」がOFFの場合のPR作成者の挙動。

## Human Gateの設計方針

- PRのレビュー、Approve、Mergeは必ず人間が行う。
- エージェントはPR作成後に停止し、追加作業を行わない。
- 自動マージは有効化しない。
- mainへの直接Pushは行わない。Force Pushも行わない。
- GitHubへの書き込みは、許可された作業ブランチへのPushとPR作成に限定する。
- Kiro標準のGitHub連携でPRを作成できない場合は、認証の修復や代替認証を試みず停止し、理由を報告する。
