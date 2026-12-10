# Technical Evidence Audit: final report (Phase 1)

Branch `feat/phase1-autonomous-mvp`, draft PR #16. Labels: VERIFIED (checked by a command or by reading the source in this audit), REPORTED (taken from a document or tool output not re-checked), INFERENCE, UNKNOWN, NOT_EXECUTED.

Status: the AI-DLC release candidate is prepared. **Nothing is published, nothing is approved by a human, and `HUMAN_APPROVED` is not set.** All fact checks are AI checks, not human checks. This work stops here and waits for a human final approval.

Detail documents: `README.md`, `wp1-https-validation.md` to `wp9-regression-results.md`, `pending-resolution-supplement.md` in this directory. Machine-readable Evidence: `docs/evidence/phase-1/technical-evidence-audit/`.

## 1. Results by work package

| WP | Content | Result | Commit |
|---|---|---|---|
| FEAT-001 / baseline | Baseline on `1b63374` | pytest 893 passed, vitest 305 passed (VERIFIED) | `2d50742` |
| WP1 | HTTPS check of external URLs in records | Implemented, 81 abnormal-case tests (VERIFIED) | `36e180a` |
| WP2 | Prompt injection rules | Rules added and pinned by tests. Actual-agent resistance NOT_EXECUTED | `36e180a` |
| WP3 | Fact check of AI-DLC v2.11.5 and v2.11.4 | 121 claims audited, none UNSUPPORTED or CONTRADICTED (VERIFIED at the stated depth) | `c482bd5` |
| WP4 | Evidence quality | 171 of 171 references re-verified (VERIFIED) | `c482bd5` |
| WP5 | JA/EN consistency | No meaning mismatch found by the AI check | `c482bd5` |
| WP6 | Seven information quality metrics | Only metric 3 measured | `c482bd5` |
| WP7 | Release candidate | Two candidate records, `REVIEW_REQUIRED`, not published | `c482bd5` |
| WP8 | npm audit, Actions, CI | 11 findings, conditional acceptance recommended (not approved). CI on `1b63374` succeeded | `8a21562` |
| WP9 | Limited regression | All pass, previous 35 Playwright checks now ran (938 passed) | WP9 commit |
| WP10 | Report, PENDING supplement, review | This report. Independent review APPROVED, by an AI (agent) reviewer, not human approval (section 12; correction recorded in `../technical-evidence-audit-r2/pending-wording-supplement.md`) | WP9/WP10 commit |

## 2. HTTPS validation (WP1)

- New `src/adp/urlcheck.py` (`https_url_problem`, `external_url_problems`), pure functions, no network. Quality Gate check `evidence.https_url` (BLOCK, in `LOCKED_BLOCK`, cannot be downgraded by config) in `src/adp/gate.py`. Publication Gate code `EXTERNAL_URL_NOT_HTTPS` in `src/adp/publish_check.py`, so a hand edit in a PR is caught too. VERIFIED.
- Accepted: absolute `https`, up to 2048 characters, no whitespace or control characters (raw or percent-encoded), no userinfo, port absent or 443, plain ASCII host with at least two labels, no IP literal.
- Rejected cases tested: `javascript:`, `data:`, `file:`, `http:`, protocol-relative, malformed URL, missing host, single-label host, IP literal, userinfo, non-443 port, control characters, backslash, empty string, over-long URL. 81 tests, VERIFIED.
- Limits: host existence is judged by syntax only (DNS NOT_EXECUTED). Redirects are not evaluated. IDN look-alike hosts pass. HTTPS does not show a source is trustworthy. The schema pattern `^https?://` was left unchanged on purpose (data contract). The site render guard `httpsUrl()` from the earlier audit remains.

## 3. Prompt injection countermeasures and limits (WP2)

- Section I "Untrusted source text" in `docs/ops/agentic-analysis-instructions.md` and an `UNTRUSTED SOURCE TEXT` block in `docs/ops/scheduled-tasks/run-prompt.md` (seven rules: source text is data, no embedded commands, no running source commands, no secrets disclosure, no change of targets or permissions, keep schema and scope, record suspicious text). Pinned by `tests/adp/test_adp_prompt_injection.py` and `test_adp_scheduled_task.py` (51 tests, VERIFIED).
- Synthetic injected CHANGELOG tests show the pipeline contains the effect: a forged `PUBLISHED` status or `human_review` is ignored, non-verbatim quotes and out-of-catalog sources are rejected, injected URLs do not reach the record, secret-like text and `javascript:` URLs BLOCK. VERIFIED.
- Limits: no real agent was given injected text, so whether it obeys, ignores or reports it is UNKNOWN (NOT_EXECUTED). Recording suspicious text uses an existing `unknowns` item (`OUT_OF_SCOPE`) and a run log line. This is a convention, not an enforced check. A subtly wrong claim that quotes real lines is not caught by these tests. A Scheduled Task agent with shell access is limited only by its permissions and the repository Ruleset. F-SEC-02 status: MITIGATED, actual-agent resistance UNVERIFIED.

