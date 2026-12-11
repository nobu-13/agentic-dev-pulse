# WP4 stage 1 (deterministic preparation, v2.12.0)

No model was called and no analysis output was written. Run from `/projects/sandbox/agentic-dev-pulse` with `PYTHONPATH=src`. `CLI` = `python3 -m adp.cli`. `W` = `/projects/sandbox/adp-backfill-work`.

## Code change (committed, 1c663bf)

`backfill-run` had only `--batch-size`, no target selection (items sort by key, v2.12.0 is not first). Added `--version` (repeatable) to `backfill-run` (`select_batch`/`process_batch` `versions` argument) plus test `test_run_can_be_limited_to_requested_versions`. Full suite: 1305 passed.

## Commands and results

1. Snapshot (COMPLETE, from earlier step): `W/inventory/aidlc-inventory-snapshot.json`, sha256 `4bb07d976a7f1cc4528866f8fbf90075d6294684a93aba0b76eac6341a4b283b`.
2. `CLI backfill-init --work-dir W/backfill --i-am-a-human-starting-a-historical-backfill --snapshot W/inventory/aidlc-inventory-snapshot.json`
   -> `items=34 {"DETAILED": 16, "METADATA_ONLY": 7, "STANDARD": 11}`. All in-scope targets are in the state, so WP6 can reuse it.
3. `CLI backfill-run --work-dir W/backfill --i-am-a-human-starting-a-historical-backfill --snapshot <snapshot> --batch-size 1 --version v2.12.0`
   -> `processed=1 remaining=33`. v2.12.0 is PREPARED (tier DETAILED), the other 33 are PENDING. Work item: `W/backfill/items/v2.12.0/work-item.json`, fixed_commit `a278ff752ef08068e491adaebd191767e4e203d9`, input_sha256 `80c49fc0b96f4b738593d62650711aae0d10c9bf2ac8b77ef00b60433e4dd1f9`, section_sha256 `08a2a5723de4f8b5fd9113c9e55f3e0a7305408e773bccd6cc7fddda082e70bb`. State file sha256 (after run) `dba8fdb706be35bca60efc4c94d48eaabec15e4338b43bdae9a4af207133d01b`.
4. `CLI analyze-prepare --package aidlc --out W/wp4/work --local-enable --select aidlc-release-v2.12.0 --max-input-chars 40000 --data-dir W/wp4/empty-data`
   -> `state=COMPLETE selected=aidlc-release-v2.12.0`. Same options as the earlier pilot (local-enable, 40000 budget). Bundle `W/wp4/work/analysis-input/aidlc-release-v2.12.0.json`, sha256 `a08e47554276d26e7e23dcf799856b4622578fe1b399126cda2bfca886e89f70`. `pin_status PINNED`, `tag_commit_sha a278ff75...e4d` equal to the snapshot commit (VERIFIED by reading the bundle: also `changelog_section.commit_sha`). CHANGELOG lines 4-135 analyzed (37,365 chars), truncated false, no unanalyzed ranges, prompt_version `agentic-analysis-prompt/v3`.
5. `CLI dual-prepare --out W/wp4/work` -> `dual_run_id=dual-8972cff6f6a1 updates=1`. Manifest `W/wp4/work/dual-run-manifest.json` sha256 `0ce92b43154e68ff790f4340ceca4649ecdb9a1c94e3f8f96282963c62fce869` (runs A and B PLANNED).
6. `CLI dual-workspace --out W/wp4/work --root W/wp4/workspace --stage agents`
   - Agent A: `W/wp4/workspace/agent-A`, run_id `dual-8972cff6f6a1-a`
   - Agent B: `W/wp4/workspace/agent-B`, run_id `dual-8972cff6f6a1-b`
   - Both outside the git repo. Each holds INSTRUCTIONS.md, ROLE_BRIEF.md, WORKSPACE.json, agentic-analysis.schema.json, input/, worksheet/ (worksheet sha256 `646b4389f9f147cf10501dc6d39a4cb2260d94498db611e77460c3a3f8691bb1`, identical in both).
   - `input_sha256` for the output (WORKSPACE.json): `e04cfa853d0613014cd015e3582a344c45fd94a956c14b2fefcbb02ad8479407`.
