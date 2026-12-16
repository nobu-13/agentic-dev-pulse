# Finding adjudication

Per-finding results: `docs/evidence/phase-1.1/content-quality-hardening/unified-findings.json` (530 entries, JA-001 to JA-310 and EN-001 to EN-220, each once). Matrix and counts: `remediation-matrix.json`. Generator: `scripts/phase1_1_adjudicate.py write` (reads the private audit texts and scratch builds), offline check: `scripts/phase1_1_adjudicate.py check`. Tests: `tests/adp/test_phase1_1_adjudication.py`.

Round WP1 (recovery) replaces the earlier state in which 527 findings were `UNVERIFIABLE` / `DEFERRED` because the audit texts were not on disk. The texts are now parsed (`audit-parse-result.json`, private repo commit `d11db4f`), and every finding was re-checked. No finding is `UNVERIFIABLE`. Nothing is `VERIFIED_FIXED`: that needs an independent re-audit.

## Method

Each check was run, not copied from earlier status text.

1. Wording presence. The wording the audit quotes as current is looked for, ignoring whitespace (and backticks and asterisks, except for raw-Markdown findings), in the rendered text of three local builds: (a) the audited commit `e2aea21` with published data, (b) HEAD with published data, (c) HEAD with the WP9 candidates (`scripts/phase1_1_review_build.py`). `git diff e2aea21 HEAD -- data/site-data` is empty, so a change between (a) and (b) comes from code and a change between (b) and (c) comes from candidate content. Builds are scratch, not committed.
2. Page probes for findings whose wording is a composite: status panel direct-impact count (AWS badge findings), the approval line on Metadata-only pages, empty sections and duplicate table of contents, the related-updates list, `section-line` locators, tag-status evidence references, glossary coverage of named terms.
3. Dedicated probes (`finding-probes.json`): headless Chrome 151 on the audited and current builds for EN-001 (search term in the address, stub tag), JA-007 (consent banner overlap), JA-010 (list order), JA-012 (tap targets under 24 px: 316 at the audit, 20 now); file checks for JA-008, EN-108, EN-217; `phase1_1_ja013_verify.py` for JA-013.
4. Upstream evidence. English quotes in the audit's evidence field are searched in the pinned upstream commit (`CHANGELOG.md` first, then files the audit names) and in the GitHub release body. 284 findings carry quotes that all reproduce; the per-finding count is in `evidence`.
5. Source scope. The enabled endpoint is `contents/CHANGELOG.md` at the pinned commit (`sources.json`, `aidlc-git-files`). A finding whose correction needs text that exists only in another file, another commit's diff or a release body exceeds the existing permission (`aidlc-release-notes` is UNCONFIRMED, decision H-1) and is `HUMAN_DECISION_REQUIRED`.

Category and summary come from keyword rules over the audit's problem statement (`TAGS` in the generator). They name the kind of problem and are not a diagnosis. The audit text is not copied: summaries are generated labels, and the only text taken from the audit is the short English location pointer already in `audit-parse-result.json`.

## Verdicts

| Verdict | Meaning | adjudication / final_status | Count |
|---|---|---|---|
| FIXED_IN_CODE | defect present at `e2aea21`, absent from the HEAD official build | CONFIRMED / FIXED | 53 |
| FIXED_IN_DOCS | documentation and test fix, approved evidence unchanged | CONFIRMED / FIXED | 1 |
| FIXED_IN_CANDIDATE | defect present in the official build, absent from the candidate review build. Not published; needs human approval | CONFIRMED / DEFERRED | 111 |
| HUMAN_DECISION_REQUIRED | fix needs a source outside the existing permission, or a cookie consent change | PARTIALLY_CONFIRMED / HUMAN_DECISION_REQUIRED | 19 |
| OPEN | defect still present in the current official and candidate builds, or only partly removed | CONFIRMED or PARTIALLY_CONFIRMED / DEFERRED | 346 |
| NOT_REPRODUCED | defect not present at the audited build | NOT_CONFIRMED / NOT_APPLICABLE | 0 |
| JUSTIFIED | audit premise correct but the current text is kept for a stated reason | PARTIALLY_CONFIRMED / NOT_APPLICABLE | 0 |
| Total | | | 530 |

