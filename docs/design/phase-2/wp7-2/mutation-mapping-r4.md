# WP7.2 mutation mapping: old 19 harness to r3 and r4 harness (FEAT-005, Track G)

Synthetic only. H-1 UNAPPROVED. WP8 NOT_APPROVED.

## Result statement

The old harness (`kiro_mutation_check.py.txt`, 19 mutations) was re-run on the current code: 17 KILLED, 2 NOT_APPLIED, 0 SURVIVED. **Old 19/19 is not claimed.** The 2 NOT_APPLIED entries cannot be applied because the code they mutate was replaced when the default Quality Gate enforcement was introduced (the mutation text is not in the file any more). Their protection contracts moved to the controls below, which are covered by successor mutations. A successor kill is evidence for the successor contract, not a retroactive kill of the old text.

The r4 harness (`kiro_mutation_check_r4.py.txt`) re-runs the 45 mutations of r3 and adds 39: 84 mutations, 84 KILLED (see `docs/evidence/phase-2/wp7-2/feat007-mutation-r4-results.json`).

## Mapping of the 2 NOT_APPLIED old mutations

| Old mutation (old text) | Old protection contract | Why NOT_APPLIED | New protection contract | Successor mutations (all KILLED) |
|---|---|---|---|---|
| "strict preview stop in dry run": `if r.strict_preview or elig["code"] != KR.GATE_REVIEW_REFUSED:` in `kiro_dryrun.py` | A REVIEW verdict stops the dry run only in strict mode; the gate refusal raises a stop at the dry run level | The `strict_preview` condition no longer exists: the gate is always enforced and `strict_preview=False` is refused | A refused gate (REVIEW, BLOCK, UNKNOWN, missing) always raises the stop at the gate step, in every mode, and the opt-out is refused | r3: "gate enforced in run_dry (no REVIEW continue)", "gate refusal raises the stop (successor of old 'strict preview stop in dry run')", "strict_preview=False opt-out refused" |
| "binding check at preview time": `raise _Stop(15, "PREVIEW_BINDING_REFUSED", ",".join(codes))` | A binding failure (artifact hash, manifest, prompt generation, registry, permission, stale gate) stops the preview write | The raise now carries the `GATE_MISSING` alternative (`"PREVIEW_BINDING_REFUSED" if gate_res is not None else "GATE_MISSING"`), so the old line is not found | The preview is authorized again immediately before writing; the gate result on disk must equal the binding; a gate over zero update files authorizes nothing | r3: "binding refusal raises the stop (successor of old 'binding check at preview time')", "preview authorization at write time", "preview: gate result on disk must equal the binding", "preview writer calls the authorization"; r4: "no-update: gate over zero update files authorizes nothing" |

## The 17 old mutations that still apply

All 17 are KILLED by the old harness against the current code (`old_harness.results` in the evidence file). They are not replaced by r3 or r4 and the old harness file is unchanged.

## r4 controls added (each mutation KILLED)

| Control (final hardening feature) | Mutations in r4 |
|---|---|
| Pre-Request budget check (FEAT-002) | check_budget refuses at zero remaining; atomic reserve; reserve before the transport call; adapter guard calls the pre-request check; replayed page costs no request |
| Revision verification Pipeline wiring (FEAT-003) | classify_revision called per record; step 13 runs the verification; unverified reanalysis stops; independence stays blocked; missing previous state stops; require_binding demanded |
| Mandatory reanalysis Artifact (FEAT-003) | ARTIFACT_MISSING; ARTIFACT_STALE; ARTIFACT_UNBOUND (pipeline); non-object artifact unbound |
| Artifact Hash recomputation (FEAT-003) | hash recomputed from the actual artifact; unhashable artifact is a mismatch |
| Availability contradiction rejection (FEAT-004) | derive refuses conflicting status; stable vs preview marker; prerelease/draft vs GA marker; preview vs GA across sources; statement vs retired; unclear-subject preview and GA markers (REVIEW); generic subject unclear; limited vs for-all; basis conflict at verification |
| Preview suppression on no-update (FEAT-004) | no new preview without fresh records; changed view without update stops; recorded preview file must match its hash; gate over zero update files; only a new preview is recorded; no earlier preview writes none |
| Hardened I-1 guard (Track E) | importlib, `__import__`, exec in compat; transitive import of the Phase 1.1 contract; a write outside the run output; a write into the Phase 1.1 sentinel tree |

## Survivors found and closed

The first r4 run had 4 SURVIVED and 1 NOT_APPLIED (see findings in the evidence file). The 4 gaps are closed by `tests/adp/test_adp_wp72_hardening_r4.py`; the NOT_APPLIED entry was an r3 text that became ambiguous after FEAT-003 and is carried with context in r4.

## Limits

A KILLED mutation shows that a test fails for that one textual change. It does not show that the control is complete. The I-1 mutations show that the static and dynamic checks detect those specific changes, not that no write path exists.
