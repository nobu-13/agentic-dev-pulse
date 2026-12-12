# WP2 Permission Gate and Source Registry extension: design

Status: IMPLEMENTED_PENDING_REVIEW. Not approved. Review-ready for an independent reviewer.
Inputs: `wp1-1/terms-and-rights.md`, `wp1/source-eligibility.md`, `wp1/registry-proposal.md`, `work-packages-v2.md` (WP2 row), `wp2b-1/design.md` (evidence rules).

## Goal

Decide ACQUIRE, PROCESS, PUBLISH and REDISTRIBUTE independently for each registered source, fail closed, with stable machine-readable denial codes.
No real source permission state is changed. No source is accessed. All tests use synthetic data.

## Decisions

1. **New module, existing check_stage untouched.** `src/adp/permission_gate.py` provides `evaluate(source, stage, now)` and the entry function
   `permit(source_id, stage, registry, now)` with wrappers `acquire_allowed`, `process_allowed`, `publish_allowed`, `redistribute_allowed`.
   Each returns a `Decision(allowed, state, code, stage, source_id, detail)`, truthy only when allowed. `registry.check_stage` (collect/process/publish) keeps its behaviour, so the AI-DLC contract and existing tests are unchanged.
   The new gate is stricter: legacy AI-DLC entries have no `permission_evidence`, so the new gate denies them with `EVIDENCE_MISSING`. WP3 and later Kiro code must call the new gate. AI-DLC code paths keep using `check_stage` until a later work package migrates them.
2. **State mapping** (`REGISTRY_STATE_MAP`): GRANTED to PERMITTED candidate, NOT_GRANTED to PROHIBITED, CONDITIONAL to UNCONFIRMED unless every recorded source condition has `satisfied: true` (then it is treated like GRANTED), UNCONFIRMED to UNCONFIRMED, NOT_APPLICABLE to NOT_APPLICABLE.
   A candidate becomes PERMITTED only after the evidence checks below pass. NOT_APPLICABLE is never an allow.
3. **Additive schema fields** (both optional, `schemas/sources.schema.json`):
   - `permission_evidence`: object keyed by stage (ACQUIRE, PROCESS, PUBLISH, REDISTRIBUTE, no other keys). Record fields: `basis` (same enum as existing permission basis), `scope` (list of stages), `confirmed_at`, `expires_at`, `revoked`, optional `revoked_at`.
   - `endpoint_verified`: boolean. `robots_status` already exists.
   `validate_registry` adds codes only for the new field: `PERMISSION_EVIDENCE_BAD_DATE`, `PERMISSION_EVIDENCE_SCOPE_STAGE_MISSING`, `PERMISSION_EVIDENCE_EXPIRES_BEFORE_CONFIRMED`, `PERMISSION_EVIDENCE_REVOKED_WITHOUT_DATE`, plus `SCHEMA` errors. Entries without the fields validate exactly as before.
4. **Check order** (first failure wins): unknown stage, unregistered, disabled, not ELIGIBLE, re-evaluation overdue, registry state, unsatisfied conditions, robots DISALLOWED (ACQUIRE only), forbidden basis on the legacy permission, evidence record missing, malformed, revoked, scope, basis, dates, expiry.
5. **Basis rules.** Only LICENSE, SERVICE_TERMS or WRITTEN_PERMISSION can ground a permission. HUMAN_DECISION alone (human risk acceptance), NO_RESTRICTION_FOUND, NONE or an empty basis never permit. When no basis exists and `robots_status` is ALLOWED or `endpoint_verified` is true the code is `BASIS_ROBOTS_OR_ENDPOINT_ONLY`. ROBOTS_TXT, FEED_EXISTS, NON_COMMERCIAL, ACCESS_SUCCEEDED are forbidden (`FORBIDDEN_BASIS`).
6. **No inheritance.** Evidence is read from `permission_evidence[stage]` only. A record whose `scope` lists other stages does not serve them.
7. **Time rules.** `confirmed_at` must be a valid date not after today. `expires_at` is required (a permission without a recorded end is not accepted, fail closed) and is inclusive: valid through that date, consistent with the existing `reeval_due` rule. A set `revoked` or `revoked_at` denies.
8. **Invalid registry.** `permit` builds a `Registry`, which runs `validate_registry`. Any `RegistryError`, I/O error or malformed input returns `REGISTRY_INVALID` for every stage. `evaluate` never raises on a malformed entry; it returns `EVIDENCE_MALFORMED`.
9. **No network, no clock side effects.** The module imports no network library. `now` can be injected.

## Real registry

All 10 Kiro entries in `sources.json` are `enabled: false`, so every stage is denied with `SOURCE_DISABLED`. `sources.json` is not modified. Note for reviewers: three entries (`kiro-crew-git-tags`, `kiro-crew-release-meta`, `kiro-crew-git-files`) record GRANTED for the first three permissions but are disabled and carry no `permission_evidence`; they are denied by two independent checks. Their states were not changed.

## Path for WP3 adapters

An adapter calls `acquire_allowed(source_id)` before any request and treats a falsy result as a stop, logging `decision.code`. Later stages call `process_allowed`, `publish_allowed` and `redistribute_allowed` with the same registry object. Adapters must not read `permission_evidence` themselves.

## Shared modules touched

`schemas/sources.schema.json` (additive definitions and two optional properties), `src/adp/registry.py` (one additive validation block for the new field). `src/adp/gate.py`, `sources.json`, `adapters.py` are untouched.

## Residual risks and limits

- The gate checks recorded evidence; it cannot verify that a written permission exists in reality. Humans own that (H-1 stays UNAPPROVED).
- CONDITIONAL conditions are source-wide booleans, not per stage. Per-stage conditions would need a later schema change.
- `endpoint_verified` is recorded and used only to explain denials. It does not gate.
- Phase 1.1 may touch `registry.py` or the schema; the edits are additive blocks and should merge cleanly, but this was not checked against Phase 1.1 work (status UNKNOWN).