EN-001 is `FIXED_IN_CODE` with adjudication `PARTIALLY_CONFIRMED`: the precondition (search term kept in the address) is reproduced at `e2aea21` and gone at HEAD, but the real Google tag was not run. OPEN entries without a verbatim anchor (39) are `PARTIALLY_CONFIRMED`; their premise was checked only against upstream quotes.

Owners of unresolved findings: FIXED_IN_CANDIDATE FEAT-004: 111; HUMAN_DECISION_REQUIRED HUMAN: 19; OPEN FEAT-004: 331; OPEN UNASSIGNED: 15.

| Severity | FIXED_IN_CODE | FIXED_IN_DOCS | FIXED_IN_CANDIDATE | HUMAN_DECISION_REQUIRED | OPEN |
|---|---|---|---|---|---|
| HIGH | 1 | 0 | 19 | 5 | 0 |
| MEDIUM | 21 | 0 | 69 | 12 | 178 |
| LOW | 31 | 1 | 21 | 1 | 153 |
| SUGGESTION | 0 | 0 | 2 | 1 | 15 |

## Unresolved findings

### HUMAN_DECISION_REQUIRED (19)

| Finding | Severity | Reason |
|---|---|---|
| JA-007 | LOW | Consent banner covers 8 text elements of the first viewport in both builds. Changing cookie consent needs a human |
| JA-015 | HIGH | Fix needs text from a file, commit diff or release body the audit names, outside `contents/CHANGELOG.md` (H-1) |
| JA-026 | HIGH | Fix needs text from another file at the pinned commit, outside `contents/CHANGELOG.md` (H-1) |
| JA-030 | MEDIUM | Fix needs text from a file, commit diff or release body the audit names, outside `contents/CHANGELOG.md` (H-1) |
| JA-034 | HIGH | Fix needs text from another file at the pinned commit, outside `contents/CHANGELOG.md` (H-1) |
| JA-036 | MEDIUM | Fix needs text from a file, commit diff or release body the audit names, outside `contents/CHANGELOG.md` (H-1) |
| EN-004 | HIGH | Fix needs text from a file, commit diff or release body the audit names, outside `contents/CHANGELOG.md` (H-1) |
| EN-005 | HIGH | Fix needs text from the GitHub release body, outside `contents/CHANGELOG.md` (H-1) |
| EN-017 | MEDIUM | Fix needs text from a file, commit diff or release body the audit names, outside `contents/CHANGELOG.md` (H-1) |
| EN-018 | MEDIUM | Fix needs text from a file, commit diff or release body the audit names, outside `contents/CHANGELOG.md` (H-1) |
| EN-019 | MEDIUM | Fix needs text from another file at the pinned commit, outside `contents/CHANGELOG.md` (H-1) |
| EN-020 | MEDIUM | Fix needs text from another file at the pinned commit, outside `contents/CHANGELOG.md` (H-1) |
| EN-022 | MEDIUM | Fix needs text from another file at the pinned commit, outside `contents/CHANGELOG.md` (H-1) |
| EN-023 | MEDIUM | Fix needs text from another file at the pinned commit, outside `contents/CHANGELOG.md` (H-1) |
| EN-025 | MEDIUM | Fix needs text from a file, commit diff or release body the audit names, outside `contents/CHANGELOG.md` (H-1) |
| EN-030 | MEDIUM | Fix needs text from the GitHub release body, outside `contents/CHANGELOG.md` (H-1) |
| EN-080 | MEDIUM | Fix needs text from the GitHub release body, outside `contents/CHANGELOG.md` (H-1) |
| EN-085 | MEDIUM | Fix needs text from a file, commit diff or release body the audit names, outside `contents/CHANGELOG.md` (H-1) |
| EN-220 | SUGGESTION | Fix needs text from a file, commit diff or release body the audit names, outside `contents/CHANGELOG.md` (H-1) |

### OPEN, no owning feature in this task (15)

Renderer or site items that FEAT-003, FEAT-004 and FEAT-005 do not change. They stay open and are listed for the human reviewer.

