# npm audit triage (site/)

Run: `cd site && npm audit --json` on 2026-12 (VERIFIED, FEAT-007). Result before and after: 8 vulnerabilities (1 low, 1 moderate, 3 high, 3 critical). No change was made, because every available fix is a SemVer-major upgrade (`isSemVerMajor: true`): astro 5.18.2 to 7.4.14 and vitest 3.2.7 to 5.1.2. `npm audit fix --force` was NOT run and must not be run. `npm audit fix` without `--force` offers no non-breaking fix.

All of `site/` is a static build. No Astro server, server islands, SSR adapter or dev server is exposed publicly. The public site is only the built HTML in `site/dist`. INFERENCE from `site/package.json` and `astro.config` (static output); not re-verified against a deployed site because nothing is deployed.

| Package | Severity | Direct | Dev-only | Build impact | Public site impact | Fixed in |
|---|---|---|---|---|---|---|
| astro | critical | yes | no (build tool, output is static) | Runs at build time on repo content. Advisories cover `define:vars` script sanitization and server island parameter replay | Low. INFERENCE: the repo does not use `define:vars` with untrusted data or server islands. Not audited line by line | astro 7.4.14 (major) |
| sharp | high | no (via astro) | build-time image library | Used only for image processing at build. Site does not process user-supplied images | None expected. INFERENCE | with astro 7.x (major) |
| zod | high | no (via astro) | build-time | Memory exhaustion on oversized input. Input is repo-owned content | None | with astro 7.x (major) |
| zod-to-ts | high | no (via astro) | build-time | Follows zod | None | with astro 7.x (major) |
| esbuild | low | no (via astro) | dev server on Windows | Only the dev server on Windows | None | with astro 7.x (major) |
| vitest | critical | yes | yes | Test runner only. Not part of `site/dist` | None | vitest 5.1.2 (major) |
| tinypool | critical | no (via vitest) | yes | Prototype pollution in worker options, test runner only | None | with vitest 5.x (major) |
| @vitest/mocker | moderate | no (via vitest) | yes | Mock registration, test runner only | None | with vitest 5.x (major) |

## Decision

- Deferred as a human decision: upgrading astro 5 to 7 and vitest 3 to 5 changes build and test behavior and needs its own task with a full site rebuild and review.
- Risk until then: the critical findings are in build and test tooling run against repo-controlled content. Do not run the Astro dev server or vitest on untrusted checkouts or untrusted pull requests with secrets available.
- CI note: `build.yml` runs `npm ci` and the tests on pull requests. Treat fork pull requests as untrusted. REPORTED from workflow names; not re-audited here.

## Re-check (quality integration WP7, 2026-12)

- `npm audit --json` in `site/`: 8 findings (1 low, 1 moderate, 3 high, 3 critical), identical to the earlier run. VERIFIED.
- `npm audit fix --dry-run` offers no change; every `fixAvailable` entry is `isSemVerMajor: true` (astro 7.4.14, vitest 5.1.2). VERIFIED. No fix was applied, `--force` was not run. No SemVer-compatible fix exists, so nothing was changed in `package.json` or the lockfile.
- Usage path, checked in the source: `grep` over `site/src` and `astro.config.mjs` finds no `define:vars`, `server:defer` (server islands), `astro:assets`, `<Image>` or `<Picture>`. `astro.config.mjs` sets `output: "static"` and no adapter. VERIFIED. So the astro advisories on `define:vars` and server islands, and the sharp advisories (image processing), have no code path in this site. INFERENCE for the exact advisory text, which is not re-read here.

| Group | Packages | Where it runs | Reaches the browser | Reachable by outside input | Status |
|---|---|---|---|---|---|
| Build tool | astro, sharp, zod, zod-to-ts, esbuild | `npm run build` on a CI runner or a developer machine | No. `site/dist` is static HTML and CSS | Only repository content and pull request content | Deferred, major only |
| Test tool | vitest, tinypool, @vitest/mocker | `npm test` in CI and locally | No | Pull request code runs under `npm test` (REPORTED: `build.yml` runs it on pull requests) | Deferred, major only |

Impact scope: none of the 8 packages is shipped to site visitors. The exposure is the machine that builds or tests. The realistic risk is a malicious pull request whose code runs in `npm test` or `npm run build`; severity labels such as "critical" do not change that, and a vulnerable test runner adds little beyond the arbitrary code execution a pull request already gets from the test files themselves. `build.yml` runs on `push` and `pull_request` with read-only permissions and uses no secrets (VERIFIED by grep), which limits the damage. `deploy-pages.yml` is manual, main-only and inert. INFERENCE for the overall risk.

