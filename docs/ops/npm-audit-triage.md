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

## Operational readiness re-check and recommended conditional risk acceptance (WP5)

Status: recommendation only. Formal risk acceptance is a human decision and is **not recorded** (HUMAN_APPROVED is not set).

### Re-run (VERIFIED)

`cd site && npm audit --json` (read only; no `fix`, no `--force`, no lockfile change): **8 findings, unchanged**: 1 low (esbuild), 1 moderate (@vitest/mocker), 3 high (sharp, zod, zod-to-ts), 3 critical (astro, vitest, tinypool). Direct: astro, vitest. Every `fixAvailable` is `isSemVerMajor: true` (astro 7.4.14, vitest 5.1.2). `npm audit --omit=dev` also lists all 8 because vitest sits in `dependencies`. The advisory text for astro now lists more titles than the earlier runs (for example view transitions, slot name, JSX/MDX rendering, image optimization, prerendered error page fetch); the package count and severities did not change. The titles were read from the audit output only, not from the advisories themselves.

### What runs where (VERIFIED from `.github/workflows` and `site/package.json`)

| Item | Fact |
|---|---|
| `build.yml` | Runs on `push` and `pull_request`. `permissions: contents: read`. Steps: `npm ci`, `npm run build`, `npx astro check`, `npm test`. **No `npm audit` step.** No `secrets.*`, no `pull_request_target` |
| `deploy-pages.yml` | `workflow_dispatch` only, main only, off unless `ADP_PAGES_DEPLOY_ENABLED` is `true`. `publish-check`, then `npm ci`, `npm run build`, `npm test`; the Pages artifact is `site/dist` only. `pages: write` and `id-token: write` are held by the separate `deploy` job, which runs no npm command |
| Untrusted input | `build.yml` executes the code of a pull request (tests, scripts, site sources) on a GitHub runner. The site renders `data/site-data` JSON (agent-drafted, human-reviewed) as escaped text |
| Public site build output | Static HTML and CSS. A build into a temporary directory contains no `vitest` or `tinypool` string (grep, VERIFIED). So vitest in `dependencies` changes how `npm audit --omit=dev` labels it, not what visitors receive |
| Code paths named by the astro and sharp advisories | `site/src` and `astro.config.mjs` have none of: `define:vars`, `server:defer`, `transition:` or a router, `set:html`, prop spread, `astro:assets`, `<Image>`, `<Picture>`, `client:` islands, named slots, `.mdx`, `.jsx`, `.tsx`. `output: "static"`, no adapter, no integrations (VERIFIED by grep on this date). Reading the advisories themselves was not done: INFERENCE that they do not apply |

### Recommended acceptance conditions (a human adopts or changes them)

1. No major upgrade of astro or vitest in this phase. Versions stay pinned exactly in `package.json` and the lockfile.
2. `build.yml` keeps `permissions: contents: read`, no secrets and no `pull_request_target`. Adding any secret to a workflow that runs pull request code ends the acceptance.
3. Repository setting (human, **current value UNKNOWN**): require approval before workflows run for first-time or fork contributors. Not changed here.
4. The dev server (`astro dev`, `astro preview`) and `vitest` are not run on untrusted checkouts or on a machine holding secrets.
5. The site stays static: no SSR adapter, no `@astrojs/node`, no server islands, no image optimization, no MDX or JSX, no `define:vars`, `set:html`, prop spread or view transitions. Before a release, re-run the grep in the table above. Using any of them ends the acceptance for the matching advisory and needs a fresh triage.
6. Re-run `npm audit --json` at every release and about monthly. A change in count or severity, a new direct dependency, or a non-major `fixAvailable` triggers a new triage.
7. Review date: before the Public Beta start (section 5 of `docs/design/phase-1/m1/requirements.md`) at the latest. The astro and vitest major upgrade is a separate task with a full rebuild, `astro check`, vitest and the browser check on a machine with Chromium.

### Residual risks if accepted

| Risk | Size | Note |
|---|---|---|
| A pull request author runs code on a CI runner through the vulnerable test runner or build tool | Low added risk | The author already runs code through the tests. Token is read only and no secrets are present. INFERENCE for fork behaviour (setting UNKNOWN, condition 3) |
| A developer runs a dev tool on untrusted code | Low | Procedure only (condition 4) |
| Visitors | None expected | Static output without the named features. INFERENCE until the advisories are read in full |
| A later feature (images, MDX, SSR) silently brings an advisory into reach | Medium if unnoticed | Condition 5 and 6 are manual checks. No automated test enforces the grep |
| Supply-chain risk of an upgrade deferred for longer | Grows with time | Condition 7 sets the date |

Not done: no upgrade, no `npm audit fix`, no lockfile or `package.json` change, no workflow change.

## Update 2026-12-10 (technical evidence audit, WP8)

Append-only. Earlier sections are unchanged. Full table: `docs/design/phase-1/technical-evidence-audit/wp8-dependencies-workflows.md`.

- Re-run (VERIFIED): `cd site && npm audit --json`, registry reachable. **11 findings**: 1 low, 4 moderate, 3 high, 3 critical. This replaces the count of 8 above. New since the 8-finding run: `svgo`, `css-select`, `css-what` (all moderate, via astro). 25 unique advisory IDs are listed. Every `fixAvailable` is `isSemVerMajor: true` (astro 7.4.14, vitest 5.1.2).
- No upgrade, no `npm audit fix`, no change to `site/package.json` or `site/package-lock.json`. Astro 7 and Vitest 5 are not approved.
- Reachability: unchanged conclusion (static output, no server, no image pipeline, no MDX or JSX). Correction: two components use attribute spread with literal keys (`DetailPage.astro` line 315, `UpdateCard.astro` line 46). The spread advisories concern attribute names from untrusted input, so they stay unreachable, but the earlier "no prop spread" wording was too broad. New acceptance condition 8: never spread record or request data into element attributes.
- Recommendation (human decides; not recorded as approved): conditional acceptance of all 11 under conditions 1 to 8, review before the Public Beta start.
- CI: `build.yml` runs 48474374431 (pull_request) and 48474370224 (push) on `1b63374`, both success, no Node 20 annotation. Details in the WP8 document.