| Finding | Category | Reason |
|---|---|---|
| JA-008 | english_residue | The site has one 404 page; its title and navigation are English in both builds and it carries one Japanese sentence. A Japanese 404 under /ja/ needs a GitHub Pages routing change that no feature of this task makes |
| JA-010 | ui_layout | The 10 tag-only versions still sort after v0.1.0 in the default newest-first list in the current build, and the list has no date-unknown label |
| JA-012 | ui_layout | Small tap targets fell from 316 to 20 under 24 px (RM-06), so most of the measured defect is fixed, but 20 remain and the title can still break inside a word (overflow-wrap: anywhere, 2 lines in both builds). Remaining p |
| JA-070 | related_links | 1 of 2 quoted segments are replaced in the candidate, the rest remain in both builds |
| JA-078 | evidence_label | the quoted wording is present at the audited build, the official build and the candidate review build |
| JA-096 | evidence_label | the quoted wording is present at the audited build, the official build and the candidate review build |
| JA-130 | raw_markdown | 1 of 2 quoted segments are gone from the current official build, the rest remain; the audit's upstream evidence reproduces at the pinned commit (1 of 1 quotes) |
| JA-214 | evidence_label | the audit's 'current wording' is a description or a composite of separate elements, so no verbatim anchor exists in any build; the finding is classified from its problem statement only and is not re-measured |
| JA-242 | evidence_label | the quoted wording is present at the audited build, the official build and the candidate review build |
| JA-293 | evidence_label | 1 of 2 quoted segments are gone from the current official build, the rest remain |
| EN-100 | evidence_label | the quoted wording is present at the audited build, the official build and the candidate review build |
| EN-109 | evidence_label | the audit's 'current wording' is a description or a composite of separate elements, so no verbatim anchor exists in any build; the finding is classified from its problem statement only and is not re-measured |
| EN-156 | raw_markdown | the quoted wording is present at the audited build, the official build and the candidate review build; the audit's upstream evidence reproduces at the pinned commit (1 of 1 quotes) |
| EN-181 | ui_layout | the quoted wording is present at the audited build, the official build and the candidate review build |
| EN-217 | ui_layout | Neither build writes robots.txt or a sitemap for the official site (astro.config writes robots.txt only for the preview). Adding them changes what is published and no feature of this task does it |

### OPEN or FIXED_IN_CANDIDATE, owner FEAT-004 (442)

Content findings. FEAT-004 re-checks the candidate replacements (meaning, conditions, safety) and works the open ones. Grouped by category; the reason per finding is in `unified-findings.json`.

