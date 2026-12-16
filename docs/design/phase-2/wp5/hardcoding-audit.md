# WP5 audit of AI-DLC specific hardcoding

Method: `kiro_analysis.audit_hardcoding(src/adp)` scans `agentic.py`, `analysis.py` and `dual.py` line by line for five markers. The counts are pinned in `test_hardcoding_audit_is_deterministic_and_pinned`, so a change in these files shows up.

| File | Product name | Kiro identity | AWS domain | Fixed axes constants | CHANGELOG shape |
|---|---|---|---|---|---|
| agentic.py | 0 | 4 | 22 | 4 | 61 |
| analysis.py | 0 | 0 | 0 | 0 | 21 |
| dual.py | 1 (line 89) | 0 | 8 | 4 | 4 |

Findings and disposition:
- Product name: one hit, the title rule in the Integration prompt text of `dual.py` (line 89). It stays for AI-DLC. The Kiro path builds its prompt from tables and carries no product name.
- Kiro identity: `kiro-agent` is the analysing agent identity and `kiro.dev` an official site marker used to forbid sources. Neutral for AI-DLC output. The Kiro path relies on the WP2 permission gate, not on this marker.
- AWS domain: `aws_developer_impact` is a fixed field with DIRECT, CONTEXTUAL and UNKNOWN rules. Kiro keeps it as the axis `aws_development_impact` with the same anchor rule but no AWS term list requirement.
- Fixed axes: `FIELDS`, `PERSPECTIVES`, `ROLES`, `REQUIREMENTS`, `SEMANTIC_CHECKLIST`, `INDEPENDENCE` are module constants. Kiro replaces them with `AXES`, `AGENT_PROFILES`, `INTEGRATION_RULES`.
- CHANGELOG shape: the input bundle and the line oriented checks assume a CHANGELOG section. Kiro uses a new input bundle (`adp-kiro-analysis-input/v1`) of synthetic sources with locators.

No change was made to the three modules, so the AI-DLC prompt contract and output stay byte identical. Generalising them is left to a later work package after the human decision on shared module changes.
