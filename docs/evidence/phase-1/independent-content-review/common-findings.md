# Common findings across articles (WP11)

Counts are VERIFIED from `findings.json` and the reviewer scans; causes are INFERENCE. 204 findings in total
(CRITICAL 1, HIGH 2, MEDIUM 49, LOW 128, SUGGESTION 24); 53 are mandatory.

Finding categories: CONDITION_LOSS 41, JA_WRITING 28, TITLE 27, COVERAGE 14, OTHER 13, JA_EN_CONSISTENCY 12,
EVIDENCE_INTERPRETATION 12, AWS_IMPACT 12, INFERENCE 12, FACT_EXTRACTION 11, STRUCTURE 10, EN_WRITING 7, SUMMARY 3,
RELEASE_CLASSIFICATION 2.

Fix type key: **(1)** fix in the article only, **(2)** needs an Agent Prompt change, **(3)** preventable by a
deterministic check, **(4)** needs a human decision.

## C1. Conditions are dropped when a claim is condensed (the main quality problem)

- Where: 41 CONDITION_LOSS findings in 16 versions; 62 PARTIALLY_SUPPORTED FACTs, almost all for a lost condition or
  a widened scope. Concentrated in Quick Summary items and `how_to_use` actions, less in `specific_changes`.
- Pattern: the detailed claim keeps the condition, the QS or action that summarizes it drops it. Examples:
  v2.8.1 QS6 drops "native GitHub Copilot and Cursor"; v2.11.0 drops "plain" from "a plain `aidlc update` never
  installs an older release"; v2.11.4 widens exit 2 from three `aidlc system` commands to all of them; v2.12.0 QS5
  drops the cases that still exit 4 or 1.
- Signal (INFERENCE, crude): of 1,403 condition words that the pipeline itself recorded on the cited lines of FACTs
  (`condition_words`: only, unless, when, until ...), 765 (55%) do not appear in the en claim text. Many are legitimate
  (the claim covers another part of the line), so this is a screening signal, not a defect count.
- Score effect: sections of 20,000 characters or more (5 versions) average 78.8; the 22 shorter ones average 92.9.
  Condition loss grows with section size.
- Fix: (1) for the listed claims; (2) require that a QS item or action keep every condition of the claims it cites,
  or say "in some setups, see <claim>"; (3) warn when a condition word on the cited line is missing from a QS/action
  text that cites the claim.

## C2. Recommended actions that can cause harm or do not work

- v2.11.5 `how-to-use-6` (CRITICAL): "remove the `30`" turns `purge --slug payments 30` into the purge that deletes
  every parked attempt (L52, L100). v2.1.4 `aws-developer-impact-1` (HIGH): offers `AIDLC_SKIP_ARTIFACT_GUARD=1` as
  a CI workaround for removed auto-approval, which it is not (L9, L12). v2.11.5 `how-to-use-5`: dropping `--dry-run`
  leaves a real sync. v2.8.2 `how-to-use-2`: turns "the refusal directs callers to `unit complete --wave`" into a
  required replacement.
- Cause: the agent writes a "how to adapt" action for each breaking change even when the CHANGELOG gives none, and
  derives it mechanically (remove the rejected word, use the named bypass).
- Fix: (1); (2) an action must come from the source or be labeled INFERENCE with its risk; never advise removing an
  argument of a destructive command or setting a `SKIP`/bypass variable unless the source says so; (3) flag actions
  whose text contains `SKIP_`, `--force`, `purge`, `delete`, `rm` for mandatory human review; (4) the approver decides
  whether derived actions are allowed at all.

## C3. AWS Developer Impact invents AWS links

- 12 AWS_IMPACT findings in 10 versions. AWS service names that appear in the article but not in the section: 28
  occurrences (CodeBuild 6, CodePipeline 4 in inferences; CloudFormation, CDK and IAM 18 only inside UNKNOWN
  statements, which is acceptable). v2.11.5 ja alone says Kiro is an AWS product.
- Most AWS UNKNOWN claims are correct ("the CHANGELOG names no AWS service"). The problems are INFERENCE claims that
  frame a generic CI change as an AWS one (v2.1.4, v2.11.1, v2.11.2), attach the wrong scope (v2.1.6, v2.11.5), or
  turn a maintainer-only check into advice for AWS developers (v2.3.0).
- Fix: (2) when the section names no AWS service, AWS Developer Impact should be one UNKNOWN plus, at most, a
  conditional inference stating "if you run AI-DLC in CI (any provider) ..."; no AWS product examples; (3) flag AWS
  product names not in the section outside UNKNOWN claims.

## C4. Titles carry no information

- 27 of 27 analyzed titles are only "AIDLC vX.Y.Z (stable)" or "(tag only)" (27 TITLE findings). The product is
  "AI-DLC" in the CHANGELOG and release names, but every title says "AIDLC".
- Fix: (2) generate a title naming the main change, limited to the section; (3) refuse a title that is version-only
  and check the product name; (4) the approver confirms the product spelling. Reviewer title suggestions are in
  `review-results.json` (`title_suggestion`) and in each version file.