| Category | FIXED_IN_CANDIDATE | OPEN |
|---|---|---|
| other | JA-040, JA-105, JA-132, JA-138, JA-144, JA-162, EN-040, EN-061, EN-074, EN-076, EN-078, EN-199 | JA-006, JA-009, JA-024, JA-027, JA-038, JA-045, JA-051, JA-054, JA-055, JA-067, JA-072, JA-076, JA-079, JA-100, JA-103, JA-119, JA-123, JA-136, JA-141, JA-143, JA-151, JA-153, JA-167, JA-181, JA-193, JA-199, JA-208, JA-223, JA-224, JA-226, JA-227, JA-232, JA-239, JA-241, JA-250, JA-258, JA-261, JA-262, JA-263, JA-266, JA-269, JA-277, JA-278, JA-281, JA-285, JA-298, JA-302, JA-305, JA-306, EN-009, EN-031, EN-045, EN-058, EN-071, EN-073, EN-075, EN-077, EN-104, EN-105, EN-127, EN-129, EN-140, EN-148, EN-151, EN-154, EN-157, EN-163, EN-164, EN-166, EN-167, EN-169, EN-170, EN-171, EN-173, EN-177, EN-185, EN-189, EN-194, EN-204, EN-208, EN-212 |
| dropped_condition | JA-069, JA-075, JA-088, JA-180, JA-196, JA-201, JA-203, JA-205, JA-206, JA-209, JA-213, JA-228, JA-236, JA-268, JA-275, JA-287, JA-288, EN-068, EN-092 | JA-019, JA-050, JA-059, JA-060, JA-080, JA-085, JA-099, JA-101, JA-118, JA-137, JA-139, JA-172, JA-188, JA-194, JA-210, JA-211, JA-217, JA-218, JA-220, JA-221, JA-222, JA-231, JA-233, JA-240, JA-248, JA-249, JA-253, JA-254, JA-257, JA-260, JA-272, JA-294, JA-295, JA-297, JA-308, JA-310, EN-035, EN-036, EN-039, EN-044, EN-047, EN-048, EN-056, EN-063, EN-065, EN-067, EN-144, EN-146, EN-150, EN-158, EN-159, EN-160, EN-165, EN-172 |
| ambiguity | JA-066, JA-074, JA-146, JA-176, JA-212, JA-234, JA-265, EN-131, EN-168 | JA-016, JA-043, JA-057, JA-068, JA-077, JA-081, JA-082, JA-094, JA-104, JA-108, JA-110, JA-124, JA-125, JA-126, JA-147, JA-148, JA-155, JA-160, JA-177, JA-204, JA-207, JA-219, JA-284, JA-296, EN-007, EN-054, EN-060, EN-066, EN-174, EN-178, EN-183, EN-187, EN-191, EN-196, EN-201, EN-206, EN-210, EN-215 |
| jargon | JA-018, JA-053, JA-102, JA-159, JA-235, EN-028, EN-203 | JA-023, JA-031, JA-042, JA-046, JA-047, JA-056, JA-061, JA-071, JA-087, JA-092, JA-120, JA-135, JA-140, JA-175, JA-215, JA-225, JA-252, JA-271, EN-008, EN-033, EN-049, EN-082, EN-084, EN-089, EN-090, EN-091, EN-093, EN-095, EN-097, EN-099, EN-101, EN-103, EN-106, EN-107, EN-124, EN-126, EN-130, EN-153, EN-180 |
| omission | JA-173, JA-186, JA-191, JA-195, EN-079, EN-086, EN-134 | JA-017, JA-033, JA-035, JA-048, JA-097, JA-115, JA-116, JA-122, JA-128, JA-149, JA-152, JA-216, JA-255, JA-267, JA-274, JA-280, JA-286, JA-309, EN-041, EN-043, EN-046, EN-050, EN-064, EN-088, EN-096, EN-102, EN-137, EN-141, EN-142, EN-143, EN-145, EN-213, EN-218 |
| safety_condition | JA-052, JA-058, JA-093, JA-107, JA-117, JA-121, JA-133, JA-165, JA-174, JA-178, JA-189, JA-276, JA-299, JA-303, EN-034, EN-070, EN-072, EN-136, EN-193 | JA-158, JA-179, JA-184, JA-273, JA-282, JA-300, EN-032, EN-037, EN-038, EN-042, EN-059, EN-069 |
| claim_structure | JA-283 | JA-032, JA-083, JA-109, JA-131, JA-134, JA-163, JA-183, JA-187, JA-190, JA-237, JA-279, JA-301, EN-029, EN-053, EN-111, EN-113, EN-115, EN-117, EN-119, EN-121, EN-123, EN-132, EN-152, EN-219 |
| aws_class | JA-014, JA-020, JA-073, JA-086, JA-111, JA-145, JA-150, JA-161, JA-182, JA-245, EN-002, EN-003, EN-051, EN-052, EN-081, EN-133, EN-138, EN-149 | JA-095, JA-292 |
| fact_label | JA-127, JA-185, EN-026, EN-083, EN-155 | JA-022, JA-084, JA-090, JA-098, JA-202, JA-251, JA-259, JA-264, EN-021, EN-027, EN-055, EN-057, EN-087, EN-094 |
| english_residue | JA-001, JA-021, JA-037, JA-039, JA-062, JA-091, JA-106, JA-129, JA-156, JA-168, JA-197, JA-244, JA-289 | JA-192 |
| translation | - | JA-005, JA-029, JA-089, JA-154, JA-166, JA-238, JA-243, JA-270, JA-304, EN-006, EN-024, EN-098, EN-161, EN-198 |
| evidence_label | - | EN-176, EN-182, EN-186, EN-190, EN-195, EN-200, EN-205, EN-209, EN-214 |
| metadata_only | - | JA-002, EN-010, EN-011, EN-012, EN-013, EN-014, EN-015, EN-016 |
| version_scope | JA-112 | JA-028 |
| status_line | - | JA-157 |

