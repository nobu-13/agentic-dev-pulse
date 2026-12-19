# WP7.2 File Ownership Matrix

Status: plan. Defines who may change what in WP7.2 so parallel work does not collide.

| Path | Owner | Rule |
|---|---|---|
| `docs/design/phase-2/wp7-2/` | WP7.2 implementer | Design docs. No em dashes |
| `docs/evidence/phase-2/wp7-2/` and new ledger entries | WP7.2 implementer | Append only. Never edit registered evidence or existing ledger entries |
| `src/adp/kiro_*.py`, `permission_gate.py`, `registry.py` | Phase 2 | Change only if a feature names the file and a test pins the change |
| `src/adp/evidence_guard.py`, `tests/adp/*evidence_guard*`, `wp6_script_scan.py`, wp6 audit tests | Phase 2, changed in isolation only | The r2 patch edits these in a throwaway worktree. Not edited in this repo |
| `.github/workflows/build.yml`, `conftest.py` | Frozen (pinned by S32, S37) | No edits |
| `data/site-data/` | Frozen | 34 approved records, never change |
| Phase 0/1 evidence (1540 files) | Frozen | Never change |
| `docs/evidence/phase-2/ledger.json` existing entries | Frozen | Append only |
| `sources.json` | Human | No `kiro-*` entry is enabled or given permission evidence by an agent |
| Phase 1.1 branch files (`cdfc918`) | Read only | `git show` and `git ls-tree` only |
| Detached worktree outside the repo (for example `/tmp/wp7-2-integration`) | WP7.2 implementer | Patch trial and E2E output. Removed afterwards. Never committed here |
| Approvals, H-1, WP8, trust anchor, ledger v2 decision | Human owner | Never proxied |
