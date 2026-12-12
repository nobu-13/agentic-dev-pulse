# WP8 Dependencies and workflow residual risk

Date: 2026-12-10 (sandbox clock). Branch `feat/phase1-autonomous-mvp`, baseline HEAD `c482bd5`. Scope: `npm audit` for `site/`, Node 20 target GitHub Actions, read-only CI check of PR #16.

Labels: VERIFIED (run or read in this work package), REPORTED (taken from earlier evidence or upstream text, not re-run), INFERENCE, UNKNOWN, NOT_EXECUTED.

Not done, by instruction: no Astro 7 or Vitest 5 upgrade (not approved), no `npm audit fix` (with or without `--force`), no change to `site/package.json`, `site/package-lock.json` or `.github/`, no workflow run, no deployment, no repository setting change. `HUMAN_APPROVED` is not set. Past evidence files are not edited.

## 1. npm audit, 11 findings

Command: `cd site && npm audit --json` (registry reachable, exit code 1 because findings exist). VERIFIED. Totals: 1 low, 4 moderate, 3 high, 3 critical, 11 in total, all `fixAvailable.isSemVerMajor: true`. Installed versions from `npm ls` (VERIFIED): astro 5.18.2, sharp 0.34.5, zod 3.25.76, zod-to-ts 1.2.0, esbuild 0.27.7 (and 0.25.12 elsewhere in the tree), svgo 4.1.0, css-select 6.0.0, css-what 7.0.0, vitest 3.2.7, tinypool 1.1.1, @vitest/mocker 3.2.7.

Result against WP3 section 2 (REPORTED, same date range): the 11 packages and severities are identical. The audit now also lists more Astro advisory IDs than the summary in the older documents (13 advisories under the `astro` node). Advisory titles and ranges below come from the audit output only. The advisory pages were not read in full, so exploit conditions are taken from the titles: INFERENCE where marked.

Notation: "Build env" is the GitHub runner or developer machine that runs `npm ci`, `npm run build`, `astro check`, `npm test`. "Artifact" is `site/dist` and the Preview artifact. "CI" is `build.yml` (push and pull_request, `contents: read`, no secrets, no `pull_request_target`; WP3 item 8, VERIFIED). The deploy workflows run the same npm commands but are manual and inert.

Shared facts used in every row (VERIFIED on 2026-12-10 unless noted):

- `site/src` has no `define:vars`, `server:defer`, `transition:`, `ClientRouter`, `ViewTransitions`, `set:html`, `astro:assets`, `<Image>`, `<Picture>`, `client:` directive, named slot, `.mdx`, `.jsx` or `.tsx` file (grep). Astro config: `output: "static"`, no adapter, no `@astrojs/node`.
- **Correction to WP3/WP5 wording**: two components do use attribute spread on elements: `DetailPage.astro` line 315 (`{...rowAttrs}`, keys `href` and `rel` written in code) and `UpdateCard.astro` line 46 (`{...attrs}`, keys are `data-*` literals written in code). The earlier statement "no prop spread" is too broad. The spread advisories concern attribute **names** controlled by untrusted input. Here the names are fixed in source and only values vary, and values are escaped by Astro. The advisory remains not reachable (INFERENCE from the titles). Treat the earlier wording as imprecise, not as a change in conclusion.
- Built `dist` contains no vitest or tinypool string (REPORTED from WP5 re-check; not repeated).

### 1.1 Direct packages and advisory-level table

Each package row lists every advisory ID under it. "Condition" is the condition for the flaw to be exploitable.

