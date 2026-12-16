# Trust boundary (WP-OPS-05.3)

This page states what the trust code in `src/adp/trust.py` proves, what it does not prove, and where code enforcement ends.
No real gateway host, address or fixed value is stored in the repository. Examples use synthetic names only.

## Trust states

| State | Meaning | Read verdict | Write Gate |
| --- | --- | --- | --- |
| `CANONICAL_GITHUB` | Fetch URL and every push URL match the tracker repository, repository ID matches the pin, code integrity passes. A pin is required: without `--pinned-commit` the result is `FAIL_CODE_INTEGRITY_MISMATCH` with reason `PIN_UNSET`, never `PASS_CANONICAL`. | `PASS_CANONICAL` | Evaluated, see below |
| `ATTESTED_GATEWAY` | Declared only. No attestation mechanism exists. Never returned, and a profile or manifest claiming it is rejected (`ATTESTATION_NOT_AVAILABLE`). | none | `BLOCKED` |
| `UNATTESTED_GATEWAY_APPROVED` | A human approved a gateway isolation profile, every check passed, `DELIVERY_MODE` is `DRY_RUN` and `ADP_ENABLE_REMOTE_WRITES` is not `1`. | `PASS_UNATTESTED` (never the plain word PASS) | always `BLOCKED` |
| `UNKNOWN_GATEWAY` | No valid approved profile, or the URLs do not match it. | `FAIL_UNKNOWN_GATEWAY` | `BLOCKED` |
| `IDENTITY_MISMATCH` | Repository ID is not `ID_MATCH` (mismatch, missing, pin unset). | `FAIL_IDENTITY_MISMATCH` | `BLOCKED` |
| `ENDPOINT_UNREADABLE` | The repository ID could not be fetched. | `FAIL_ENDPOINT_UNREADABLE` | `BLOCKED` |
| `CODE_INTEGRITY_MISMATCH` | HEAD differs from the pin, shallow clone, `git fsck` failure or dirty tree. | `FAIL_CODE_INTEGRITY_MISMATCH` | `BLOCKED` |

`scheduled-check` is unchanged. In a gateway environment it still reports `FAILED_REPO_MISMATCH`. The profile never turns that
into a pass. `trust-check` is the separate command that records a provisional read path.

## Gateway isolation profile (`adp-gateway-profile/v1`)

A JSON file passed with `--profile`. It must live outside the git work tree of the checked clone (a path inside the clone, a
symlink into it, a missing or unreadable file, invalid JSON, unknown keys, wrong types, `human_approved` that is not literally
`true`, an empty `approval_ref` or a state other than approved all fail closed as `UNKNOWN_GATEWAY`).

Fields: `schema`, `profile_id`, `human_approved` (`true`), `approval_ref`, `scheme` (`https`), `host_sha256` (sha256 of the lowercase
host), `port` (integer), `repo_path_prefix`, the repository slug, `repo_numeric_id`, `pinned_commit` (40 hex) and optional
`expected_node_id` (auxiliary only, never a trust anchor). URL parsing is strict: no userinfo, query, fragment, control
characters, percent-encoding, backslash, `..`, empty segments, uppercase or IDN host tricks. Scheme, host hash, port and the
exact path `<prefix>/<slug>` (optionally `.git`) must match for the one fetch URL and for every push URL.

## What the Read Gate guarantees and does not guarantee

- A match between configured URLs and the profile shows the configuration of the checked clone only. It is not evidence that
  the communication partner is authentic.
- The host hash is an identifier of a configured host, not proof of authenticity.
- A matching repository numeric ID is not proof that the endpoint is GitHub. A gateway can answer with any ID.
- A fixed commit SHA does not prove the git binary, Python, the runtime or the agent. Several SHAs obtained from the same
  gateway are not independent verification.
- A read pass never implies a write pass.

## Write Gate

