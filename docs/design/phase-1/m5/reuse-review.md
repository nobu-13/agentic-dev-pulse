# M5: common platform reuse review (AI-DLC and Kiro packages)

Status: IMPLEMENTED_PENDING_HUMAN_REVIEW. Method: reading `src/adp`, `packages/aidlc`, `packages/kiro`, and a pytest search. Evidence class: VERIFIED for the code facts below (checked by `tests/adp/test_adp_relations.py::test_no_package_specific_logic_in_core` and `grep`), INFERENCE for the conclusion.

## What the two packages share

Both packages run through the same modules: registry, adapters (`GitHubAdapter`, `ManualAdapter`), collection, plan, analysis (template), gate, delivery, oplog, metrics, sitedata and `pipeline.run_package`. A package supplies only `packages/<id>/package.json` and `quality.json`.

## Finding and fix

`src/adp/analysis.py` hard-coded the AI-DLC repository name and the display name `AIDLC` (`if package_cfg["id"] == "aidlc"`). This was package-specific logic in the core. Fix in this change: `analysis.build_record` reads optional `repository` and `display_name` from `package.json` (defaults to the package id). Both package configs now set them. The tests pass unchanged (499 passed).

## Remaining package names in `src/adp`

| File | Mention | Assessment |
|---|---|---|
| `package.py` | `OFFICIAL_SITE_HOSTS = ("kiro.dev",)` | Host guard that keeps the Kiro official site sources disabled (H-1). It is a host-name policy, not a package branch. It could move to config later. |
| `cli.py` | docstring example only | None |

No code path branches on a package id.

## Relations (T5.2)

`src/adp/relations.py` is package agnostic. The owner of a `canonical_key` is canonical and other packages get `also_relevant_to` pointers. Two packages claiming the same key without a declared owner give verdict REVIEW and nothing is merged. Reruns are idempotent. Records are never copied across packages.

## Not covered

No real cross-package relation exists yet: both packages have all sources disabled, so the relation tests use SYNTHETIC records only. Whether real AI-DLC and Kiro Crew updates ever overlap is UNKNOWN.