AWS impact badge: JA-014, JA-020, JA-145, JA-161, JA-245, EN-002, EN-003 and EN-051 show a direct-impact count of 1 in the audited and official builds and 0 in the candidate build (the 5 class proposals, v0.1.7, v0.1.8, v2.9.0, v2.10.0, v2.11.4). JA-073 (v2.1.5) keeps 1 in the candidate because that proposal was withdrawn in round 1. FEAT-004 decides the classes with a human.

## Limits

- A verbatim match decides presence, not meaning. A sentence that was reworded but still carries the defect counts as gone; `FIXED_IN_CANDIDATE` and the renderer-recomposed content items therefore need FEAT-004's semantic check and the independent re-audit.
- Content findings whose quoted wording disappeared from the official build only because the renderer recomposed the text stay OPEN (owner FEAT-004): official data did not change.
- Keyword categories can be wrong for an individual finding. They do not affect the verdict except through the probes they select.
- Upstream quote search found all quotes for 284 findings; for the rest the quotes are Japanese paraphrases, truncated, or come from commands (`gh release view`) whose output for old releases was not re-fetched. A non-reproduced quote is recorded, not used to reject a finding.
- The real Google tag, CI and any live check were not run (NOT_EXECUTED).

## History

### JA-013 vs EN 660/660 (range_sha256, v2.11.5 r1)

Round 0: NOT_REPRODUCED for the published record (verify-refs, 64 MATCH). Round 2: CONFIRMED as a reproducibility and documentation defect: the stored value drops blank line L7, a plain LF join does not. Round 3 (`ja-013-verification-r3.md`): SPEC_DOCUMENTATION_GAP, not an evidence integrity violation. WP1: `FIXED_IN_DOCS`. `range-sha256-definition.md` now also states that CRLF and lone CR are folded into LF before splitting, and that one hash can match several ranges (L5-L8, L5-L9, L6-L8, L6-L9), so `line_start` and `line_end` bind the range. Both points are pinned by `tests/adp/test_adp_phase11_range_hash_definition.py`. Approved evidence unchanged.

### FEAT-004 pass 2

Implementer pass, not an independent review. It worked the 25 HIGH findings that were not FIXED_IN_CODE first, then the safety condition, AWS framing and Japanese-with-English findings, then the findings whose root is a renderer or shared text. Verdicts changed only where a measurement or a reading backs it, in `feat004-pass2.json` (read by `scripts/phase1_1_adjudicate.py` like `finding-probes.json`). Result: 55 findings changed from OPEN (43 to FIXED_IN_CANDIDATE, 12 to FIXED_IN_CODE); all 8 HIGH that were OPEN are now FIXED_IN_CANDIDATE, no HIGH finding is OPEN, and 5 HIGH stay HUMAN_DECISION_REQUIRED. The earlier FIXED_IN_CANDIDATE verdict of JA-195 came from a quote match that missed the text; the candidate now carries the fix. JA-157 and JA-192 are partly answered and stay OPEN. The 12 FIXED_IN_CODE items are renderer or shared-text items (status line, analysis note, AWS header) that the keyword rules had left OPEN because the quoted wording did not match; their markers were counted on three builds (audited, official, candidate).

### Earlier rounds

Round 6 and earlier independent review findings (prefixes F-, O-, P-, R-, X-) are separate from the 530 audit findings and keep their statuses in `independent-review-response-r1.md` to `-r6.md`. The v0.1.5 later-section question (EN r5) stays NOT_CONFIRMED with evidence in `v0.1.5-changelog-evidence.json`.

### Other cross-audit topics

| Topic | State |
| --- | --- |
| Preview workflow | `deploy-preview-pages.yml` is manual (`workflow_dispatch`, confirm string). No audit finding asks for it to be automatic |
| Branch protection vs ruleset | Classic branch protection returns 404; ruleset `main-human-gate` is active. Settings not touched |
| Scheduled task environment | Not inspectable by agents. NOT_EXECUTED |
| Claim count difference (JA about 1,300 vs EN 1,147) | The JA report counts claims approximately; the EN count equals the claims in `data/site-data`. Not a finding |
