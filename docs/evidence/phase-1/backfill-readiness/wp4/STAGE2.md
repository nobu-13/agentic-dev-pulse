
# WP4 stage 2 (v2.12.0)

Agent-reported: A 2026-12-11T00:24:07Z to 00:28:56Z; B 00:24:15Z to 00:28:19Z. Orchestrator wall stamps for parallel A+B block: 00:23:57Z to 00:29:04Z. Model UNKNOWN. Invocation type subagent_coder.
Notes reported by agents: A read a platform tool-output spill file of its own command; B ran a stray `mkdir -p /tmp/x`.

Output hashes before collect:
```
5d62cccc8dee03ced26bf418ae994090323d22bec6b15ba4d7818fcf6a55d359  /projects/sandbox/adp-backfill-work/wp4/workspace/agent-A/output/aidlc-release-v2.12.0.json
8c69683958f7003a756e7ab2495e7e6fcb7deda549e9197f44995366e9c6ec4e  /projects/sandbox/adp-backfill-work/wp4/workspace/agent-B/output/aidlc-release-v2.12.0.json
```
$ python3 -m adp.cli dual-collect --out /projects/sandbox/adp-backfill-work/wp4/work --root /projects/sandbox/adp-backfill-work/wp4/workspace --role A
```
{
  "role": "A",
  "copied": [
    "aidlc-release-v2.12.0"
  ],
  "audit": "no problems",
  "label": "technical audit of the directory; it does not prove that the agent read nothing else"
}
(exit 0)
```
$ python3 -m adp.cli dual-register-run --out /projects/sandbox/adp-backfill-work/wp4/work --role A --status COMPLETED --session-ref subagent_coder-A-v2.12.0
```
dual-register-run run_id=dual-8972cff6f6a1-a status=COMPLETED
(exit 0)
```
$ python3 -m adp.cli dual-collect --out /projects/sandbox/adp-backfill-work/wp4/work --root /projects/sandbox/adp-backfill-work/wp4/workspace --role B
```
{
  "role": "B",
  "copied": [
    "aidlc-release-v2.12.0"
  ],
  "audit": "no problems",
  "label": "technical audit of the directory; it does not prove that the agent read nothing else"
}
(exit 0)
```
$ python3 -m adp.cli dual-register-run --out /projects/sandbox/adp-backfill-work/wp4/work --role B --status COMPLETED --session-ref subagent_coder-B-v2.12.0
```
dual-register-run run_id=dual-8972cff6f6a1-b status=COMPLETED
(exit 0)
```
$ python3 -m adp.cli dual-integration-prepare --out /projects/sandbox/adp-backfill-work/wp4/work
```
dual-integration-prepare update_id=aidlc-release-v2.12.0 result=READY
(exit 0)
```
$ python3 -m adp.cli dual-workspace --out /projects/sandbox/adp-backfill-work/wp4/work --root /projects/sandbox/adp-backfill-work/wp4/workspace --stage integration
```
{
  "role": "INTEGRATION",
  "dir": "/projects/sandbox/adp-backfill-work/wp4/workspace/integration",
  "files": [
    "INSTRUCTIONS.md",
    "agentic-analysis.schema.json",
    "dual-integration.schema.json",
    "input/aidlc-release-v2.12.0.json",
    "worksheet/aidlc-release-v2.12.0.json"
  ],
  "run_id": "dual-8972cff6f6a1-integration"
}
(exit 0)
```

Integration workspace: /projects/sandbox/adp-backfill-work/wp4/workspace/integration (run_id dual-8972cff6f6a1-integration)
Integration prompt: /projects/sandbox/adp-backfill-work/wp4/prompts/v2.12.0-integration.md sha256 679237b4bcace92fd5ce6b018c8675b0fb5721d8efdfdf4396c2424e44eb7436 (rendered from integration.tmpl; version, ws, uid, run_id substituted; {{ }} unescaped to braces; no placeholders left)

Hashes after collect:
```
43f0d17ef407d36040581f13724704f4f96fe6db41819436abdd5f716bb92788  /projects/sandbox/adp-backfill-work/wp4/workspace/integration/INSTRUCTIONS.md
da65ce831e432de31b54b6440dbcff49bcc67b0ac39ef573337c00935aa0eb4e  /projects/sandbox/adp-backfill-work/wp4/workspace/integration/WORKSPACE.json
2a3c7cb14c2c35b54c503f3c2fa351258c298ea49b33b9a422acd696d2cef634  /projects/sandbox/adp-backfill-work/wp4/workspace/integration/input/aidlc-release-v2.12.0.json
5d62cccc8dee03ced26bf418ae994090323d22bec6b15ba4d7818fcf6a55d359  /projects/sandbox/adp-backfill-work/wp4/workspace/agent-A/output/aidlc-release-v2.12.0.json
8c69683958f7003a756e7ab2495e7e6fcb7deda549e9197f44995366e9c6ec4e  /projects/sandbox/adp-backfill-work/wp4/workspace/agent-B/output/aidlc-release-v2.12.0.json
```

Note: dual-register-run has no option for agent-reported times; they are recorded only here.

## Stage 3 commands (after the Integration run)
```
cd /projects/sandbox/agentic-dev-pulse && export PYTHONPATH=src
W=/projects/sandbox/adp-backfill-work
python3 -m adp.cli dual-collect --out $W/wp4/work --root $W/wp4/workspace --role INTEGRATION
python3 -m adp.cli dual-register-run --out $W/wp4/work --role INTEGRATION --status COMPLETED --session-ref <label>
python3 -m adp.cli dual-ingest --package aidlc --out $W/wp4/work --local-enable --data-dir $W/wp4/empty-data
python3 -m adp.cli backfill-complete --work-dir $W/backfill --i-am-a-human-starting-a-historical-backfill --version v2.12.0 --out $W/wp4/work --agent-seconds <A+B+Integration reported seconds>
```
