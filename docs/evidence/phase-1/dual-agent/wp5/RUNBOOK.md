# WP5 runbook: AI-DLC v2.11.5 and v2.11.4 dual run

Work dir: /projects/sandbox/dual-wp5 (outside git). Repo: /projects/sandbox/agentic-dev-pulse, branch feat/phase1-autonomous-mvp. dual_run_id: dual-0624857991f1.
All commands: `cd /projects/sandbox/agentic-dev-pulse && export PYTHONPATH=src`.

## Updates (from dual-run-manifest.json, bundle hashes recomputed and equal)
| update_id | tag | fixed commit | input_sha256 |
|---|---|---|---|
| aidlc-release-v2.11.5 | v2.11.5 | 30d674ed196c7051222130ce344bf513c82eff2b | 5896ba6bd461686150970b034278a9c626dd1d73bb6278ff7dabc466dcaf6437 |
| aidlc-release-v2.11.4 | v2.11.4 | 61fdb122428d86b56b7e8d598787095f2c97d3e1 | 7828abffff6a1f29ef0ebe4b051c10b3713cb34dff885ef47249f13841110043 |

File SHA-256 of the bundle files: v2.11.5 ba6b558d70674621c7e82c5f3ee8dab7cab5ca0012c7b9b31f406fd76519b292, v2.11.4 6bbc3dc17c4b701c4ed778020f6cd407cd9af2989db41a63791be93c79601747.

## Roles
| Role | run_id | Prompt | May read | Must write |
|---|---|---|---|---|
| Agent A | dual-0624857991f1-a | /projects/sandbox/dual-wp5/prompts/agent-a.md | both `analysis-input/<id>.json`; instructions file sections B to H, J; `schemas/agentic-analysis.schema.json`; bundle-named official sources by REST GET at the pinned commit | `analysis-output-a/<id>.json` for both ids |
| Agent B | dual-0624857991f1-b | /projects/sandbox/dual-wp5/prompts/agent-b.md | same as A | `analysis-output-b/<id>.json` for both ids |
| Integration | dual-0624857991f1-integration | /projects/sandbox/dual-wp5/prompts/integration.md | both `integration-input/<id>.json`; instructions sections B to H, I, K, L; both schemas; bundle-named official sources | `integration-output/<id>.json` for both ids |

Give each role only its prompt file content. A and B must not be told about each other or about earlier analyses. None may read `plan.json`, `prepare-summary.json`, `dual-run-manifest.json`, docs/evidence or docs/design.

## Orchestrator steps
1. Start Agent A and Agent B as separate runs (no shared context). Record platform-visible run or session identifiers.
2. `python3 -m adp.cli dual-register-run --out /projects/sandbox/dual-wp5 --role A --status COMPLETED --session-ref <REF_A>` and the same for `--role B --session-ref <REF_B>`. Use `--status FAILED --failure TEXT` if a run failed.
3. `python3 -m adp.cli dual-integration-prepare --out /projects/sandbox/dual-wp5` (REFUSED builds nothing).
4. Start the Integration run with prompts/integration.md.
5. `python3 -m adp.cli dual-register-run --out /projects/sandbox/dual-wp5 --role INTEGRATION --status COMPLETED --session-ref <REF_I>`
6. `python3 -m adp.cli dual-ingest --package aidlc --out /projects/sandbox/dual-wp5 --local-enable` (add `--repo awslabs/aidlc-workflows` only if remote state should be read; exit 1 means at least one update refused).
7. Do not run `deliver --execute`. Do not set HUMAN_APPROVED. Do not write data/site-data/.

## Preparation record
- `analyze-prepare --package aidlc --out /projects/sandbox/dual-wp5 --local-enable --max-input-chars 40000 --select aidlc-release-v2.11.5 --select aidlc-release-v2.11.4`. `--local-enable` enables the ELIGIBLE aidlc sources (git-files, release-meta, tags) in memory only, as r2 did. sources.json is unchanged. Disabled and unused: aidlc-release-notes, aidlc-pages, aidlc-github-atom, aidlc-third-party. `release_notes_body_used` is false in both bundles.
- No `--supplement` was passed. The r2 supplements were chosen after the r2 analysis (line ranges target claims it found), so reusing them would leak r2 into the bundles. The agents still have the CHANGELOG section in the bundle and may read allowed paths by REST GET.
- Then `dual-prepare --out /projects/sandbox/dual-wp5`.