## 4. Fact check per AI-DLC article (WP3)

Sources used: `aidlc-git-files`, `aidlc-tags`, `aidlc-release-meta` only. Release Notes body not read. Tag commits: v2.11.5 `30d674ed`, v2.11.4 `61fdb122`.

| Article | Claims | SUPPORTED | PARTIALLY_SUPPORTED | UNSUPPORTED | CONTRADICTED | INFERENCE | UNKNOWN |
|---|---|---|---|---|---|---|---|
| v2.11.5 | 53 | 42 | 3 | 0 | 0 | 3 | 5 |
| v2.11.4 | 68 | 53 | 3 | 0 | 0 | 8 | 4 |

- 101 FACT claims in total. 50 were compared by meaning against their sources (`AI_READ`), the other 51 got a mechanical check (code spans, versions, numbers present in the cited lines) plus a skim (`AI_TOKEN_CHECK`). No UNSUPPORTED or CONTRADICTED claim was found at that depth. This does not say none exists.
- Six PARTIALLY_SUPPORTED claims were corrected in the candidate (v2.11.5 `specific-changes-2`, `compatibility-2`, `applicability-1`; v2.11.4 `specific-changes-10`, `how-to-use-2`, `security-considerations-2`). One weak AWS inference (v2.11.5 `aws-developer-impact-2`) was removed.
- Behavior of `aidlc` commands was never executed (NOT_EXECUTED). Upstream measurements are REPORTED. The check was made by the same family of agent as the author, so shared errors may remain. This is not human fact checking.

## 5. Evidence quality (WP4)

- 171 references (v2.11.5: 61, v2.11.4: 110): line, line hash, quote or range hash, blob SHA, commit-pinned permalink, HTTPS, path allowlist and source eligibility all match for 171 of 171 (VERIFIED). 16 of 16 QUOTE references verbatim, longest quote 103 characters.
- Evidence existence is not claim truth: claim to evidence correspondence is 95 SUPPORTS, 6 PARTIAL, 0 INSUFFICIENT, 11 basis-only (INFERENCE), 9 no evidence by design (UNKNOWN).
- Open quality points: 4 (v2.11.5) and 6 (v2.11.4) claims repeat a CHANGELOG sentence for more than the 200 character self-imposed limit (P2). The English analysis length is above the 0.5 to 0.7 guideline (v2.11.5 0.768, v2.11.4 0.842; Japanese within). The `GRANTED` publication permission for the three sources is an agent proposal that no human verified. Past Evidence is unchanged (tested against `1b63374`; `git diff` over `docs/evidence` outside the new directory is empty, VERIFIED).

## 6. JA/EN consistency (WP5)

- All 173 `en`/`ja` pairs of the two candidate records are non-empty (VERIFIED in WP9). `kind`, `classification`, scope and `evidence_refs` are stored once per claim, so they cannot differ between languages. Code span, number and negation heuristics: no difference in a command, flag, exit code or version. The six corrected claims were edited in both languages together.
- Limit: AI check by the same agent. No human Japanese or English review. Tone and fine meaning in Japanese are UNKNOWN until a human reads them.

## 7. Seven information quality metrics (WP6)

| # | Metric | Result | Status |
|---|---|---|---|
| 1 | Information collection coverage | none | NOT_MEASURED (no independent inventory) |
| 2 | Fact accuracy | none | NOT_MEASURED (needs a human) |
| 3 | Evidence attachment rate | 101 / 101 = 100.0% (strict, at least one QUOTE reference: 14 / 101 = 13.9%) | MEASURED |
| 4 | Duplicate publication rate | none | NOT_MEASURED (nothing published) |
| 5 | Announcement to publication time | none | NOT_MEASURED |
| 6 | Human review effort | none | NOT_MEASURED |
| 7 | Credit consumption | none | NOT_MEASURED |

