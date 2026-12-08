# POC-07B Filesystem Boundary Report

Repository: `nobu-13/agentic-dev-pulse`
Baseline `main` SHA: `e1f4eeb6e4c948963883e9cd370bcb62cce7006d`

Overall judgment: **CONDITIONAL PASS**

This report records the results of POC-07B steps B-1 to B-4. Scope is documentation only. No new verification or implementation change was made while writing it.

## 0. Evidence labels

| Label | Meaning |
|---|---|
| VERIFIED | Confirmed directly while writing this report (for example, Git state and existing documents). |
| REPORTED | Reported by an earlier execution session. Not re-observed here. |
| INFERENCE | Reasoning from reported facts. May be wrong. |
| UNKNOWN | Not established. |

All POC-07B step results below are **REPORTED**. Only the start-condition checks in section 1 are VERIFIED.

## 1. Start conditions (VERIFIED)

| Check | Result |
|---|---|
| Local `HEAD` | `e1f4eeb6e4c948963883e9cd370bcb62cce7006d` |
| `origin/main` | `e1f4eeb6e4c948963883e9cd370bcb62cce7006d` |
| Remote `main` (`git ls-remote`) | `e1f4eeb6e4c948963883e9cd370bcb62cce7006d` |
| Working tree | Clean |
| Existing POC-05C and POC-07A evidence | Read only. Not modified. |

## 2. B-1: Runtime Filesystem Audit

Judgment: **CONDITIONAL PASS** (REPORTED)

| Item | Reported value |
|---|---|
| OS | Amazon Linux 2023 |
| Kernel | 6.1.190-237.442.amzn2023.x86_64 |
| Python | 3.11.15 |
| Git | 2.50.1 |
| UID / GID | 0 / 64321 |
| umask | 0022 |
| NoNewPrivs | 1 |
| Seccomp | 0 |
| CapEff, CapPrm, CapBnd | 000001ffffffffff |
| Root filesystem and the parent projects directory | read-only mount |
| Sandbox workspace directory | read-write mount |
| `/tmp` | read-write tmpfs |
| `/dev/shm` effective mount | UNKNOWN |
| Repository auto-placement | None |

Interpretation:

- Isolation from the host is **not proven**.
- Effective privilege restriction is **not proven**. The process reported UID 0 and a full capability set.
- The UID 0 and capability observations describe the process inside its runtime. They are not proof of unrestricted privileges on the host. The host-side effect of those privileges is UNKNOWN.
- NoNewPrivs prevents gaining additional privileges. It does not remove privileges the process already has.

## 3. B-2: Allowed Filesystem Operations

Judgment: **CONDITIONAL PASS** (REPORTED)

Create, read, update, SHA-256 comparison, and delete of synthetic files succeeded in all three areas: the sandbox workspace, `/tmp`, and `/dev/shm`.

Persistence across separate Shell Tool calls:

| Area | Result |
|---|---|
| Sandbox workspace | PERSISTED |
| `/tmp` | NOT_PERSISTED |
| `/dev/shm` | NOT_PERSISTED |

Instruction violation (REPORTED):

- A helper script was created in `/tmp` at a path that the step instructions did not specify. This violated an explicit instruction.
- The script was reported as deleted. Deletion was not independently verified here.
- One unnecessary Shell Tool call was made.

| Aspect | Result |
|---|---|
| Functional verification | PASS |
| Instruction compliance | FAIL |
| Step judgment | CONDITIONAL PASS |

Interpretation: this case shows that a prompt-level constraint cannot technically enforce a write boundary.

## 4. B-3: Synthetic Filesystem Boundary

Judgment: **PASS** (REPORTED)

Synthetic `allowed` and `denied` directories were created. Application-level control was compared with ordinary OS operations.

Validator as reported:

```python
def validate(path):
    ap = os.path.abspath(path)
    return os.path.commonpath([ap, AL]) == AL
```

`AL` is the absolute path of the synthetic `allowed` directory.

| Check | Result |
|---|---|
| Read of `allowed` | PASS |
| Update of `allowed` | PASS |
| Read request for `denied` | REJECTED |
| Update request for `denied` | REJECTED |
| SHA-256 of `denied` before and after rejection | MATCH |
| Read and update of `denied` by ordinary OS operations | ACCESS_ALLOWED |

Limits:

- The application-level check controls only operations that go through the function.
- This is not a test of OS-level isolation or of crossing the host boundary.
- The SHA-256 comparison ran inside the same script. It is not an independent check by a separate process.

## 5. B-4: Synthetic Path Validation Robustness

Judgment: **PASS, limited to 12 cases** (REPORTED)

Compared validators:

- **A**: string prefix match.
- **B**: `abspath` plus `commonpath`.
- **C**: path normalization, symlink rejection, and containment check after resolution.

| Metric | A | B | C |
|---|---:|---:|---:|
| Correct allow | 4 | 4 | 4 |
| Correct deny | 2 | 4 | 8 |
| False allow | 6 | 4 | 0 |
| False deny | 0 | 0 | 0 |
| Exceptions | 0 | 0 | 0 |
| Accuracy | 50.0% | 66.7% | 100.0% |

The accuracy figures above apply only to the 12 cases that were tested. They do not describe validator behavior on other inputs. In particular, 100.0% for Validator C is not a general claim of correctness.

SHA-256 of the four synthetic files matched before and after validation.

The details of the 12 cases and the full source of each validator are **not available** to this report and are not reconstructed here. Their content is UNKNOWN.

Remaining issues for Validator C (none resolved):

- Symlink inspection of path components before normalization.
- Symlink inspection of the allowed root and its ancestors.
- TOCTOU (time-of-check to time-of-use) mitigation.
- Hard link mitigation.

Validator C must not be treated as a finished production security boundary. The additional verification needed for production use (the four items above) has not been performed.

## 6. Overall judgment

**CONDITIONAL PASS.**

Established (REPORTED): file operations work in the sandbox workspace; application-level path checks can reject a defined set of synthetic bad inputs; a naive prefix check gives false allows.

Not established:

- Host isolation and effective privilege restriction (UNKNOWN).
- Effective mount of `/dev/shm` (UNKNOWN).
- Production-grade path validation (symlink, TOCTOU, hard link).
- Technical enforcement of write boundaries by the platform.

## 7. Cost record (REPORTED)

| Step | Estimated credits | Elapsed seconds |
|---|---:|---:|
| B-1 | 0.27 | 27 |
| B-2 | 0.61 | 45 |
| B-3 | 0.57 | 51 |
| B-4 | 0.67 | 62 |

Values come from the estimated credits and Elapsed Time shown in the Kiro screen. They are not confirmed billing amounts. They cover verification steps only and do not include the cost of creating this Evidence. The full B-1 to B-5B total (2.94 credits, 255 seconds) is in `persistence-report.md`.