| Package (installed) | Advisory ID | Severity | Affected range | Condition (INFERENCE from title) | Use path in this repo | CI impact | Build env impact | Artifact impact | Mitigation now | Recommendation |
|---|---|---|---|---|---|---|---|---|---|---|
| astro 5.18.2 | GHSA-j687-52p2-xcff | moderate | <6.1.6 | Page uses `define:vars` with attacker data | Not used | None | None | None | No `define:vars` | Accept (condition 5 of the WP5 acceptance) |
| astro | GHSA-xr5h-phrj-8vxv | low | <6.1.10 | Server islands with replayed encrypted params | Not used (no `server:defer`, no adapter) | None | None | None | Static output | Accept |
| astro | GHSA-jrpj-wcv7-9fh9 | moderate | <6.4.6 | Untrusted attribute **names** in spread props | Spread exists with fixed names (see correction above) | None | None | None expected | Keep spread keys as literals; never spread record data | Accept, add a note to the review checklist |
| astro | GHSA-f48w-9m4c-m7f5 | moderate | <7.0.6 | Same class, incomplete fix | As above | None | None | None expected | As above | Accept |
| astro | GHSA-7pw4-f3q4-r2p2 | low | >=3.10.0 <7.0.4 | `transition:*` values on hydrated islands | Not used | None | None | None | No islands or transitions | Accept |
| astro | GHSA-4g3v-8h47-v7g6 | moderate | >=2.9.0 <=7.0.9 | View Transition animation properties from untrusted input | Not used | None | None | None | No router | Accept |
| astro | GHSA-2pvr-wf23-7pc7 | high | <6.4.6 | Server rendering with attacker Host header (prerendered error page fetch) | Not applicable: no server, no SSR | None | None | None | Static output | Accept |
| astro | GHSA-8hv8-536x-4wqp | high | <6.3.3 | Untrusted slot name | No named slots | None | None | None | None needed | Accept |
| astro | GHSA-26w7-cxv4-gfx2 | critical | <7.2.8 | AVIF image optimization on attacker image | No image pipeline, no image input | None | None (no image processed) | None | No `astro:assets` | Accept with condition 5; highest priority when upgrade is approved |
| astro | GHSA-376h-93r7-7g6f | moderate | <=7.2.3 | Server request path with the configured base | No server | None | None | None | Static hosting by GitHub Pages | Accept |
| astro | GHSA-98hj-9722-w3j8 | moderate | <7.3.2 | JSX/MDX rendering of untrusted tag content | No MDX or JSX | None | None | None | None needed | Accept |
| astro | GHSA-mh32-jxcr-mh9f | low | <=7.4.4 | Dynamic tag names from untrusted input | Tag names are literals (`Row` in `DetailPage.astro` is a code-chosen element) | None | None | None | Keep tag choice in code | Accept |
| astro | GHSA-r3h5-4585-7x3w | moderate | >=5.14.3 <=7.4.6 | `@astrojs/node` image endpoint | `@astrojs/node` is not installed | None | None | None | None needed | Accept |
| sharp 0.34.5 | GHSA-f88m-g3jw-g9cj | high | <0.35.0 | Decoding an attacker image through libvips | No image input or `astro:assets` | None | Library is installed, not invoked | None | No image processing | Accept; fixes with astro 7 |
| sharp | GHSA-rgj7-g3m4-5g8c | high | <0.35.4 | libheif on attacker HEIF | As above | None | As above | None | As above | Accept |
| sharp | GHSA-wq5f-xc86-pv6w | high | <0.35.5 | librsvg on attacker SVG | As above; inline icons in `Icon.astro` are not passed to sharp | None | As above | None | As above | Accept |
| zod 3.25.76 | GHSA-mrhx-c7xc-m3w5 | high | <4.6.6 | Validating attacker-sized constrained collections | Used by astro internals on repo content only | None | Memory use only if repo content is huge | None | None needed | Accept |
| zod-to-ts 1.2.0 | (none own; `via zod`) | high | <=1.2.0 | Follows zod | Astro internal | None | As zod | None | None | Accept |
| esbuild 0.27.7 | GHSA-g7r4-m6w7-qqqr | low | >=0.27.3 <0.28.1 | Dev server on **Windows** reads arbitrary files | `astro dev` not run on Windows or exposed; CI runs Linux | None | Only on a Windows developer using `astro dev` | None | Do not run dev server on untrusted networks | Accept |
| svgo 4.1.0 | (none own; `via css-select, css-what`) | moderate | >=2.0.0 | Follows css-what | No SVG pipeline configured | None | None | None | None | Accept |
| css-select 6.0.0 | (none own; `via css-what`) | moderate | 2.1.0 - 6.0.0 | Follows css-what | As svgo | None | None | None | None | Accept |
| css-what 7.0.0 | GHSA-4x64-245j-54h4 | moderate | >=3.0.0 <8.1.0 | Attacker selector re-emitted with raw CSS delimiters | No selector input from outside | None | None | None | None | Accept |
| css-what | GHSA-2xp8-p559-r942 | moderate | >=2.0.0 <8.1.0 | Deeply nested selector overflows the stack | As above | None | A crafted selector would only crash a build | None | None | Accept |
| css-what | GHSA-9j36-46c5-8qff | moderate | >=3.0.0 <8.1.0 | Serializing deeply nested selector AST | As above | None | As above | None | None | Accept |
| vitest 3.2.7 | (own via `@vitest/mocker` and `tinypool`); GHSA-82fw-gwwq-j7x9 listed on the node | critical (rolled up) | 0.0.95 - 4.1.10 | Running tests that use redirect mocks or attacker-controlled test code | `npm test` in CI and deploy builds; vitest sits in `dependencies` (known) | A PR author already runs code in tests; token is read-only, no secrets (VERIFIED workflow read) | Test code runs with runner privileges | None: no vitest string in dist (REPORTED) | Keep CI read-only, no secrets, no `pull_request_target` | Accept; move to `devDependencies` is queued as a separate decision (it changes only audit labeling) |
| tinypool 1.1.1 | GHSA-5gmw-xhrv-c9v3 | critical | <=2.1.0 | Prototype pollution gadget in worker options leads to code execution | Used by vitest workers; options come from vitest config in the repo | As vitest | As vitest | None | As vitest | Accept |
| tinypool | GHSA-85c8-ppgw-ccpr | critical | <2.1.2 | Prototype pollution gadget in `run()` options | As above | As vitest | As vitest | None | As vitest | Accept |
| @vitest/mocker 3.2.7 | GHSA-82fw-gwwq-j7x9 | moderate | >=2.1.0 <4.1.11 | Path traversal or file read through a redirect mock | Only if a test uses redirect mocks; read the tests: UNKNOWN (not grepped here) | As vitest | As vitest | None | None | Accept |
| @vitest/mocker | GHSA-qxg6-89mg-rqv8 | moderate | >=2.1.0-beta.7 <4.1.12 | Code injection via unauthenticated manual mock registration | Needs the vitest dev server reachable | None (no UI or API server in CI) | Developer machine only | None | Do not run vitest UI or API server on shared networks | Accept |