Metric 3 shows that a reference is cited, not that it supports the claim. An indicative AI cross-check (not metric 2): of 101 FACT claims, 95 SUPPORTED, 6 PARTIALLY_SUPPORTED. Two articles do not measure product-wide quality. No target values are set.

## 8. Publication candidate and hashes (WP7)

Under `docs/evidence/phase-1/technical-evidence-audit/aidlc-candidate/`. Both records are `REVIEW_REQUIRED`, `candidate_not_published: true`, no `human_review` marker. `data/site-data/` was not created.

| update_id | record sha256 (Publication Gate `review_digest`) | file sha256 |
|---|---|---|
| aidlc-release-v2.11.5 | `8e3ad7056f4cf230f811dd0e1fbe00f22853fd95f73448a2275d12b4ae847853` | `3afbdd250a8935f98169462ff5f787f03c2fd2c38d8e596c0f4a431ceec0fbd6` |
| aidlc-release-v2.11.4 | `271e32995e5ea80668898b07dd73ac76c70b7c51f3b5fa02a73d806dffacbaa3` | `7246497b2c4dfbcb3e2cea4114611a1dff61770ef2c5078452c5041daf5f2222` |

Candidate `index.json` file sha256: `78e0341041e600e031906b4ba250f47914456836e6483f332a1c22cce07be668`. Hashes were recomputed by `tests/adp/test_adp_technical_evidence_audit.py` in WP9 (VERIFIED). Record-level checks found 0 problems for both. Full `run_gate` over a run directory: NOT_EXECUTED (no plan or bundle exists for a revision). The Publication Gate refuses the candidate as intended (no human approval, preview labels).

## 9. npm audit residual risk (WP8)

- `npm audit`: 11 findings (1 low, 4 moderate, 3 high, 3 critical) in astro, sharp, zod, zod-to-ts, esbuild, svgo, css-select, css-what, vitest, tinypool, @vitest/mocker. All fixes are semver-major (Astro 7, Vitest 5), which are not approved here. VERIFIED.
- Reachability: the site is static, with no SSR, image pipeline, MDX, `define:vars` or islands in `site/src`. No advisory reaches visitors (VERIFIED by grep and config, INFERENCE for exploit conditions taken from advisory titles). CI runs a PR author's code with a read-only token and no secrets, so no added privilege (INFERENCE).
- **Recommendation, not an approval**: accept the 11 findings conditionally, re-check at each dependency change, and decide the Astro 7 and Vitest 5 upgrade separately. A human must make that decision.
- Related residual risks: attribute spread exists in two components (names fixed in code); deploy workflows still on Node 20 actions; `.nojekyll` would be lost if `upload-pages-artifact` is raised without `include-hidden-files: true`; the fork PR workflow approval setting is UNKNOWN.

## 10. CI result (WP8)

- `build.yml` on `1b63374` (PR run 48474374431, push run 48474370224): both success, 0 Node 20 annotations (VERIFIED through the GitHub REST API). The earlier run on `04798d4` had the Node 20 warning.
- Commits after `1b63374` (`2d50742`, `36e180a`, `c482bd5`, `8a21562` and the WP9/WP10 commits) are local and unpushed. **CI for them: NOT_EXECUTED.** Do not read this as "current HEAD passes CI".

## 11. Regression results (WP9, details in `wp9-regression-results.md`)

| Check | Result |
|---|---|
| `python3 -m pytest -q` | 1021 passed, 789 subtests passed |
| `npm test` (Vitest) | 22 files, 305 tests passed |
| `astro check` | 0 errors, 0 warnings, 0 hints |
| `npm run build` | 19 pages, success |
| Gate and publish-check tests | 95 passed |
| HTTPS abnormal tests | 81 passed |
| Prompt injection tests | 51 passed |
| Evidence verification tests | 13 passed |
| Preview tests and `preview_artifact.py inspect` | 29 passed, RESULT: PASS (186 files) |
| Playwright, synthetic Preview, previously aborted part | 938 passed, 0 failed (the earlier 903 plus about 35 formerly NOT_EXECUTED checks) |

Not run: Safari, Firefox, physical devices, live Preview URL (NOT_EXECUTED); local-site Playwright 535 checks not repeated because `site/` has no change since that run (INFERENCE).

## 12. Independent review result

Independent semantic review v1 = APPROVED (reviewed commit `82ee9b7a2031c7f9ab539b6cb390f63b535f6957`; review file `.agents/tasks/task-phase1-technical-evidence-audit/2026-12-10-review-v1.md`).

The review of the earlier final acceptance audit that the old report left PENDING is recorded in `pending-resolution-supplement.md` (verdict APPROVED, reviewed commit `1b63374` by INFERENCE).