7. Instruction check (VERIFIED): `docs/ops/agentic-analysis-instructions.md`, `agent-A/INSTRUCTIONS.md` and `agent-B/INSTRUCTIONS.md` all have sha256 `43f0d17ef407d36040581f13724704f4f96fe6db41819436abdd5f716bb92788` (repo HEAD 1c663bf, which does not change that file). Section M (line 214) already contains items 10 to 13 (own-wording explanations, reference range is not semantic coverage, MINOR reason, ja/en meaning), so the prompt's "sections B to H, J, M and O" already covers them. Template unchanged.
8. Prompts rendered from `docs/evidence/phase-1/dual-agent-optimization/prompts/agent-prompt.tmpl` (role, ws, uid, run_id substituted, uid `aidlc-release-v2.12.0`):
   - `W/wp4/prompts/v2.12.0-agent-A.md` sha256 `7d8d450af3d4c43ad649403b1166064f270733b998c97432feb2635128380292`
   - `W/wp4/prompts/v2.12.0-agent-B.md` sha256 `54c694621e8b7eb63f4c2e46ffdfd49944b7bfcf9018177ca8ecc89d32f19a79`

## Stage 2 (after A and B finished; each agent's output is `<ws>/output/aidlc-release-v2.12.0.json`)

```
cd /projects/sandbox/agentic-dev-pulse && export PYTHONPATH=src
W=/projects/sandbox/adp-backfill-work
python3 -m adp.cli dual-collect --out $W/wp4/work --root $W/wp4/workspace --role A
python3 -m adp.cli dual-register-run --out $W/wp4/work --role A --status COMPLETED --session-ref <label>
python3 -m adp.cli dual-collect --out $W/wp4/work --root $W/wp4/workspace --role B
python3 -m adp.cli dual-register-run --out $W/wp4/work --role B --status COMPLETED --session-ref <label>
python3 -m adp.cli dual-integration-prepare --out $W/wp4/work
python3 -m adp.cli dual-workspace --out $W/wp4/work --root $W/wp4/workspace --stage integration
```

Then render the Integration prompt from `docs/evidence/phase-1/dual-agent-optimization/prompts/integration.tmpl` (check its placeholders; the integration workspace is `$W/wp4/workspace/integration`) into `$W/wp4/prompts/v2.12.0-integration.md`. If an agent fails, use `--status FAILED --failure "<text>"`; a revision uses `--revision --reason "<text>"`.

## Stage 3 (after the Integration run)

```
python3 -m adp.cli dual-collect --out $W/wp4/work --root $W/wp4/workspace --role INTEGRATION
python3 -m adp.cli dual-register-run --out $W/wp4/work --role INTEGRATION --status COMPLETED --session-ref <label>
python3 -m adp.cli dual-ingest --package aidlc --out $W/wp4/work --local-enable --data-dir $W/wp4/empty-data
python3 -m adp.cli backfill-complete --work-dir $W/backfill --i-am-a-human-starting-a-historical-backfill --version v2.12.0 --out $W/wp4/work --agent-seconds <A+B+Integration reported seconds>
```

`backfill-complete` re-checks the commit and the CHANGELOG section hash and needs an accepted Gate result. Never set HUMAN_APPROVED, never write `data/site-data/`. Use `--credits` and `--credits-source` only if the platform reports credits (otherwise NOT_MEASURED).

## Open points

- Independence stays process-level only (same as the pilot). The agents' working directories are siblings under `W/wp4/workspace/`; the prompt forbids reading others.
- `W/wp4/empty-data` was never created (analyze-prepare tolerated the missing `--data-dir`, so no published items were excluded). Reuse the same `--data-dir` value in `dual-ingest`.
