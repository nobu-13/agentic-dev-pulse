# Safety-scoped Summary edits for v2.1.4 and v2.1.6 candidate records (v1)

The change rewrites `summary.en` and `summary.ja` in two candidate records so each bypass variable is named with the scope the official CHANGELOG gives it. v2.1.4 now says `AIDLC_SKIP_ARTIFACT_GUARD=1` is named only for synthetic CI runs against bare fixtures, does not approve gates, and is not for normal CI. v2.1.6 now names `AIDLC_SKIP_HUMAN_PRESENCE_GUARD=1`, says it disables the approve/answer gate and the Kiro preToolUse floors, and says it is not for runs where a person should approve. Summaries were compared with the CHANGELOG at the recorded commits (v2.1.4 `b61e0edb`, v2.1.6 `d341522e`), and the hashes were recomputed.

Watch for: JA wording drift between the two records ("空のフィクスチャ" vs "最小限の fixture", "変更記録" vs "CHANGELOG") (confirmed, non-blocking); the sentence "it does not approve gates and is not for normal CI runs" is the author's inference, not CHANGELOG text, and carries no inline label (confirmed, non-blocking); `test_independent_re_review_results_file` fails until `results.json` is updated for the new digests (confirmed, expected).

**Verdict**: APPROVED

## High-level view

Both edits close the gap the safety triage found: the old Summaries presented a bypass variable without its scope. The new text matches the CHANGELOG on scope and effect, adds no recommendation to use either variable outside synthetic fixtures, and contains no em or en dashes.

The v2.1.4 clause about gates and normal CI is a reasonable reading of CHANGELOG L7/L12 but is not quoted from it. The JA text is a faithful translation with two terminology slips. Hashes in the record and change-log are consistent; the only red test is the stale independent re-review entries, which this pass is meant to feed.

<details>
<summary>Issues (4)</summary>

1. **Unlabeled inference in v2.1.4 Summary**: "does not approve gates and is not for normal CI runs" follows a clause attributed to the CHANGELOG but is not CHANGELOG text (confirmed). Optionally reword as "so it is not a substitute for approval" or mark as inference; non-blocking.
2. **JA "空のフィクスチャ"**: the CHANGELOG says "bare fixtures"; "空" (empty) is stronger than "最小限" used in the v2.1.6 JA. Prefer "最小限の fixture" (confirmed, non-blocking).
3. **JA "変更記録" for CHANGELOG**: v2.1.6 JA keeps "CHANGELOG"; v2.1.4 JA translates it. Use "CHANGELOG" in both (confirmed, non-blocking).
4. **Stale independent re-review entries**: `tests/adp/test_adp_integrated_review_package.py::test_independent_re_review_results_file` fails on `stale == set()`. Update `independent-re-review/results.json` for v2.1.4 and v2.1.6 with the new digests after this review (confirmed; expected consequence of the edit).

</details>

<details>
<summary>Details</summary>

## Fidelity of the bypass wording to the CHANGELOG

v2.1.4 L7 states the sole remaining bypass is `AIDLC_SKIP_ARTIFACT_GUARD=1` and recommends it "for synthetic CI runs that drive transitions against bare fixtures"; L12 repeats it as the sole bypass. The new EN Summary reproduces that scope, adds "drive gates normally" (L7: "must drop them and drive gates normally"), and does not recommend the variable generally. The clause "does not approve gates" is true of an artifact-existence guard but the CHANGELOG never says it, and "not for normal CI runs" is derived from the "synthetic" qualifier (likely correct). Because the Summary has no per-sentence FACT/INFERENCE label, the semicolon after the CHANGELOG attribution is the only separation; a reader could take both clauses as quoted (confirmed, low severity).

v2.1.6 L13 and the last bullet say the variable is for synthetic CI that drives approve/answer against bare fixtures with no human turn and that it disables the approve/answer gate and the Kiro preToolUse floors alike. "Not for runs where a person should approve" is inference from the purpose of the guard; it is phrased with "so", which marks it as a consequence. "Autonomous Construction and an empty ledger are exempt" matches the exemption and fail-open bullet.

## EN and JA consistency

JA v2.1.4 matches EN in meaning, but "空のフィクスチャ" overstates "bare", and "変更記録" departs from the "CHANGELOG" term used elsewhere in the same record set. Neither changes the safety message.

## Hashes and change-log

`adp.publish_check.review_digest` recomputed from each `record.json` gives v2.1.4 `64f04aa9...ed18` and v2.1.6 `d7696570...c303`, equal to the briefing and to `revised.review_digest` in each change-log. `analysis_digest` equals `output_sha256` and `revised_output_sha256` in both records (v2.1.4 `b52feeab...`, v2.1.6 `9c9607f1...`). `content_sha256` is unchanged, as expected since it hashes source content. Change-log file hashes match `sha256sum` of each record, and edit counts rose by two (19 to 21, 23 to 25) with the new FEAT003-FPR-01/02 entries. The full `tests/adp` run gives 1482 passed, 1 failed (the stale re-review check above).

</details>

<details>
<summary>File map</summary>

- `docs/evidence/phase-1/integrated-content-improvement/candidates/v2.1.4/record.json`: summary.en/ja, output_sha256, edit count and finding ids
- `.../candidates/v2.1.4/change-log.json`: two new edits, revised hashes
- `.../candidates/v2.1.6/record.json`: summary.en/ja, output_sha256, edit count and finding ids
- `.../candidates/v2.1.6/change-log.json`: two new edits, revised hashes

Full diff: `git diff ca8cf5e -- docs/evidence/phase-1/integrated-content-improvement/candidates/`

</details>
