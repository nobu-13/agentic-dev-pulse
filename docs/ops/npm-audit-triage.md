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

## Lint (WP7)

`ruff` 0.17.2 is available but the repo has no ruff config. With ruff defaults plus the installed rule selection, `ruff check src` reports 192 findings (171 are UP031 printf-style formatting) and the whole tree reports 603. The pyflakes and syntax rules pass: `ruff check src --select F,E9` reports no findings (VERIFIED). A full cleanup would rewrite many lines (and 417 fixes are unsafe), so it is deferred. eslint is not installed in `site/`. Adding a lint config is a separate decision.
