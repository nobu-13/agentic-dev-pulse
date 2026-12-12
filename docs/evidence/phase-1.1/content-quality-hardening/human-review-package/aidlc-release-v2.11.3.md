# aidlc-release-v2.11.3 (REVIEW_REQUIRED)

Old record hash: `af773171f00a779034dafab6fa0e799a7e70e353f6138b0c16e285ff007775f2`
New record hash: `1452c0f49f9b560d20026cd23c3b6528554ff97a438f7961e36c1fa451a7ba08`
Old approved review digest: `4b77d322e9294e2f61af6d31a12d256bfd6f783f4652885cded787f8bac0c820`
New review digest: `1452c0f49f9b560d20026cd23c3b6528554ff97a438f7961e36c1fa451a7ba08`

Classification: renderer_fix, common_content, language_field_fix, title_fix, text_fix

## Change reason

- Renderer and UI fixes (WP5 marked English fallback, WP6 reader view and approval wording, WP7 UI hardening) apply to every article through the site code. They change no record. The rendered page text changes, so a reader must approve them as a template change.
- Shared content (glossary packages/aidlc/glossary.json, analysis note wording, package pages) is fixed once, not per article. The English-only analysis note is shown with a marked English fallback (WP5) until a Japanese note is approved.
- 2 claim(s) had an English-only `basis`; the candidate adds basis_i18n {en: same text, ja: machine-drafted translation of that text}.
- Round 1 independent review (EN O-L1): the generic title 'Main technical changes' is replaced by the main change, restated from the first Quick Summary item or summary of this record. Machine drafted, not verified.
- Round 2 independent review text fixes (R2 EN 29, R2 JA F-L7): literal sentence replacements (and, for the v2.12.0 `intent delete` key point, a changed action label) that add nothing the record's own claims do not already state. Machine drafted, not verified.

Finding IDs: RC-JA-ENGLISH, RC-STATUS-LINE, R1-TITLE, R2-EN-29, R2-JA-F-L7

## Approval needed

- Template and renderer changes alter reader-visible content: human approval is required before they are released.
- Human review of 2 machine-drafted Japanese basis translation(s) (not verified).
- Human review of the round 1 and round 2 title and text fixes (machine drafted, EN and JA, not verified).
- A new Approval Manifest entry and registry entry are needed before any publication. None is created here.

## Diff (30 field changes; full list in candidates/aidlc-release-v2.11.3/diff.json)

- `/approval/approval_ref`: remove (approval and publication management metadata)
- `/approval/approved_at`: remove (approval and publication management metadata)
- `/approval/approved_by`: remove (approval and publication management metadata)
- `/claims/40/basis_i18n/en`: add
  - new: "The CHANGELOG states the behavior for unattended runs and CI jobs in general and names no AWS service. Whether a given AWS pipeline depends on it is an assumption about that pipeline."
- `/claims/40/basis_i18n/ja`: add
  - new: "CHANGELOG は、無人実行や CI ジョブ全般の動作を述べており、AWS サービスは挙げていない。特定の AWS パイプラインがそれに依存しているかどうかは、そのパイプラインについての仮定である。"
- `/claims/41/basis_i18n/en`: add
  - new: "The collector condition is stated in the CHANGELOG for any plain HTTP collector. That the collector runs on AWS is an assumption of this analysis."
- `/claims/41/basis_i18n/ja`: add
  - new: "CHANGELOG は、プレーンな HTTP コレクター全般についてコレクターの条件を述べている。そのコレクターが AWS 上で動くというのは、この分析の仮定である。"
- `/review_status`: change
  - old: "APPROVED"
  - new: "REVIEW_REQUIRED"
