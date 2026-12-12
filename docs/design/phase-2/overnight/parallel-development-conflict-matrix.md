# Parallel Development Conflict Matrix

Phase 1.1 parallel work may exist. No Phase 1.1 branch or PR was identified in the origin survey, so all Phase 1.1 information below is UNKNOWN.

| Area | Phase 2 planned change | Phase 1.1 evidence | Conflict risk | Mitigation |
| --- | --- | --- | --- | --- |
| src/adp | New Phase 2 modules and small additive hooks | UNKNOWN | Medium if Phase 1.1 edits shared modules (registry.py, gate.py) | Prefer new modules, avoid editing existing function signatures, keep diffs additive |
| schemas | New schema files for Phase 2 contracts | UNKNOWN | Low to medium | Add new files, do not alter existing schemas unless strictly additive |
| sources.json | None or additive Kiro entries kept UNCONFIRMED and disabled | UNKNOWN | High if Phase 1.1 touches the registry | Avoid edits where possible, additive entries only, no enable flags |
| site | Possible additive UI for Kiro data | UNKNOWN | Medium | Separate components and routes, no edits to shared layouts unless needed |
| packages | packages/kiro additive changes | UNKNOWN | Low to medium | Touch packages/kiro only, leave packages/aidlc unchanged |
| tests | New test files under tests/adp | UNKNOWN | Low | New files only, never edit existing pinned tests |
| .github | None planned | UNKNOWN | Medium if Phase 1.1 edits workflows | No workflow changes |
| docs/ops | Possible additive runbook docs, no Scheduled Task registration | UNKNOWN | Low | New files only |
| ledger | Append only entries in docs/evidence/phase-2/ledger.json | UNKNOWN | High, any concurrent append causes a textual merge conflict | Append at end only, leave existing entries byte identical, resolve by union at merge |