Wrapper packages with no own advisory ID in the audit output (`zod-to-ts`, `svgo`, `css-select`) are counted because `npm audit` lists them as findings through `via`. Totals are in section 1.2.

### 1.2 Per-package summary (the 11 findings)

| # | Package | Severity | Installed | Advisory IDs (count) | Direct | Fix |
|---|---|---|---|---|---|---|
| 1 | astro | critical | 5.18.2 | 13 | yes | astro 7.4.14 (major, not approved) |
| 2 | sharp | high | 0.34.5 | 3 | no | with astro 7 |
| 3 | zod | high | 3.25.76 | 1 | no | with astro 7 |
| 4 | zod-to-ts | high | 1.2.0 | 0 (via zod) | no | with astro 7 |
| 5 | esbuild | low | 0.27.7 | 1 | no | with astro 7 |
| 6 | svgo | moderate | 4.1.0 | 0 (via css-what) | no | with astro 7 |
| 7 | css-select | moderate | 6.0.0 | 0 (via css-what) | no | with astro 7 |
| 8 | css-what | moderate | 7.0.0 | 3 | no | with astro 7 |
| 9 | vitest | critical | 3.2.7 | 0 own (same GHSA-82fw as @vitest/mocker, plus via) | yes | vitest 5.1.2 (major, not approved) |
| 10 | tinypool | critical | 1.1.1 | 2 | no | with vitest 5 |
| 11 | @vitest/mocker | moderate | 3.2.7 | 2 | no | with vitest 5 |

Unique GHSA IDs in the output: 13 (astro) + 3 (sharp) + 1 (zod) + 1 (esbuild) + 3 (css-what) + 2 (tinypool) + 2 (@vitest/mocker) = 25. GHSA-82fw-gwwq-j7x9 is also printed on the vitest node itself, which is the same advisory and is not counted again. VERIFIED from the audit output; the raw JSON is not committed.

### 1.3 Reachability and impact by area

| Area | Result | Label |
|---|---|---|
| Public artifact (`site/dist`, Preview artifact) | No advisory reaches visitors. Output is static HTML and CSS, no server code, no image optimization output, no test runner code | VERIFIED for grep and static config; INFERENCE for the advisory conditions (titles only) |
| CI (`build.yml`) | Test and build code of a PR runs on a runner with a read-only token. The vitest and tinypool flaws need attacker-controlled test code or config, which a PR author already supplies. No added privilege | INFERENCE |
| Build environment | Reachable only if the repo content becomes attacker-controlled (zod memory, css-what crash) or a Windows developer runs `astro dev` | INFERENCE |
| Deploy workflows | Same npm commands, but manual, main-only or preview branch only, flag gated, `pages: write` held in a job that runs no npm | VERIFIED (WP3 item 8, WP5) |

### 1.4 Decision

Recommendation (human decides; not recorded as approved): **conditional acceptance of all 11 for Phase 1**, with no upgrade now. The WP5 acceptance conditions 1 to 7 in `docs/ops/npm-audit-triage.md` still apply. Added conditions from this WP:

1. Never spread record or request data into element attributes (the spread advisories concern attribute names). The two existing spreads use literal keys. Add a review line for that.
2. When Astro 7 and Vitest 5 are separately approved, upgrade in one task with a full rebuild, `astro check`, vitest and a browser check, and start with the critical `GHSA-26w7-cxv4-gfx2` (AVIF) and tinypool IDs when sequencing.
3. Fix candidates that need no major upgrade: none (VERIFIED: every `fixAvailable` is `isSemVerMajor: true`).
4. Optional hygiene, no version change: move `vitest` to `devDependencies` and add an `npm audit` report step that does not fail the build. Both need a human decision and an edit outside this WP.
5. `pip-audit`: NOT_EXECUTED. Python side uses the standard library plus unpinned `pytest` in CI (F-DEP-02, REPORTED).

## 2. Node 20 target Actions: official versions and plan

Source: `gh api` REST reads of `actions/*` repositories on 2026-12-10 (`releases/latest`, `contents/action.yml?ref=<tag>`). VERIFIED. This confirms WP6 (REPORTED, same data).

| Action | Pinned now (deploy workflows) | `build.yml` now | Latest release (published) | Recommended major | `runs.using` at recommended major |
|---|---|---|---|---|---|
| `actions/checkout` | v4 | v6 | v7.0.1 (2026-07-20) | v6 (v7 optional later) | node24 (VERIFIED `action.yml@v6`) |
| `actions/setup-node` | v4 | v6 | v7.2.0 (2026-12-02) | v6 | node24 (VERIFIED) |
| `actions/setup-python` | v5 (preview) | v6 | v7.1.0 (2026-10-22) | v6 | node24 (VERIFIED) |
| `actions/upload-pages-artifact` | v3 | not used | v5.0.0 (2026-04-10) | v5 | composite; calls `actions/upload-artifact@bbbca2d... # v7.0.0` (VERIFIED) |
| `actions/deploy-pages` | v4 | not used | v5.0.1 (2026-09-01) | v5 | node24 (VERIFIED) |

Choice of v6 for checkout, setup-node and setup-python follows the already merged `build.yml` change (commit `1e32dcc`), so all three workflows use one major line. The v7 lines add ESM and behavior changes (WP6 section 2) that do not matter here, but a jump needs its own check. Not required to remove the Node 20 warning.

### 2.1 Update plan (NOT applied, `.github/` is untouched)

| Step | Change | Files | Risk |
|---|---|---|---|
| 1 | `build.yml`: already on v6. No change | `.github/workflows/build.yml` | Done. See CI evidence in section 3 |
| 2 | `deploy-pages.yml`: `checkout@v4` to `@v6`, `setup-node@v4` to `@v6`, `upload-pages-artifact@v3` to `@v5`, `deploy-pages@v4` to `@v5` (lines 69, 70, 84, 99). Official build has no dotfiles, so no `include-hidden-files` needed | `.github/workflows/deploy-pages.yml` | Low. Inert and guarded; behavior NOT_EXECUTED |
| 3 | `deploy-preview-pages.yml`: `checkout@v4` to `@v6` (line 140 and the other use), `setup-node@v4` to `@v6` (143), `setup-python@v5` to `@v6` (148), `upload-pages-artifact@v3` to `@v5` (177), `deploy-pages@v4` to `@v5` (205). On the upload step add `include-hidden-files: true` | `.github/workflows/deploy-preview-pages.yml` | Medium. Since upload-pages-artifact v4 hidden files are excluded by default (`--exclude=.[^/]*`, VERIFIED in `action.yml@v5` lines 37 to 39). `scripts/preview_artifact.py` writes `.nojekyll` at the artifact root (line 93, in `ROOT_FILES`), so without the input the file is dropped and Pages would run Jekyll |
| 4 | Update the exact-list test | `tests/adp/test_preview_workflow.py` lines 60 to 61 | Must change together with step 3 |
| 5 | Optional: assert `include-hidden-files: "true"` in the preview workflow text in the same test file | same | Guards the `.nojekyll` regression |

Exact test line change (lines 60 to 61):

```
-    assert uses == ["actions/checkout@v4", "actions/deploy-pages@v4", "actions/setup-node@v4",
-                    "actions/setup-python@v5", "actions/upload-pages-artifact@v3"]
+    assert uses == ["actions/checkout@v6", "actions/deploy-pages@v5", "actions/setup-node@v6",
+                    "actions/setup-python@v6", "actions/upload-pages-artifact@v5"]
```

Exact workflow step change for the preview upload (current lines 78 to 80):

