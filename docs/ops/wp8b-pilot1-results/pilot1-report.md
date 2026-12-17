# WP8-B Pilot 1 report (redacted, metadata only)

- status: **STOPPED**; stop reason: **HTTP_403**; HEAD `e9af53588b8ab891e05ef66615c4724f525698f2`; generated 2026-12-17T14:18:58Z
- source-acquisition requests: 1 of 10 (per source: kiro-crew-git-tags=1, kiro-crew-release-meta=0, kiro-crew-git-files=0); budget expanded: no; automatic retries: 0
- articles analysed: 0; agent launches: 0; credits: NOT_MEASURED; Candidate PR: 0; delivery: none

| source | status | scope | inventory | requests | HTTP |
|---|---|---|---|---|---|
| kiro-crew-git-tags | FAILED | INCOMPLETE | 0 | 1 | 403 |
| kiro-crew-release-meta | FAILED | INCOMPLETE | 0 | 0 | - |
| kiro-crew-git-files | FAILED | INCOMPLETE | 0 | 0 | - |

- pagination: pages fetched 0, next link seen: False
- tags vs release metadata: tags 0, releases 0, matched 0, **NOT_DETERMINED**
- release status: stable 0, prerelease 0, draft 0 (release body not collected)
- CHANGELOG.md: retrieved=False (HTTP None, None bytes); README.md: retrieved=False (HTTP None, None bytes)
- identity: 0 candidates, 0 new, decisions {}, reasons {}, distinct canonical keys 0
- origin hashes: 0 (all sha256 hex: False), digest `None`
- Crew division: {"blocking_divisions": ["ide", "cli", "web", "crew", "powers"], "collection_state": "COLLECTION_FAILED", "judgement": "Crew only; package stays COLLECTION_PARTIAL (ide, cli, web, powers have no source); not a whole-Kiro coverage claim", "package_state": "COLLECTION_FAILED", "publishable_updates": 0, "review_eligible": false}
- timings: 0.0 s total; per request ms [43]
- E4 (metadata only; no raw text read; a human text review is a separate step): technical_change_identifiable=NOT_MET, evidence_fixable=NOT_MET, developer_impact_analyzable=NOT_MET, not_version_only=NOT_MET, enough_for_ja_en=NOT_DETERMINED_NO_TEXT_REVIEW
- invariants: sources.json unchanged=True; unexpected writes=none

## Live checks still needed
- GitHub terms for automated GET of public repository metadata: read live 2026-12-17, no prohibition (docs/ops/wp8b-pilot1-terms-check.md section 5). AUP section 7 on publication is open (human decision), not a Pilot 1 condition
- kirodotdev/KiroCrew public and Apache-2.0: page reachable 2026-12-17, license VERIFIED 2026-12-08 (terms-check record). A metadata lookup would count against the 10 requests, so this run makes none
- License scope: Apache-2.0 covers repository files only. API responses and Release object bodies are not covered; third-party text inside files was not reviewed
