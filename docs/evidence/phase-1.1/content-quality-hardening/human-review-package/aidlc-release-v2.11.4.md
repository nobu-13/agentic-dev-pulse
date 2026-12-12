# aidlc-release-v2.11.4 (REVIEW_REQUIRED)

Old record hash: `9e40554eff8f2d611d51fa6f5eb238a5b14d4b4f7667faf3839003b2f8928c5b`
New record hash: `03ea2dba46589ef8b0288454b601763bac4f85f852dedf0036ec967843b2015e`
Old approved review digest: `5bb6283d84665f821c6c688cfe6e3311ea55b09d4f4db566046f9827a861977b`
New review digest: `03ea2dba46589ef8b0288454b601763bac4f85f852dedf0036ec967843b2015e`

Classification: renderer_fix, common_content, language_field_fix, claim_fix, title_fix, text_fix

## Change reason

- Renderer and UI fixes (WP5 marked English fallback, WP6 reader view and approval wording, WP7 UI hardening) apply to every article through the site code. They change no record. The rendered page text changes, so a reader must approve them as a template change.
- Shared content (glossary packages/aidlc/glossary.json, analysis note wording, package pages) is fixed once, not per article. The English-only analysis note is shown with a marked English fallback (WP5) until a Japanese note is approved.
- 1 claim(s) had an English-only `basis`; the candidate adds basis_i18n {en: same text, ja: machine-drafted translation of that text}.
- 1 claim(s) declared DIRECT_IMPACT but the claim text does not support it (WP4 consistency rule: a service name alone is not DIRECT). The candidate sets aws_impact_class to the heuristic suggestion. A reader must confirm it.
- Round 1 independent review (EN O-L1): the generic title 'Main technical changes' is replaced by the main change, restated from the first Quick Summary item or summary of this record. Machine drafted, not verified.
- Round 2 independent review text fixes (R2 EN 27): literal sentence replacements (and, for the v2.12.0 `intent delete` key point, a changed action label) that add nothing the record's own claims do not already state. Machine drafted, not verified.

Finding IDs: RC-JA-ENGLISH, RC-STATUS-LINE, RC-AWS-BADGE, R1-TITLE, R2-EN-27

## Approval needed

- Template and renderer changes alter reader-visible content: human approval is required before they are released.
- Human review of 1 machine-drafted Japanese basis translation(s) (not verified).
- Human review of the round 1 and round 2 title and text fixes (machine drafted, EN and JA, not verified).
- Human semantic review of 1 AWS impact class change(s) (heuristic, not verified).
- A new Approval Manifest entry and registry entry are needed before any publication. None is created here.

## Diff (27 field changes; full list in candidates/aidlc-release-v2.11.4/diff.json)

- `/approval/approval_ref`: remove (approval and publication management metadata)
- `/approval/approved_at`: remove (approval and publication management metadata)
- `/approval/approved_by`: remove (approval and publication management metadata)
- `/claims/68/aws_impact_class`: add
  - new: "NOT_STATED"
- `/claims/69/basis_i18n/en`: add
  - new: "The changelog states the stage count change and the code plan approval for the `infra` plan and names CDK output; it does not describe AWS-specific pipelines, so applying it to an AWS pipeline is the analyst's inference."
- `/claims/69/basis_i18n/ja`: add
  - new: "CHANGELOG は `infra` プランのステージ数の変更とコードプランの承認を述べ、CDK 出力を挙げている。AWS 固有のパイプラインには言及していないため、AWS パイプラインに当てはめるのはこの分析の推論である。"
- `/review_status`: change
  - old: "APPROVED"
  - new: "REVIEW_REQUIRED"
- `/source_metadata/analysis/quick_summary/2/text/en`: change
  - old: "On Copilot CLI, AI-DLC's commands run through `.aidlc/bin/aidlc-engine`: a `copilot -p` job needs `--allow-tool`, and a deny on `shell(bun)` or `shell(aidlc)` no longer stops them."
  - new: "On Copilot CLI, AI-DLC's commands run through `.aidlc/bin/aidlc-engine`: a `copilot -p` job needs `--allow-tool`, and a deny on `shell(bun)` or `shell(aidlc)` no longer stops them (add `--deny-tool='shell(.aidlc/bin/aidlc-engine)'` to keep them denied)."
- `/source_metadata/analysis/quick_summary/2/text/ja`: change
  - old: "Copilot CLI では AI-DLC のコマンドが `.aidlc/bin/aidlc-engine` を通じて実行される。`copilot -p` ジョブには `--allow-tool` が必要で、`shell(bun)` や `shell(aidlc)` の deny はもはやそれらを止めない。"
  - new: "Copilot CLI では AI-DLC のコマンドが `.aidlc/bin/aidlc-engine` を通じて実行される。`copilot -p` ジョブには `--allow-tool` が必要で、`shell(bun)` や `shell(aidlc)` の deny はもはやそれらを止めない(止めるには `--deny-tool='shell(.aidlc/bin/aidlc-engine)'` を追加する)。"
- `/source_metadata/phase1_1_revision/base_record_review_digest`: add
  - new: "9e40554eff8f2d611d51fa6f5eb238a5b14d4b4f7667faf3839003b2f8928c5b"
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
  - new: "R2 EN 27"
- `/title/en`: change
  - old: "AI-DLC v2.11.4: Main technical changes"
  - new: "AI-DLC v2.11.4: Kiro merged into one harness, breaking for scripts"
- `/title/ja`: change
  - old: "AI-DLC v2.11.4: 主な技術的変更"
  - new: "AI-DLC v2.11.4: Kiro を 1 つのハーネスに統合、スクリプトに破壊的"
