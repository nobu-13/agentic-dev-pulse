# Independent audit session briefs A to D (final closure, FEAT-006)

Status: **NOT_EXECUTED**. These are briefs for four independent sessions that the orchestrator may run after this work. The implementer wrote the inputs being audited and must not act as any of these reviewers. No score, verdict or PASS in any Phase 1.1 document comes from these sessions until a session writes its own result file.

Common rules for every session:

- The reviewer did not write the inputs. Record the session id, model or person, date and the repository commit read.
- Read only. Do not edit registered Evidence, the 34 approved records, `data/`, Phase 0/1 evidence, PR #18 or its branch. Write results to a new file `docs/evidence/phase-1.1/content-quality-hardening-r4/audit-session-<A|B|C|D>.json` (and an optional `.md`), then register it with `python3 scripts/evidence_ledger.py append`.
- Use the same scale as the original audit when a score is asked for (the original headline values were JA 74.6 and EN 82.1, target 95 each). If the original rubric is not available to the session, say so and give no number.
- Labels: VERIFIED (checked by the session), INFERENCE, NOT_VERIFIABLE (with the missing input named).
- Input gap: the two audit originals (`FINAL_REPORT_JA.md` 427864 bytes, `adp-en-audit-2026-12-12.md` 265234 bytes, private repository `nobu-13/agentic-dev-pulse-private` at `d11db4f`) are not in this workspace. Their sha256 values are in `docs/evidence/phase-1.1/content-quality-hardening/audit-input-manifest.json`. A session that can read them should verify the hashes first.

Shared inputs: `docs/evidence/phase-1.1/content-quality-hardening-r2/finding-verdicts-530-r2.json` and `.md`, `open-classification-r2.json`, `basis-ja-desumasu-candidates-r2.json`, `aws-impact-evidence-r2.json`, `docs/evidence/phase-1.1/content-quality-hardening/candidates/` (34 REVIEW_REQUIRED candidates), the official build (`cd site && ADP_REQUIRE_PUBLISHED=1 ADP_SITE_DATA=../data/site-data npm run build`, 83 pages) and the candidate review build (`python3 scripts/phase1_1_review_build.py --out <empty dir outside the repository>`).

## Session A: Japanese content audit

Goal: an independent score of the Japanese pages (official build and candidate review build, separately) on the original rubric, and a per-finding recheck of the JA findings.

1. For each of JA-001 to JA-310: is the r2 verdict right? For the 54 FIXED_RECHECKED and 111 FIXED_IN_CANDIDATE_RECHECKED rows of Japanese pages, confirm the defect is gone in the named build (VERIFIED_FIXED only if the session saw it). For OPEN rows, confirm it is still present.
2. Review the 127 desu/masu candidate strings with the checks in `reviewer-brief-r2.md` section 1 (meaning, evidence, conditions, safety, natural Japanese, parity). Record PASS or a corrected string per item.
3. Review the Japanese of the glossary (21 `reading_ja` entries, 4 new terms Directive, Engine, Sensor, Worktree, 17 translations moved to desu/masu).
4. Output: score official, score candidate, per-finding verdicts, string results, list of new defects.

## Session B: English content audit

Goal: the same for the English pages and EN-001 to EN-220.

1. Recheck each EN finding as in Session A step 1.
2. Check the product overview (`data-section="product-overview"`) and the source scope note (`data-source-scope-note`) on every analysed article: verbatim official definition, no claim beyond `contents/CHANGELOG.md` at the pinned commit.
3. Check the AWS impact wording ("not stated", "undetermined") and the three undecided items in `aws-impact-evidence-r2.json` for factual accuracy only (the class decision stays with a person).
4. Output: score official, score candidate, per-finding verdicts, new defects.

## Session C: JA-EN parity audit

Goal: for every claim on the 34 candidate articles, the Japanese and English say the same facts with the same limits.

1. For each claim: same facts, same hedges (derived, not observed, not stated), same conditions, no added or dropped sentence. Report per claim: PARITY_OK, JA_ADDS, JA_DROPS, MEANING_DIFFERS.
2. Include the glossary entries and the template texts (metadata-only note, AWS badge wording, scope note).
3. Output: counts per result, list of mismatches with the corrected text proposal.

## Session D: technical audit

Goal: an independent check of the mechanisms this work relies on.

1. Evidence integrity: `src/adp/evidence_integrity.py`, `scripts/evidence_integrity_check.py`, `scripts/evidence_ledger.py`, the ledger `docs/evidence/ledgers/phase-1.1.json` and the candidate trust anchor. Recompute the registration tree with plain git (`evidence-integrity.md` section 2). Try to bypass with a synthetic repository only.
2. Quality Gate and Candidate Gate: `src/adp/candidate_gate.py`, `publish_check.py`, `approval_check.py`, the E2E and mutation tests (`tests/adp/test_adp_final_closure_candidate_gate.py`). Look for a path that publishes a candidate without the Phase 1.1 rules.
3. Prompt contract: `prompt-contract-version.md` (v3 LEGACY, v3-s CURRENT, wire id kept at v3). Is keeping the wire id safe?
4. Script safety: `security-review-request.md` questions.
5. Phase 2 patch candidate: `docs/evidence/phase-1.1/content-quality-hardening-r3/phase2-patch-candidate-r3.json`. Does it weaken any Phase 2 protection beyond what Phase 1.1 needs (ledger files, one registered dotfile, a 4 MiB limit for Phase 1.1 files, pins, script counts)?
6. Output: findings with severity, and APPROVE, APPROVE_WITH_CONDITIONS or REJECT per area.