`evaluate_write_gate` returns `BLOCKED`, `NOT_VERIFIABLE` or `WRITE_CONDITIONS_MET`. It is `BLOCKED` whenever the trust state is
not `CANONICAL_GITHUB`. For the canonical state every condition must be explicitly true: trusted human environment (human flag),
canonical fetch and push URLs, `ID_MATCH`, API endpoint verification `VERIFIED`, a human approval reference, target commit and
file list, `DELIVERY_MODE` `EXECUTE`, `ADP_ENABLE_REMOTE_WRITES=1`, the `--execute` flag, a quality gate of PASS or REVIEW and an
approved human gate. `NOT_VERIFIABLE` is treated as blocked and is never converted to a pass. The real CLI always reports the
API endpoint as `NOT_VERIFIABLE`, because the real connection target of `gh api` cannot be confirmed, so a real `--execute`
cannot pass the Write Gate from this code. In the real CLI the other conditions (approval reference, target commit, file list, quality
gate, human gate) are not supplied either, so the actual result is `BLOCKED`, and `deliver --execute` always stops with
`WRITE_GATE_BLOCKED` (exit 2, human decision required). `NOT_VERIFIABLE` appears only when every other condition holds.

## Runtime Gate and Delivery Gate (WP-OPS-07)

The normal Scheduled Task path does not use the Write Gate above. `trust-check --runtime` evaluates the Runtime Gate
(`trust.evaluate_runtime_gate`) and `deliver --execute` evaluates the Delivery Gate (`trust.evaluate_delivery_gate`) before any
remote call. The Runtime Gate passes only when: the definition tracker and `--repo` are `nobu-13/agentic-dev-pulse`; the REST
repository record has the numeric id 1486524687 and that full name; the clone HEAD equals the REST main tip; the clone is not
shallow; `git fsck --full --strict` passes; and the work tree is clean. No human-typed SHA, no gateway profile and no origin URL
host is used. The Delivery Gate adds `--execute`, `ADP_ENABLE_REMOTE_WRITES=1` and `--expect-dual`. A blocked gate exits 2 with
`DELIVERY_GATE_BLOCKED`, names the reasons and writes nothing.

What the gates do not prove: who answered the REST calls. `api_endpoint_verification` is still always `NOT_VERIFIABLE` and is never
set to `VERIFIED`; an unauthentic gateway that answers consistently would pass. This is a known and accepted limit. The writes the
gate unlocks are narrow: `GhApiRemote` only creates an `adp/<update_id>/<hash8>` branch, writes files under `data/` and `evidence/`,
and opens a Draft PR (typed `draft=true`, base `main`). It never writes to main. `evaluate_write_gate`, `_write_authorization` and
the Handoff stay as the recovery path. The Ruleset `main-human-gate` and the human merge remain the approval.

## READ_ONLY_POLICY and READ_ONLY_PERMISSION

`READ_ONLY_POLICY` is a rule: under `DRY_RUN` and under any provisional or unattested gateway path, no push, no POST, PUT, PATCH or
DELETE, no Issue, PR, comment or review creation or update, no branch creation or deletion, no workflow change or dispatch, no
GitHub Integration direct operation, and none of these by a sub-agent. `READ_ONLY_PERMISSION` would be a platform permission
that makes writes impossible. It cannot be guaranteed, because the GitHub App has read and write permission. The policy is
never described as a permission.

Post-run GET checks only detect observable changes. They are not proof that no remote write happened (a write that was
reverted, or one done through a path that the checks do not read, stays invisible).

## Enforcement scope

| Inside application code (`adp.cli` paths) | Outside application code (policy and operator only) |
| --- | --- |
| `GhApiClient` runs `gh api --method GET` only, and `adapters.read_only_runner` refuses any other method, request fields and `git push`. | An agent that runs `gh`, `git` or the GitHub Integration directly. |
| `GhApiRemote` refuses writes without `ADP_ENABLE_REMOTE_WRITES=1` and a passed gate authorization (`WRITE_CONDITIONS_MET`, set by the Delivery Gate in `deliver --execute`). | A sub-agent that ignores the prompt. |
| `deliver --execute` runs the Delivery Gate before any remote call. | Credentials held by the platform, and what the gateway forwards. |
| A test pins the write-method literals in `src/adp` to the two `delivery.py` call sites. | Git hooks, other tools and the platform itself. |

Failure reports are rendered by `adp.oplog.render_failure_issue` and written locally only. No code path posts them.

## Runtime dependencies

CI and the runtime install only `pytest` with pip. Nothing here assumes a dynamic install. `src/adp` uses the standard library.

## Trust Provenance (`adp-trust-provenance/v1`)

