import json
W5="docs/evidence/phase-1/dual-agent/wp5/"
D="docs/evidence/phase-1/dual-agent-optimization/pilot/"
def pil(v):
    return {"bundle":D+v+"/analysis-input/aidlc-release-%s.json"%v,"a":D+v+"/analysis-output-a/aidlc-release-%s.json"%v,"b":D+v+"/analysis-output-b/aidlc-release-%s.json"%v,
            "integration":D+v+"/integration-output/aidlc-release-%s.json"%v,"ingest_record":D+v+"/record/aidlc-release-%s.json"%v}
def base(v):
    u="aidlc-release-%s.json"%v
    return {"bundle":W5+"analysis-input/"+u,"a":W5+"analysis-output-a/"+u,"b":W5+"analysis-output-b/"+u,"integration":W5+"integration-output/"+u}
cfg={"base":".","runs":[
 dict(label="WP5 baseline v2.11.5",kind="BASELINE_WP5",version="v2.11.5",agent_runs="5 for two versions (A, B, A revision, B revision, Integration); shared with v2.11.4",**base("v2.11.5")),
 dict(label="WP5 baseline v2.11.4",kind="BASELINE_WP5",version="v2.11.4",agent_runs="shared with v2.11.5",**base("v2.11.4")),
 dict(label="Pilot v2.12.0 (DETAILED)",kind="PILOT",version="v2.12.0",agent_runs=3,
   timing={"A":{"start":"2026-12-10T08:57:52Z","end":"2026-12-10T09:01:12Z","seconds":200,"source":"REPORTED by the agent (date -u)"},
           "B":{"start":"2026-12-10T08:57:57Z","end":"2026-12-10T09:01:45Z","seconds":228,"source":"REPORTED by the agent"},
           "INTEGRATION":{"start":"2026-12-10T09:02:06Z","end":"2026-12-10T09:05:43Z","seconds":217,"source":"REPORTED by the agent"},
           "A_B_parallel_block_orchestrator":{"start":"2026-12-10T08:57:43Z","end":"2026-12-10T09:01:55Z","seconds":252,"source":"VERIFIED orchestrator stamps"},
           "integration_block_orchestrator":{"start":"2026-12-10T09:01:57Z","end":"2026-12-10T09:05:55Z","seconds":238,"source":"VERIFIED orchestrator stamps"},
           "sum_of_agent_seconds":645,"validator_revisions":0},**pil("v2.12.0")),
 dict(label="Pilot v2.10.0 (STANDARD)",kind="PILOT",version="v2.10.0",agent_runs=3,
   timing={"A":{"start":"2026-12-10T08:52:33Z","end":"2026-12-10T08:53:48Z","seconds":75,"source":"REPORTED by the agent (date -u)"},
           "B":{"start":"2026-12-10T08:52:38Z","end":"2026-12-10T08:53:29Z","seconds":51,"source":"REPORTED by the agent"},
           "INTEGRATION":{"start":"2026-12-10T08:54:29Z","end":"2026-12-10T08:56:45Z","seconds":136,"source":"REPORTED by the agent"},
           "A_B_parallel_block_orchestrator":{"start":"2026-12-10T08:52:22Z","end":"2026-12-10T08:53:57Z","seconds":95,"source":"VERIFIED orchestrator stamps"},
           "integration_block_orchestrator":{"start":"2026-12-10T08:54:20Z","end":"2026-12-10T08:57:00Z","seconds":160,"source":"VERIFIED orchestrator stamps"},
           "sum_of_agent_seconds":262,"validator_revisions":0},**pil("v2.10.0"))]}
json.dump(cfg,open("docs/evidence/phase-1/dual-agent-optimization/metrics-config.json","w"),indent=1)
