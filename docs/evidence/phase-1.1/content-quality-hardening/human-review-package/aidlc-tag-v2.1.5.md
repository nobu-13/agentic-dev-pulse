# aidlc-tag-v2.1.5 (REVIEW_REQUIRED)

Old record hash: `592fc7672c1e1aeeeb1c0484aab6e1198152897f1da2506dce73632f131ec5c7`
New record hash: `4939b916b8da3b59fb9b580b4690ce7edf73d6566f8e82ea5f3268f1b77acd39`
Old approved review digest: `c6facafc54a265500cbe494ce41a216a5db57eba74f835ea8889dff0e47ca4d3`
New review digest: `4939b916b8da3b59fb9b580b4690ce7edf73d6566f8e82ea5f3268f1b77acd39`

Classification: renderer_fix, common_content, language_field_fix, title_fix, text_fix

## Change reason

- Renderer and UI fixes (WP5 marked English fallback, WP6 reader view and approval wording, WP7 UI hardening) apply to every article through the site code. They change no record. The rendered page text changes, so a reader must approve them as a template change.
- Shared content (glossary packages/aidlc/glossary.json, analysis note wording, package pages) is fixed once, not per article. The English-only analysis note is shown with a marked English fallback (WP5) until a Japanese note is approved.
- 2 claim(s) had an English-only `basis`; the candidate adds basis_i18n {en: same text, ja: machine-drafted translation of that text}.
- Round 1 independent review (EN O-L1): the generic title 'Main technical changes' is replaced by the main change, restated from the first Quick Summary item or summary of this record. Machine drafted, not verified.
- FEAT-004 pass 2 text fixes from the adjudication of the audit findings (F4 JA-073): literal sentence replacements, one edited claim and added claims that restate the CHANGELOG text the record already cites or say what this analysis did not read (the 2.11.3 section of the same CHANGELOG for the v2.8.1 security note). Machine drafted, not verified.
- Round 3 independent review text fixes (R3 JA S-L1, R3 JA S-M1): literal sentence replacements, wording and spelling fixes, one changed action label (v2.1.6 Kiro hook) and one added UNKNOWN claim (v2.11.1) that add nothing the record's own claims do not already state. Machine drafted, not verified.

Finding IDs: RC-JA-ENGLISH, RC-STATUS-LINE, R1-TITLE, F4-JA-073, R3-JA-S-L1, R3-JA-S-M1

## Approval needed

- Template and renderer changes alter reader-visible content: human approval is required before they are released.
- Human review of 2 machine-drafted Japanese basis translation(s) (not verified).
- Human review of the round 1, 2, 3, 4, 5 and 6 title and text fixes (machine drafted, EN and JA, not verified).
- A new Approval Manifest entry and registry entry are needed before any publication. None is created here.

## Diff (34 field changes; full list in candidates/aidlc-tag-v2.1.5/diff.json)

- `/approval/approval_ref`: remove (approval and publication management metadata)
- `/approval/approved_at`: remove (approval and publication management metadata)
- `/approval/approved_by`: remove (approval and publication management metadata)
- `/claims/2/text/en`: change
  - old: "The changed ANTHROPIC_DEFAULT_*_MODEL values are Bedrock model ID pins. The CHANGELOG states that the 1M context window requires Bedrock model access for those models."
  - new: "The changed ANTHROPIC_DEFAULT_*_MODEL values are Bedrock model ID pins. This is a change to the Claude Code settings that AI-DLC ships, not a change to the Bedrock service itself. The CHANGELOG states that the 1M context window requires Bedrock model access for those models."
- `/claims/2/text/ja`: change
  - old: "変更された ANTHROPIC_DEFAULT_*_MODEL の値は Bedrock のモデルID固定です。CHANGELOGは、1Mコンテキストにはそれらのモデルに対するBedrockのモデルアクセスが必要だと述べています。"
  - new: "変更された ANTHROPIC_DEFAULT_*_MODEL の値は Bedrock のモデルID固定です。これは AI-DLC が同梱する Claude Code の設定の変更であり、Bedrock サービス自体の変更ではありません。CHANGELOGは、1Mコンテキストにはそれらのモデルに対するBedrockのモデルアクセスが必要だと述べています。"
- `/claims/3/basis_i18n/en`: add
  - new: "The CHANGELOG says the 1M window needs Bedrock model access and that the pins now carry [1m]. What happens to an account without that access, and any cost or quota effect, is not stated, so the consequence is an inference."
