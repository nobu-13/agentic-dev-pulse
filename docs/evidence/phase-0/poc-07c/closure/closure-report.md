# POC-07C Closure Report (Phase 0 Evidence Closure)

Repository: `nobu-13/agentic-dev-pulse`
Base: PR #12 head `24f7b9c8a732239bde77716f3348de73e3bb51f3` (branch `poc/07c-c5-quality-gate`, stacked on PR #11 `5d18fbf` and PR #10 `ff1da02`; `main` is `8523e84…`).
Status of the PRs at closure: #10, #11 and #12 are Draft, open, not merged. The C-2 to C-5 code and Evidence are therefore not in `main` yet.

Labels: **VERIFIED** = observed in the cited record. **NOT PROVEN / NOT VERIFIED** = recorded as a limit, not as a pass. Details are not repeated here; see the references.

## 1. Result

POC-07C is closed as a **measurement PoC**. Each step reached its goal within its stated scope. The results do not guarantee production safety.

| Step | Goal | Result | Reference |
|---|---|---|---|
| C-2 | Structure, contract and artifact consistency checks (S1/S2) | Done. 690 cases PASS (C-2 510 + C-2-R1 180). R18: `publication_decision` always refuses. | `docs/evidence/phase-0/poc-07c/poc-07c-r1-report.md`, `c2-results-r1.json` |
| C-3 | Filesystem integrity on real files | Done. 50 cases PASS, plus audit remediation R1: 18 cases PASS. First-run defects are kept as `*-1-test-defect*`. | `c3/filesystem-integrity-report.md`, `c3/r1/audit-remediation-report.md` |
| C-4 | Trusted Verifier, normal case only | Done. One normal-case measurement: 16 of 16 checks PASSED, about 24 s, 0 errors. No abnormal-case measurement (out of scope). | See section 2 |
| C-5 | Minimum Publication Quality Gate, simulated delivery | Done. 25 new cases PASS; regression 758 cases PASS (C-2 690, C-3 50, C-3-R1 18). | `c5/publication-gate-report.md`, `c5/test-results.json`, PR #12 |

Decisions fixed by this closure:
- The Trusted Anchor is **not** a condition for publication.
- `integrity.publication_decision` stays disabled (always refuses). The C-5 orchestrator does not call it.
- Publication is by a pull request that a human reviews and merges. Nothing writes to `main` directly.

## 2. C-4 record (outside this repository)

C-4 ran against the sandbox repository `nobu-13/agentic-dev-pulse-sandbox` (id 1488168531), read-only:
Base `ad457c89a8fc39c3036ec661490e255adb5c9f4a`, Subject `678ff7e8cac1a554a20b5c2aa1ea0de70c3378c8`, Run 48049048821, Artifact 16162596586. The Gate is `adp/gate/gate_check.py` in that repository (blob `f6b78c49bc7b92bc4bbafdb20b83ca334f1d8076`, one commit).
Archive SHA-256 from the API and from the downloaded bytes both equal `fb6b748ee2a22b93c78ac2e01b8d4496d699a58e20aed55400866d83d1f7d7a8`. Overall `PASSED`, `publication` = `PUBLICATION_NOT_IMPLEMENTED`.

The raw result is stored unchanged as `closure/c4-gate-result.json` (byte-identical copy of the sandbox work-area file `_poc07c-4-3b-2c-work/gate-result.json`; SHA-256 `3dcc0bf8454ca05d47e91efec61cd079bef4b22e4c2785aed7b20b05a3a80482`, which equals the value recorded when the measurement was taken). It was checked before saving: `overall` PASSED, 16 of 16 checks PASSED, `publication` PUBLICATION_NOT_IMPLEMENTED, no credential-like content. The Run, the Artifact and the sandbox commits remain on GitHub (artifact expiry: 2026-12-15). The Gate was not run again.

## 3. Not verified, and out of scope (recorded as limits, not as passes)

Not verified:
- Authenticity of the Anchor and independence of the verifier from the Agent: NOT PROVEN (the Gate's own `not_guaranteed` list).
- TOCTOU resistance in general: only deterministic single-event cases were run; no race test (C-3 report section 5). Hard-link and mount behavior beyond the C-3 cases, case-insensitive filesystems and non-Linux hosts: not checked.
- Sandbox isolation: the process reported UID 0 and a full capability set (POC-07B). Not proven to be restricted.
- C-4 abnormal cases and mutation tests: not run.
- C-5 against real GitHub and real collected data: not run. Delivery is simulated (`SimulatedRemote`).
- Accuracy and completeness of collection and summaries: not judged by C-2 to C-5 (04D checks form and consistency, not facts).
- Unapproved-merge rejection under the final Ruleset: must be re-checked before publication starts (POC-07A).
- The C-3 test seams in `filesystem_integrity.py` remain in production code.
- Ancestors above the verified base directory are checked once, not continuously.

Out of scope by decision: Trusted Anchor as a publication condition, signatures and attestation, strict privilege-separation proof, exhaustive TOCTOU verification, an audit platform, further mutation tests, more C-4 measurement.

## 4. Exceptions recorded during POC-07C-5

- The first C-5 test run ended with a test-side error (a `set` in the results JSON). All 25 verdicts were PASS. The raw output is kept unchanged as `c5/test-run-c5-1-test-defect.txt`.
- A write to `/tmp` (outside the approved work area) was attempted for a start-time note. The file was not created; no effect. Disclosed in the PR #12 body.

## 5. Evidence index

| Area | Location |
|---|---|
| C-2 | `docs/evidence/phase-0/poc-07c/` (reports, results, `artifact-sha256.txt`) |
| C-3 | `docs/evidence/phase-0/poc-07c/c3/`, `c3/r1/` |
| C-5 | `docs/evidence/phase-0/poc-07c/c5/` (`artifact-sha256.txt`: 12 entries, all OK at PR #12) |
| C-4 | `docs/evidence/phase-0/poc-07c/closure/c4-gate-result.json` |
| Handoff | `docs/evidence/phase-0/poc-07c/closure/phase1-handoff.md` |