## 13. Residual issues

| Priority | Issue | Label |
|---|---|---|
| P0 | None known | VERIFIED at the checked depth |
| P1 | None open that blocks the candidate. The `GRANTED` permission of the three sources is not human-verified: publication stays blocked until a human confirms it (see P2 decision list) | VERIFIED |
| P2 | Terms of use for quoting and summarizing under the MIT-0 grant: human confirmation needed (UNKNOWN) | UNKNOWN |
| P2 | 4 + 6 claims with verbatim runs over 200 characters, not reworded | VERIFIED |
| P2 | 51 FACT claims only mechanically checked (`AI_TOKEN_CHECK`); no human fact check | VERIFIED |
| P2 | Full `run_gate` for the candidate NOT_EXECUTED | NOT_EXECUTED |
| P2 | Actual-agent prompt injection resistance NOT_EXECUTED | NOT_EXECUTED |
| P2 | CI for local commits NOT_EXECUTED until pushed | NOT_EXECUTED |
| P2 | 11 npm audit findings: conditional acceptance pending a human decision | INFERENCE |
| P3 | English analysis length above guideline (0.768 and 0.842) | VERIFIED |
| P3 | Deploy workflows on Node 20 actions; plan in WP8, not applied | VERIFIED |
| P3 | Trailing whitespace in generated candidate preview Markdown (`git diff --check`) | VERIFIED |
| P3 | Past review items 1 to 3 on `untrusted-url.test.ts` (vacuous pass risk, stale comment, narrow scheme coverage) still open | VERIFIED |
| P3 | Metrics 1, 2, 4 to 7 not measured; DNS, redirects not checked in the HTTPS rule | VERIFIED |

## 14. Final HEAD SHA

The SHA of the final reviewed commit of this branch is recorded below. HEAD before the WP9/WP10 documentation commit was `8a21562d1aed18780142dc2856d2e696f728bd4b`. Final HEAD (reviewed commit): `82ee9b7a2031c7f9ab539b6cb390f63b535f6957`. This docs-only follow-up commit, which records the SHA and the review result, sits on top of the reviewed commit.

## 15. Human final approval procedure

1. Check out the branch at the commit named in section 14. Run `python3 -m pytest -q tests/adp/test_adp_technical_evidence_audit.py` and confirm the hashes in section 8.
2. Confirm the terms of use for quoting and summarizing the three sources, and the `supplement_paths` allowlist widening.
3. Read the two English and two Japanese previews in `aidlc-candidate/preview/`. Open each pinned permalink, starting with exit code and Breaking items, then the `AI_TOKEN_CHECK` tier from `claim-audit.json`.
4. Decide the long verbatim runs and the English length: reword or accept.
5. Compare before and after (`before-after-diff.json`) and accept or reject each of the 6 edits and the 1 removal.
6. Decide the npm audit acceptance and the CI check: push the branch and read the CI result for the final commit.
7. If you approve, a person (not an agent) adds the `human_review` marker (`decision: APPROVED`, `reviewed_by`, `reviewed_at`, `reviewed_content_sha256`, `reviewed_record_sha256` equal to the record hash in section 8) and sets `review_status` in a separate pull request that creates `data/site-data/`. `publish-check` must then print PASSED. Any change to a claim changes the hash and requires a new marker.
8. Do not enable the Kiro official site source for this. Do not deploy before steps 1 to 7.

## 16. Self-evaluation

82 / 100.

- Strong: all required items implemented and tested; the 35 formerly unrun browser checks ran; labels kept strict; no gate was weakened; past Evidence untouched; every edit to a claim is traceable.
- Deductions: AI-only fact check by the author's own agent family, half of the FACT claims only mechanically checked (-8); no human review of terms of use, Japanese or facts (-4); prompt injection resistance of a real agent not tested (-3); full `run_gate` and CI for new commits not executed (-3).

## 17. GO / NO-GO for formal publication preparation

- **GO** to hand the candidate to a human for the review in section 15 (formal publication preparation). The candidate is consistent, verified at the depth stated, and not published.
- **NO-GO** for publication or deployment now: there is no human approval, the terms of use are unconfirmed, CI has not run on the latest commits, and the independent review (section 12) was an AI (agent) review, not human approval (APPROVED on reviewed commit `82ee9b7` for the first audit; the earlier review pending in the old report is recorded in `pending-resolution-supplement.md`).

This work stops and waits for the human final approval.