A run-level file (for example `trust-provenance.json`) with the trust state, read verdict, `write_gate`, repository, numeric ID,
ID state, pinned commit, `head_before`, `head_after`, profile ID and hash, delivery mode, artifact hashes, a manifest hash over
the canonical JSON of the other fields and a fixed authenticity note. `trust-provenance-verify` returns problem codes
(missing or tampered artifact, HEAD change, profile mismatch, `WRITE_GATE_NOT_BLOCKED`, `UNATTESTED_IN_TRUSTED_PATH` for an
unattested artifact under `data/`, `docs/evidence/`, `docs/approvals/` or `evidence/`, and others). The verifier also rejects a read verdict that does not match the trust state (`BAD_READ_VERDICT`), a delivery mode
other than `DRY_RUN` on an unattested manifest (`BAD_DELIVERY_MODE`) and a canonical `write_gate` other than `BLOCKED` or
`NOT_VERIFIABLE`. Artifact paths are normalised (empty and `.` segments, case, backslashes) before the trusted-directory check.
Self-consistency only: `id_state`, `repo_numeric_id` and `manifest_sha256` are values inside the manifest and anyone can
recompute them, so `PASSED` is not independent proof. The CLI prints this. Limit: a manifest from an
unattested path does not prove authenticity. It records provenance. It is not an attestation.

Since WP-OPS-05.5 `handoff-pack` builds the provenance from the real archive bytes (`trust.build_provenance_manifest` over every file of the
Human Review Package), so the manifest is bound to actual artifacts. The result of the Mac-side checks is never merged into it: `handoff-verify`
and `handoff-refetch` write their own report files (`adp-handoff-verify/v1`, `adp-independent-verification/v1`), the original
`trust-provenance.json` and its `trust_state` stay byte-identical, and the Mac reports copy the original `trust_state` without promoting it.

## Handoff

Implemented in WP-OPS-05.5 (runbook: `docs/ops/human-handoff-runbook.md`):

- `handoff-pack` (Stage 1, gateway): one deterministic tar of the dual run, the Human Review Package, the delivery candidate files (one set per update under `delivery/<update_id>/`, one PR per update) and the Trust Provenance. Local files only. `--out -` streams the archive to stdout for `| gpg --encrypt`.
- `handoff-verify` (Mac): safe in-memory inspection, then extraction of verified bytes to a new directory. Consistency only, not authenticity.
- `handoff-refetch` (Mac): independent GET-only refetch of the primary sources (CHANGELOG at the pinned commit, tag commit, Release metadata, evidence quotes and line hashes, permalinks, `content_sha256`, claim to evidence links). Differences in fetch time or transport are reported as info; every other difference needs a human decision. A fetch failure is `NOT_VERIFIED`, never a match. It refuses an environment that looks like a gateway (`ENVIRONMENT_NOT_CANONICAL`, a heuristic, not proof).
- `delivery-check` (Mac, candidate B): a read-only check of the human's own clone against the fixed delivery files. The human commits, opens the PR and merges with normal GitHub tooling. No code path here writes to a remote.

Guarantee scope of the handoff reports (WP-OPS-05.5.1): the `handoff-verify` and `handoff-refetch` reports are unsigned JSON, and the hash binding (`handoff_manifest_sha256`) detects accidental mismatch only. An attacker with write access to the verified directory and the reports can forge a consistent set (manifest, provenance, files and both reports); this is out of scope for the code. `delivery-check` re-derives what it can (directory consistency, update id set equality with the manifest, every check status, counts, identity and fixed fields) and ignores the `overall` and `verdict` text on its own. Independent verification means re-running `handoff-verify` and `handoff-refetch` on the trusted Mac and a human confirmation. `DELIVERY_READY_FOR_HUMAN` is never a publication approval and nothing promotes it automatically; a partial refetch is `PARTIAL` and never delivery ready.

Unchanged by 05.5: `evaluate_write_gate`, `real_api_endpoint_verification` (always `NOT_VERIFIABLE`) and `cli._write_authorization`. `deliver --execute` still ends with `WRITE_GATE_BLOCKED`. A self-declared human environment (`--environment-label`) is recorded as REPORTED and opens nothing.

Left to later work:

- WP-OPS-05.6: later hardening items of the trust boundary work.
- Stage 3 (automatic delivery) and a verified API endpoint (candidate A) are out of scope. GitHub Actions as another trust boundary (candidate C) is a design evaluation only.