```
-      - uses: actions/upload-pages-artifact@v3
-        with:
-          path: preview-build
+      - uses: actions/upload-pages-artifact@v5
+        with:
+          path: preview-build
+          include-hidden-files: true
```

Order and gating: apply steps 2 to 5 in one reviewed PR. Merge needs no workflow dispatch. The first real run of the changed deploy workflows is a separate, human-approved operation (NOT_EXECUTED here). Runner minimum for Node 24 actions is v2.327.1 (REPORTED, WP6); `ubuntu-latest` satisfies it (INFERENCE).

## 3. Read-only CI check of PR #16

Commands: `gh run list -R nobu-13/agentic-dev-pulse --workflow build.yml --limit 100`, `gh api repos/.../actions/runs/<id>`, `.../jobs`, `.../check-runs/<job id>/annotations`. REST and list only; nothing re-run or dispatched; no token printed. VERIFIED.

PR #16 (open): "feat: implement Agentic Dev Pulse Phase 1 MVP foundations", head `1b63374` (VERIFIED by `gh api repos/.../pulls/16`). `origin/feat/phase1-autonomous-mvp` equals `1b63374`.

| Run ID | Event | Head SHA | build.yml actions | Conclusion | Node 20 annotation |
|---|---|---|---|---|---|
| 48474374431 | pull_request | `1b6337484964e30044b762930d2f59ea1ee5e51b` | v6 (contains `1e32dcc`) | success (jobs `python` 148906201370, `site` 148906201865 both success) | **None**: 0 annotations on both jobs |
| 48474370224 | push | `1b6337484964e30044b762930d2f59ea1ee5e51b` | v6 | success (jobs 148906188287, 148906188620) | **None**: 0 annotations on both jobs |
| 48445571972 | pull_request | `04798d4c8a03c1a14f194d6637352e43f23324d3` | v4/v5 (before bump) | success (jobs 148808151050 `python`, 148808151577 `site`) | **Yes**, warning: "Node.js 20 is deprecated. The following actions target Node.js 20 but are being forced to run on Node.js 24: actions/checkout@v4, actions/setup-python@v5" (python job) and `actions/checkout@v4, actions/setup-node@v4` (site job). Message truncated at 200 characters in this read |
| 48445568863 | push | `04798d4` | v4/v5 | success | not read (same code) |

Findings:

- Commit `1e32dcc` (the v6 bump) has **no run of its own**: no `build.yml` run exists for that SHA (VERIFIED, 36 `build.yml` runs listed; none has head `1e32dcc`). It was pushed together with later commits. The first runs that contain the bump tested head `1b63374` (6 commits after `04798d4`, which includes `1e32dcc`). Ancestry checked with `git merge-base --is-ancestor`.
- Both runs at `1b63374` succeeded and show no Node 20 deprecation warning. The pre-bump run at `04798d4` shows the warning. The bump therefore removed the warning for `build.yml` and the v6 actions work on the hosted runner (VERIFIED).
- `deploy-preview-pages` run 48462790540 (workflow_dispatch, head `04798d4`, success) is earlier evidence of the Preview deployment; it used the v3/v4 actions. Not re-read for annotations (not needed for this WP).
- Of the 36 `build.yml` runs listed, all conclusions are `success` (VERIFIED).

### 3.1 Commits not pushed

This session's commits after `1b63374` are local only: `2d50742`, `36e180a`, `c482bd5`. No CI has run for them. **CI result for `2d50742`, `36e180a`, `c482bd5`: NOT_EXECUTED.** Any statement that the current HEAD passes CI is not supported. The Python and site tests were run locally in the earlier features of this task (see their findings), which is not a CI run.

## 4. Residual risks

| Risk | Size | Label |
|---|---|---|
| 11 npm findings remain, with no non-major fix | Low for visitors, Low to Medium for CI (PR code already runs) | INFERENCE |
| Spread attributes exist; a future change that feeds record data into attribute names would activate the Astro spread advisories | Medium if unnoticed | VERIFIED existence, INFERENCE impact |
| Deploy workflows still on Node 20 actions; GitHub forces Node 24 at run time today, which can change | Low now, grows when the forced runtime is removed | REPORTED by annotation; plan in section 2 |
| `.nojekyll` loss if `upload-pages-artifact` is raised without `include-hidden-files: true` | Medium for the next Preview deploy | VERIFIED upstream default |
| `build.yml` has no `npm audit` step and no SHA pins | Low | VERIFIED |
| Repository setting for fork PR workflow approval | UNKNOWN (human to check) | UNKNOWN |
| Current HEAD CI | NOT_EXECUTED until pushed | NOT_EXECUTED |