- `/source_metadata/analysis/quick_summary/0/text/en`: change
  - old: "The native `aidlc` is rebuilt with Bun 1.4.4 for CVE-2026-111497. A native `aidlc` 2.11.2 or earlier has the affected decoder, so run `aidlc update`, move pinned projects with `aidlc config --pin 2.11.3`, and move a plain HTTP metrics collector to HTTPS."
  - new: "The native `aidlc` is rebuilt with Bun 1.4.4 for CVE-2026-111497. A native `aidlc` 2.11.2 or earlier has the affected decoder, so run `aidlc update`, move pinned projects with `aidlc config --pin 2.11.3`. If your team sends metrics to a plain HTTP collector (`AIDLC_METRICS_ENDPOINT`), move it to HT
- `/source_metadata/analysis/quick_summary/0/text/ja`: change
  - old: "ネイティブ `aidlc` は CVE-2026-111497 に対応するため Bun 1.4.4 で再ビルドされました。ネイティブ `aidlc` 2.11.2 以前には影響を受けるデコーダーがあるため、`aidlc update` を実行し、pin 済みプロジェクトは `aidlc config --pin 2.11.3` で移行し、平文 HTTP のメトリクスコレクターは HTTPS へ移します。"
  - new: "ネイティブ `aidlc` は CVE-2026-111497 に対応するため Bun 1.4.4 で再ビルドされました。ネイティブ `aidlc` 2.11.2 以前には影響を受けるデコーダーがあるため、`aidlc update` を実行し、pin 済みプロジェクトは `aidlc config --pin 2.11.3` で移行します。チームが平文 HTTP のコレクター(`AIDLC_METRICS_ENDPOINT`)へメトリクスを送っている場合は、HTTPS へ移します。既定では、AI-DLC が影響を受けるデコーダーに渡すのは、HTTPS 経由の自身のリリースダウンロードだけで
- `/source_metadata/analysis/quick_summary/1/text/en`: change
  - old: "Breaking for scripts in three cases only: on Windows, once `aidlc.exe` exists, an earlier release's `install.ps1` stops with exit 4 and its `aidlc uninstall` leaves `aidlc.exe` behind; unattended runs whose agent installs system packages; and `aidlc config runtime --check` for opencode with opencod
  - new: "Breaking for scripts in three cases only: on Windows, once `aidlc.exe` exists, an earlier release's `install.ps1` stops with exit 4 and its `aidlc uninstall` leaves `aidlc.exe` behind; in unattended runs where the agent installs system packages for itself; and when `aidlc config runtime --check` ru
- `/source_metadata/analysis/quick_summary/1/text/ja`: change
  - old: "スクリプトに対して破壊的なのは次の 3 つの場合のみです。Windows で `aidlc.exe` が存在する状態では、以前のリリースの `install.ps1` が終了コード 4 で止まり、その `aidlc uninstall` は `aidlc.exe` を残します。エージェントが system package をインストールする無人実行。1.18.29 より古い opencode 1 での opencode 用 `aidlc config runtime --check`。"
  - new: "スクリプトに対して破壊的なのは次の 3 つの場合のみです。Windows で `aidlc.exe` が存在する状態では、以前のリリースの `install.ps1` が終了コード 4 で止まり、その `aidlc uninstall` は `aidlc.exe` を残します。エージェントが system package を自らインストールする無人実行。1.18.29 より古い opencode 1 に対して opencode 用の `aidlc config runtime --check` を実行する場合。"
- `/source_metadata/phase1_1_revision/base_record_review_digest`: add
  - new: "af773171f00a779034dafab6fa0e799a7e70e353f6138b0c16e285ff007775f2"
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
  - new: "R2 EN 29"
- `/source_metadata/phase1_1_revision/round2_fixes/1`: add
  - new: "R2 JA F-L7"
- `/title/en`: change
  - old: "AI-DLC v2.11.3: Main technical changes"
  - new: "AI-DLC v2.11.3: Native aidlc rebuilt with Bun 1.4.4 for CVE-2026-111497"
- `/title/ja`: change
  - old: "AI-DLC v2.11.3: 主な技術的変更"
  - new: "AI-DLC v2.11.3: CVE-2026-111497 対応でネイティブ aidlc を Bun 1.4.4 で再ビルド"
