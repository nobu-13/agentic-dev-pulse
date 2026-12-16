# Phase 1.1 Kiro Crew semantic regeneration run

Status: CANDIDATES ONLY. Every record under `docs/ops/phase-1.1-crew-candidates/` is `CANDIDATE_UNAPPROVED`. The approved 34 records,
`data/`, `docs/evidence/`, `docs/design/phase-1.1/`, `sources.json`, the Quality Gate and the tests are unchanged. Nothing was pushed.
This run prepares the final independent acceptance audit; it is not that audit and declares no acceptance.

Base: PR #19 HEAD `cdfc918f0719ef72d7c42dd640553851d1e73ab5` (main `e2aea21`, Phase 2 `2b78fb6`).

## Method

| Step | Who | Input | Output |
|---|---|---|---|
| Independent analysis A | subagent runs, server-selected model ("Auto") | pinned CHANGELOG section only | per-unit analysis (kept outside the repository) |
| Independent analysis B | subagent runs, `deepseek-3.2` | pinned CHANGELOG section only | same |
| Integration | separate runs ("Auto") | source, A, B, the claim packages, finding detail | language-neutral semantic structure (outside the repository) |
| Japanese / English editors | separate runs per language ("Auto") | semantic structure and source only, never the other language | per-language text |
| Assembly | `adp.revision_contract.generate_revision` (generation path `AGENT_GENERATED`) | the three agent outputs, bound by sha256 to recorded run ids | `record.candidate.json`, `revision.json`, `gate-result.json` |
| Technical / security review | separate runs ("Auto") | candidate and source only | `review.json` per update |
| Quality assessment | separate blind runs ("Auto") | two unlabeled versions and the source | `quality-assessment.crew.json` |

Independence limits: analysis A, integration, editors and reviewers may share a model family (the server chose the model and did not
report it). Only analysis B is a different family. Analysis B was incomplete for some sections (split into line chunks; about 42 lines of
v2.12.0 were not covered after two failures); the integration records those claims as `A_ONLY` and decided them from the lines.
The integration read the private finding detail; a 40-character overlap scan against the private audits found 15 entries with shared
wording, which the editors rephrased (remaining overlaps are CHANGELOG identifiers and commands).

FAIL handling: each review FAIL went back once (structure to the integration, text to the editors). Items still FAIL after the second
review round are listed in `index.json` `open_review_fails` and are for a human.

## Results

- 27 candidates, 1214 claims (902 FACT, 160 INFERENCE, 152 UNKNOWN). Candidate Gate: 27 REVIEW, 0 BLOCK.
- Japanese plain-form sentences in claim text: 1615 before, 0 after (`adp.ja_register`). INFERENCE without a Japanese basis: 0.
  FACT without evidence: 0. UNKNOWN without a reason: 0.
- Final review: technical PASS 1295, PASS_WITH_NOTE 168, FAIL 5; security PASS 1354, PASS_WITH_NOTE 94, FAIL 7.
  `independent_verification` VERIFIED (crew-internal) for the 20 updates with no FAIL, PENDING for 7.
- Evidence: every reference of every candidate recomputed by the security reviewer (pinned commit and blob, `range_sha256`,
  `quote_sha256`): no mismatch.
- Findings: `finding-status.crew.json` (68 tracked findings) and `finding-map-530.crew.json` (530 original IDs). No finding is
  `INDEPENDENTLY_VERIFIED`; that state is for the final audit. `docs/ops/phase-1.1-semantic/finding-status.json` is not changed.
- Quality (reference only, blind, before vs after, existing 100-point contract): JA 81.9 to 89.9, EN 87.0 to 91.1 (means of 27).
  The 95-point re-audit score stays NOT_EXECUTED.

## Known gate gap

`claims[].contextual.reasoning` and `assumed_aws_context` must be strings for the site, but the Candidate Gate accepted one-item lists.
The crew assembler normalizes them and the crew lint rejects other shapes. The gate itself is not changed by this run.
