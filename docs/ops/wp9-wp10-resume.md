# WP9/WP10 resume: deliver Kiro `kiro-tag-v0.16.0` without re-analysis

Status: the Pilot 2 (run c, revision R1) analysis of `kiro-tag-v0.16.0` is persisted in the existing committed run-state store. No new store or ledger was added.

## What is persisted

`evidence/runs/kiro/kiro-tag-v0.16.0/65f28d9e/` (`65f28d9e` is the first 8 hex digits of the candidate content hash `65f28d9e199bea0e6bff43a03f2e32e56e4ae5163f814a743aebc20dec6155a5`). It was copied unchanged from `state-r1` of the Pilot 2 run (the output of `run-state-persist`, stage `INGESTED`, `human_approved: false`) and checked offline:

```
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src python3 -m adp.cli run-state-verify --package kiro --state-root evidence/runs
```

Files: `input-manifest.json`, `agent-A-output.json`, `agent-B-output.json`, `integration-output.json` (revision 1), `record.json`, `gate-result.json`, `review-digest.json`, `state.json`. The record is REVIEW_REQUIRED; the Candidate Gate verdict is REVIEW (no BLOCK). Nothing here is a human approval.

## Why delivery was not executed

`deliver --execute` was refused once with `DELIVERY_GATE_BLOCKED HEAD_NOT_REMOTE_MAIN_TIP` because the branch HEAD is not the remote main tip. Nothing was written. Delivery can run only from a checkout whose HEAD is `origin/main`, so it has to wait until the branch is merged.

## Resume after the branch is merged

`deliver` also needs an ingest output directory (`--out`, with the prepared data and site-data). That directory is not committed (bundles hold source excerpts). It is rebuilt from the persisted state without a model call. Use a fresh work directory `$W`, a clone at `origin/main`, and the plan of the run (`plan.json` with the candidate `kiro-tag-v0.16.0`, content hash above, `record_content_sha256` as in the Pilot 2 `kiro-plan.json`):

```
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src
U=kiro-tag-v0.16.0; R=$W/analyze-r1
# 1. rebuild the Input Bundle from the manifest and the official source at the pinned commit (network read of the Contents API)
python3 -m adp.cli manifest-rebuild ...   # see --help; manifest: evidence/runs/kiro/$U/65f28d9e/input-manifest.json, output $R/analysis-input/$U.json
# 2. register the stored outputs (no model call)
python3 -m adp.cli run-state-restore --package kiro --update-id $U --plan $W/kiro-plan.json --out $R --state-root evidence/runs
# 3. verify and ingest the dual outputs (dual-ingest), then check the Candidate Gate result equals evidence/runs/kiro/$U/65f28d9e/gate-result.json
# 4. delivery dry run, then execute (one command each)
python3 -m adp.cli deliver --package kiro --out $R --repo nobu-13/agentic-dev-pulse --manual-run --expect-dual \
  --state-keys-plan $W/kiro-plan.json --state-dir evidence/runs
ADP_ENABLE_REMOTE_WRITES=1 python3 -m adp.cli deliver ... --execute
```

Stop on any exit other than 0, any hash mismatch (`STOP_STATE_STALE`) or any REFUSED item. The `dual-ingest` flags and `manifest-rebuild` flags are in `python3 -m adp.cli <cmd> --help` and in `docs/ops/scheduled-run-state.md`. The Human gate and the Publication Gate are unchanged: the Draft PR needs a human review before merge.

## Verification status

- `run-state-verify` on `evidence/runs`: PASSED.
- Delivery dry run read from `evidence/runs` with a copy of the Pilot 2 ingest directory: in this sandbox the remote published-state read failed (`BAD_REPO_OR_REF`, no GitHub access), so the dry run was not reproduced here. The Pilot 2 dry run itself (state-dir `state-r1`, same bytes) was `DRY_RUN_OK`, branch `adp/kiro-tag-v0.16.0/65f28d9e`, 11 files.