The major upgrades (astro 7, vitest 5) are not required by this task and stay a separate, human-approved task.

## Lint (WP7)

`ruff` 0.17.2 is available but the repo has no ruff config. With ruff defaults plus the installed rule selection, `ruff check src` reports 192 findings (171 are UP031 printf-style formatting) and the whole tree reports 603. The pyflakes and syntax rules pass: `ruff check src --select F,E9` reports no findings (VERIFIED). A full cleanup would rewrite many lines (and 417 fixes are unsafe), so it is deferred. eslint is not installed in `site/`. Adding a lint config is a separate decision.

## Pre-acceptance re-check (2026-12-08)

Commands run in `site/` (Node v22.23.4, npm 11.4.2): `npm ci`, `npm audit --json`, `npm audit --omit=dev --json`, `npm audit fix --dry-run`. All VERIFIED.

- **Result: 8 findings, unchanged** (1 low, 1 moderate, 3 high, 3 critical). Same packages: astro, vitest (direct); sharp, zod, zod-to-ts, esbuild (via astro); tinypool, @vitest/mocker (via vitest).
- **No SemVer-compatible fix.** Every `fixAvailable` is `isSemVerMajor: true` (astro 7.4.14, vitest 5.1.2). `npm audit fix --dry-run` changes nothing. No major upgrade was made. `package.json` and the lockfile are unchanged.
- **New detail**: the astro advisory list now also names an XSS through unescaped attribute names in spread props. `grep` over `site/src` finds no `{...props}` spread, no `define:vars`, no `server:defer`, no `set:html`, no `astro:assets`, `<Image>` or `<Picture>`. `astro.config.mjs` sets `output: "static"` and no adapter. VERIFIED. So none of the named astro or sharp code paths is used. INFERENCE for the advisory text itself, which was read only as a title.
- **Packaging observation**: vitest sits in `dependencies`, not `devDependencies`, so `npm audit --omit=dev` still lists all 8. This only affects how audit labels them. `site/dist` is static HTML and CSS, so no package is shipped to visitors either way. A human may move vitest to `devDependencies` (a small, separate change; not done here because it edits the lockfile and the task forbids package churn).

### Impact by area / 影響の整理

| Area | Affected | How | Reaches an outside attacker |
|---|---|---|---|
| Build (`npm run build`) | astro, sharp, zod, zod-to-ts | Runs on repository content on a CI runner or developer machine. No image or `define:vars` use | Only through repository or pull request content |
| Dev (`astro dev`, `vitest`) | esbuild (dev server, Windows), vitest, tinypool, @vitest/mocker | Local tools. Dev server is not exposed | Only if a developer runs them on untrusted code |
| CI/CD (`build.yml`) | astro, vitest and their dependencies | Runs `npm ci`, `npm run build`, `astro check`, `npm test` on `push` and `pull_request`. `permissions: contents: read`; no `secrets.*`, no `pull_request_target` (grep of `.github/workflows`, VERIFIED). A malicious pull request can already run code through its own tests; the vulnerable runner adds little | Pull request authors (fork PRs run with a read-only token and no secrets, REPORTED from GitHub's default fork behaviour, not tested here) |
| CI/CD (`deploy-pages.yml`) | same | Manual, main only, off unless `ADP_PAGES_DEPLOY_ENABLED` is `true`. Builds from main after `publish-check`. The build job has read-only contents; Pages write is a separate job | No (needs a human to start it) |
| Public site | none | Static output only | No |

### Decision input (a human decides; none is recorded)

| Option | What it means | Cost and risk | Needed to choose |
|---|---|---|---|
| Accept for now | Keep astro 5.18.2 and vitest 3.2.7 until a dedicated upgrade task | None now. Residual risk is limited to build and test machines (table above) | Confirmation that fork PRs get no secrets and that nobody runs the dev tools on untrusted code |
| Mitigate | Keep versions; restrict who can trigger `build.yml` (for example require approval for first-time contributors, a repository setting), keep `permissions: contents: read`, never add secrets to that workflow | Settings change by a human; no code change | Repository settings access |
| Fix | Separate task: astro 5 to 7 and vitest 3 to 5 with a full rebuild, `astro check`, vitest and the browser viewport check | Large. Breaking changes in both tools; the viewport test is NOT_EXECUTED so the visual result could not be checked here | A human-approved task and a machine with Chromium |

Not done: no major version update, no `npm audit fix --force`, no lockfile change.