- `/claims/3/basis_i18n/ja`: add
  - new: "CHANGELOG は、1M ウィンドウには Bedrock のモデルアクセスが必要で、pin に [1m] が付いたと述べている。そのアクセスを持たないアカウントで何が起こるか、またコストやクォータへの影響は書かれていないため、その結果は推論である。"
- `/claims/5/text/ja`: change
  - old: "方法A: dist/claude/.claude/ のシェルをプロジェクトに再コピーします。"
  - new: "方法A: dist/claude/.claude/ のハーネスファイル一式をプロジェクトに再コピーします。"
- `/claims/8/text/en`: change
  - old: "Affected are users whose subagents are selected by tier (opus/sonnet/fable). A project whose own settings.json or settings.local.json carries these pins must update them itself, using one of the two upgrade routes in the how_to_use items."
  - new: "Affected are users whose subagents are selected by tier (opus/sonnet/fable). A project whose own settings.json or settings.local.json carries these pins must update them itself, using one of the two upgrade routes in the \"How to use\" items."
- `/claims/8/text/ja`: change
  - old: "影響を受けるのは、tier(opus/sonnet/fable)で選ばれるサブエージェントを使う利用者です。自前の settings.json や settings.local.json にこれらの固定値を持つプロジェクトは、how_to_use にある2つのアップグレード手段のいずれかで自分で更新する必要があります。"
  - new: "影響を受けるのは、tier(opus/sonnet/fable)で選ばれるサブエージェントを使う利用者です。自前の settings.json や settings.local.json にこれらの固定値を持つプロジェクトは、「使い方」にある 2 つのアップグレード手段のいずれかで自分で更新する必要があります。"
- `/claims/9/basis_i18n/en`: add
  - new: "The CHANGELOG names re-copying the shell or editing the pins by hand as the two upgrade routes. It does not say what happens to a project that does neither, so this is a reading of that note."
- `/claims/9/basis_i18n/ja`: add
  - new: "CHANGELOG は、アップグレードの 2 つの経路として、ハーネスファイル一式の再コピーか、pin の手動編集を挙げている。どちらも行わないプロジェクトがどうなるかは書かれていないため、これはその注記の解釈である。"
- `/review_status`: change
  - old: "APPROVED"
  - new: "REVIEW_REQUIRED"
- `/source_metadata/analysis/quick_summary/1/text/ja`: change
  - old: "自前のコピーを持つ場合は、.claudeシェルを再コピーするか、3つの変数に[1m]を自分で追記します。CHANGELOGは、1MにはBedrockのモデルアクセスが必要だと述べています。"
  - new: "自前のコピーを持つ場合は、.claude のハーネスファイル一式を再コピーするか、3つの変数に[1m]を自分で追記します。CHANGELOGは、1MにはBedrockのモデルアクセスが必要だと述べています。"
- `/source_metadata/phase1_1_revision/base_record_review_digest`: add
  - new: "592fc7672c1e1aeeeb1c0484aab6e1198152897f1da2506dce73632f131ec5c7"
- `/source_metadata/phase1_1_revision/feat004_fixes/0`: add
  - new: "F4 JA-073"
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
- `/source_metadata/phase1_1_revision/round3_fixes/0`: add
  - new: "R3 JA S-L1"
- `/source_metadata/phase1_1_revision/round3_fixes/1`: add
  - new: "R3 JA S-M1"
- `/summary/ja`: change
  - old: "v2.1.5はタグのみでGitHub Releaseはありません。同梱の.claude/settings.jsonで、Fable・Opus・SonnetのBedrockモデルID固定に[1m]サフィックスが付き、階層指定のサブエージェントでも1Mコンテキストを使えるようになります。Haikuは変更なしです。すでに自前のコピーを持つプロジェクトは、シェルの再コピーか手動での追記が必要です。"
  - new: "v2.1.5はタグのみでGitHub Releaseはありません。同梱の.claude/settings.jsonで、Fable・Opus・SonnetのBedrockモデルID固定に[1m]サフィックスが付き、階層指定のサブエージェントでも1Mコンテキストを使えるようになります。Haikuは変更なしです。すでに自前のコピーを持つプロジェクトは、ハーネスファイル一式の再コピーか手動での追記が必要です。"
- `/title/en`: change
  - old: "AI-DLC v2.1.5: Main technical changes"
  - new: "AI-DLC v2.1.5: [1m] suffix added to Bedrock model pins"
- `/title/ja`: change
  - old: "AI-DLC v2.1.5: 主な技術的変更"
  - new: "AI-DLC v2.1.5: Bedrock モデル固定に [1m] を追加"