## C5. Japanese wording errors that change the meaning

- 28 JA_WRITING and 12 JA_EN_CONSISTENCY findings. Meaning-changing cases: 「同期的な CI」 for "synthetic CI"
  (v2.1.6, six places, leads to disabling a protection), 「決済」 for "settlement" (v2.6.18), 「建築」 for "build"
  (v2.11.1), present tense for a fixed bug (v2.11.5), wider "not affected at all" (v2.11.5), a missing antecedent
  (v2.11.1).
- Style cases: literal translations (「環境 GitHub トークン」, 「強く拒否」, 「先送りジャンプ」), spacing before numerals and
  around Latin text, and untranslated phrases. These are LOW.
- Fix: (1); (2) give the ja writer a glossary of fixed terms (synthetic CI, settlement, build, breaking change:
  「破壊的変更」 or 「既存スクリプトとの互換性に影響する変更」) and ask it to translate meaning, not words; (3) a term list
  check for known mistranslations; (4) a Japanese-speaking reviewer reads at least the Quick Summary and actions.

## C6. ja and en texts of one claim say different things

- One severe case: v2.12.0 `compatibility-8` (HIGH). The en text repeats L127, the ja text and its evidence describe
  L125; English readers lose a breaking change. The reviewer's code-span comparison over all claims found this as the
  only strong divergence, so it is detectable deterministically.
- Fix: (1); (3) compare code spans, numbers and exit codes between ja and en per claim, and fail on low overlap; also
  flag two claims in one language with near-identical text (duplicate en of compatibility-10).

## C7. Pipeline wording leaks into reader text

- Internal words in articles: "bundle" (6 versions), "sources checked" / 「確認した範囲では」 (9), field names
  `how_to_use` / `specific_changes` (2), "this check has not been run", "No behavior was run" (v0.1.8).
- Fix: (1); (2) forbid process words in reader text; (3) a word list check.

## C8. Quick Summary structure and completeness

- 10 STRUCTURE and 14 COVERAGE findings: a QS that says "nothing else needs action" while a required step is missing
  (v2.11.4 QS8), an action list stated as complete when it is not (v2.11.2 QS3, ja 「3 つです」), a summary that reads
  as a full list but omits CI or security items (v0.1.8, v1.0.0), roll-up releases presented as new changes for every
  upgrader (v2.7.0, v2.8.2).
- Fix: (2) the QS must list every REQUIRED action of the article, or not claim completeness; roll-up releases must say
  who is affected (from which version); (3) check that every claim with a REQUIRED action is cited by a QS item.

## C9. Tag-only and Metadata-only classification (WP7, WP8)

- Tag-only (10): classification is correct in ja and en in all 10; no text calls a tag a release; the CHANGELOG
  heading date is used only with an explicit "not a release or publication date" (v2.1.3, v2.1.4, v2.1.6, v2.1.7).
  One contradiction: v2.1.7 `constraints-2` says "release classification is unknown" while the title says Tag-only
  (MEDIUM). Evidence `e2` is a QUOTE whose excerpt "tag only, no GitHub Release" is a pipeline label, not text from an
  API response (7 records); a FACT resting on it is UNVERIFIABLE from the CHANGELOG (5 UNVERIFIABLE FACTs). Records use
  `https://github.com/.../releases/tag/vX` as the source URL for a tag that has no release.
- Metadata-only (7): every fact is correct. For v0.1.2 to v0.1.6 the reason "CHANGELOG.md has no section for this
  version" is true at the tagged commit, but the section exists in a later CHANGELOG (for example v0.1.6 at the v0.1.7
  commit, L48; v0.1.5 only at the v0.1.6 commit). That wording can be read as "no change information exists".
- Fix: (1); (3) make `e2` a METADATA reference type, not QUOTE, and use the tag tree URL for Tag-only; (4) decide
  whether Metadata-only versions may be analyzed from a later commit's CHANGELOG.

## C10. What the Quality Gate did not catch (and could)

The deterministic evidence checks (lines exist, excerpts match, hashes pinned) all pass for all 27; the problems above
are semantic. The ones a deterministic check can catch: C4 (version-only title, product spelling), C6 (ja/en code-span
divergence, duplicate claims), C7 (process words), C3 (AWS product names outside UNKNOWN), C2 (dangerous action words),
C8 (REQUIRED action not in QS), C9 (QUOTE without source text). C1 and C5 need a model or a person, with a deterministic
pre-screen. See `recommendations.md`.

## Problems found only in one article (fix type 1)

v2.11.4 security-considerations-5 misses that Codex CLI on Windows used to run refused calls (L130); v2.11.3 QS2
puts "exit 4" on uninstall (L81); v2.11.1 constraints-2 names the wrong folder (L22); v2.1.6 security-considerations-1
presents an added requirement as a replacement; v2.10.0 compatibility-1 hedges a stated fact. Details in each version file.
