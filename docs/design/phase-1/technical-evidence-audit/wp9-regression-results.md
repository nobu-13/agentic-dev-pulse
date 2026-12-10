# WP9: Limited regression results

Run on local HEAD 8a21562 (branch `feat/phase1-autonomous-mvp`), sequentially, in the sandbox (Node 22, Python 3.11, Chrome for Testing 151.0.7922.10). Tracked files were not changed by the runs. All counts below are VERIFIED by running the command in this session unless marked otherwise. Nothing was deployed, pushed or published.

Environment note: `astro check` and `astro build` need writable `HOME`, `XDG_CONFIG_HOME` and `XDG_CACHE_HOME` (the Astro telemetry store fails otherwise). They were pointed at a directory outside the repository and `ASTRO_TELEMETRY_DISABLED=1` was set.

## Full suites

| Check | Command | Result | Label |
|---|---|---|---|
| Python, all | `python3 -m pytest -q` | 1021 passed, 789 subtests passed (baseline in FEAT-001 was 893; +128 new tests from WP1, WP2 and WP3 to WP7) | VERIFIED |
| Vitest, all | `cd site && npm test` | 22 files, 305 tests passed (126 s) | VERIFIED |
| Astro Check | `cd site && npx astro check` | 74 files, 0 errors, 0 warnings, 0 hints | VERIFIED |
| Astro Build | `cd site && npm run build` | 19 pages built, exit 0 | VERIFIED |

## Targeted regression

| Area | Command | Result | Label |
|---|---|---|---|
| Publication Gate | `pytest -q tests/adp/test_adp_gate.py tests/adp/test_adp_publish_check.py` | 95 passed | VERIFIED |
| HTTPS URL abnormal cases | `pytest -q tests/adp/test_adp_https_urls.py` | 81 passed | VERIFIED |
| Site render guard for non-https URLs | included in the full Vitest run (`untrusted-url.test.ts`, `external-links.test.ts`) | passed | VERIFIED |
| Prompt injection and pinned prompt text | `pytest -q tests/adp/test_adp_prompt_injection.py tests/adp/test_adp_scheduled_task.py` | 51 passed | VERIFIED |
| Agentic analysis ingest | `pytest -q tests/adp/test_adp_agentic.py` | 41 passed | VERIFIED |
| Evidence verification, ja/en presence, hashes, past Evidence unchanged | `pytest -q tests/adp/test_adp_technical_evidence_audit.py` | 13 passed (references MATCH, record and file hashes, past Evidence blob hashes equal to commit 1b63374, ja and en text non-empty) | VERIFIED |
| Candidate ja/en pairs | ad hoc scan of the two candidate records | 173 `en`/`ja` pairs, 0 with an empty side | VERIFIED |
| Preview tests | `pytest -q tests/adp/test_preview_artifact.py tests/adp/test_preview_dataset.py tests/adp/test_preview_workflow.py` | 29 passed | VERIFIED |
| Past Evidence untouched | `git diff --stat 1b63374..HEAD -- docs/evidence data` excluding the new `technical-evidence-audit` directory | empty | VERIFIED |
| `publish-check` | `PYTHONPATH=src python3 -m adp.cli publish-check` | exit 1, `REJECTED NO_PUBLISHED_INDEX` (`data/site-data` does not exist). This is the expected closed-gate result: nothing is published | VERIFIED |

## Preview artifact inspection

Synthetic Preview built with `ADP_PREVIEW_DEPLOY=1 ADP_BASE=/agentic-dev-pulse/preview/ ADP_SITE_URL=https://nobu-13.github.io ADP_SITE_DATA=preview-data/synthetic-v1` into a directory outside the repository (41 pages), then `scripts/preview_artifact.py assemble` and `inspect`:

- `inspect`: 186 files, 7,574,701 bytes, hosts aws.amazon.com, awslabs.github.io, docs.github.com, example.invalid, github.com, kiro.dev, nobu-13.github.io, RESULT: PASS. Same numbers as the previous audit. VERIFIED.
- The candidate analyses (v2.11.5, v2.11.4) are not part of this artifact. The Preview shows synthetic data only. VERIFIED by construction (`ADP_SITE_DATA=preview-data/synthetic-v1`).
- This was a local build for inspection. No Preview deployment was triggered.

## Limited Playwright rerun (the previously NOT_EXECUTED part)

Previous run: 903 checks passed, then a Node `undici` assertion (`assert(!this.paused)`) in a `fetch` aborted the script at the artifact-root checks, leaving about 35 checks NOT_EXECUTED.

Rerun: the same unmodified script `site/tests/browser/viewports.playwright.mjs` against the synthetic Preview artifact served by `site/tests/browser/pages_like_server.py` (artifact parent directory, port 4410), key `preview`, widths 360, 375, 390, 430, 768, 1024, 1440, EN and JA, Chrome at `/usr/local/bin/chrome`, `ADP_NO_SHOTS=1`. To avoid the `undici` problem without changing the script or the UI, the run was started with `node --import <shim>`, where the shim (kept outside the repository, not committed) replaces `globalThis.fetch` with a `node:http` implementation that closes the connection after each request.

Result: **938 passed, 0 failed, exit 0.** 938 equals the count of the earlier full run reported in `docs/design/phase-1/pages-preview/browser-run-preview.txt`, so the about 35 formerly NOT_EXECUTED checks (missing URL returns the root 404 with working links, artifact root notice with noindex and marker, root `robots.txt`, phone menu under the sub-path, back and forward restore, and the remaining checks after them) now ran and passed. VERIFIED (local, headless Chrome on Linux).

Cause of the earlier abort: INFERENCE only. Replacing the HTTP client removed the abort, which points to the Node 22 `fetch` against the Python server's connection handling, not to the site.

Not rerun: the four local-site Playwright runs (535 checks in the previous audit). No UI file changed since that run, so a full rerun was not needed (INFERENCE: `git diff --name-status 1b63374..HEAD` shows no change under `site/`). Safari, Firefox, physical devices and the live Preview URL: NOT_EXECUTED.

## Not run or not changed

- CI for local commits `2d50742`, `36e180a`, `c482bd5`, `8a21562` and this WP9 commit: NOT_EXECUTED (not pushed).
- A real agent resistance test for prompt injection: NOT_EXECUTED.
- Full `run_gate` over the candidate records with a live registry and bundle: NOT_EXECUTED (see final report).

## Findings of the regression

- No failure. No test needed a change.
- P3: `git diff --check` reports trailing whitespace in the generated candidate preview Markdown files under `docs/evidence/phase-1/technical-evidence-audit/aidlc-candidate/preview/` (lines that end with a space after a list item). They are generated output of `scripts/phase1_technical_audit.py` and were not edited by hand. They affect no test or rendering.
