# Safety review: AI-DLC v2.1.6, v2.2.0, v2.7.0, v2.8.1, v2.11.0 to v2.11.5, v2.12.0

Scope: WP3. Status: evidence collected, semantic judgment pending a human reader. Nothing in the approved records was changed. No command in this review was run; no command is recommended here beyond what the official text itself names.

## Method and limits

- Official evidence: `CHANGELOG.md` of `awslabs/aidlc-workflows` at each version's pinned tag commit (`source_metadata.provenance.tag_commit_sha` of the approved record), fetched read only from `raw.githubusercontent.com`. The evidence line numbers in the approved records refer to the same file, so line numbers below match.
- `scripts/phase1_1_safety_review.py CL_DIR` lists every CHANGELOG line of the version's section that matches a safety trigger (CVE, pin, Guard Policy, push, delete, purge, `.env`, `--allow-root`, `--force`, credential, exit code, `AIDLC_*`, security, unattended, Breaking, Upgrade, default) and which claims cite it.
- The audit reports are not on disk. The safety themes named by the orchestrator are used as the question list. Where the official text does not support a theme for a version, the table says so.
- Result of the citation check: of 170 trigger lines in the 11 sections, 167 are cited by at least one claim. The three that are not (v2.11.3 L14 `### Security` heading, v2.11.4 L113 `aidlc version` report line, v2.11.5 L79 guide note) carry no condition or protection statement. So the open risk is not a missing citation. It is whether a cited claim keeps every condition, exception and audience, in both languages. That is a semantic judgment. A keyword hit in a claim does not show that the condition was carried over.
- "Unknown" below means the official text at that commit does not say.

## Per-version evidence (before/after, condition, audience, exception, protection impact, safe action stated by the source, unknown)

### v2.1.6 (tag-only)
- **Change (L7, L11 to L13):** approval and interview-answer checkpoints require deterministic proof that a human acted. Kiro CLI and Kiro IDE also get a `preToolUse` hook that blocks tool calls with exit code 2 while a stage awaits approval and no human has acted since the last gate resolution.
- **Condition:** the stage actually awaits approval (`[?]`) and no human acted since the last gate resolution.
- **Audience:** every harness with the gate; the `preToolUse` hook only Kiro CLI and Kiro IDE.
- **Exception:** autonomous Construction (`Construction Autonomy Mode: autonomous`) is exempt. New bypass `AIDLC_SKIP_HUMAN_PRESENCE_GUARD=1` is stated for synthetic CI runs and disables the approve/answer gate and the Kiro hook floor.
- **Protection impact:** the bypass turns the human-presence protection off. Reader must see that it is for synthetic CI only (L13).
- **Safe action (source):** none beyond the stated scope of the bypass. **Unknown:** how a real unattended pipeline should satisfy the gate is not stated.
- **Claims:** specific-changes-1, -4, -5, applicability-2, -3, how-to-use-3 carry these. Reader check: the "synthetic CI only" limit and the "disables" effect stay together in both languages.

### v2.2.0 (tag-only)
- **Change (L7, L10):** Adaptive Workflows composer; freeform `/aidlc "<description>"` now runs keyword inference and asks a one-line confirm naming the matched scope. The old static feature-default confirm is gone.
- **Audience:** everyone who starts with a freeform prompt. **Exception:** `recompose` flips only PENDING stages; chat reshaping only mid-workflow, never under autonomous Construction.
- **Protection impact:** none stated by the source. Claim `aws-developer-impact-1` (INFERENCE) says the tool grant for delegated agents on Kiro IDE is unscoped. That is an inference about a grant, and it needs the reader to confirm it against the cited line before it is relied on. **Unknown:** output format and exit codes of `validate-grid`, `detect`, `recompose` (the record already says so in unknowns-4).

### v2.7.0
- **Change (L6, L8, L9, L11, L14, L15):** 33 stages; Classic and Express are first-class scopes and Classic becomes the implicit default; `AWS_AIDLC_DEFAULT_SCOPE=feature` keeps the previous default; deterministic authority checks for human gates, plan approval, review freezes and reviewer receipts; `AIDLC_UNATTENDED=1` for drivers that submit prompts without a person.
- **Condition:** upgrades from before 2.6.124 must apply every intervening Upgrade, Breaking and migration note (L6).
- **Audience:** environments relying on the old full-lifecycle default; operators of unattended drivers; plugin teams (`/aidlc plugin sync` after upgrade); Codex and Claude Code users.
- **Protection impact:** a changed default scope changes which stages and gates run. Reader must see "default changed" next to the opt-out value.
- **Unknown:** the migration steps for releases before 2.6.124 are not in this section (the record states this in unknowns-2).

### v2.8.1
- **Change (L6, L8):** fixes in the 2.8.0 native install: Enter at a bracketed default in the first-run `aidlc config` wizard (including the final `Apply? [Y/n]` gate) now accepts the default; `aidlc update` integrity check under a normal umask; Copilot and Cursor hooks.
- **Audience:** native install users on 2.8.0. **Upgrade (source):** `aidlc update`, or the installer with `--version 2.8.1`.
- **Protection impact:** the source describes a fix of hooks that were "dead" on native Copilot and Cursor installs, which means those guard hooks did not run on 2.8.0. A reader should see that sentence.
- **CVE and pinning:** the official 2.8.1 section contains no CVE statement (search of the full section text; the only CVE text in the changelog near this version belongs to an earlier `security-patch` scope entry, line 1966 of the 2.8.1 file, which is a different release). The audit theme "CVE/pinning" is therefore NOT SUPPORTED by this section. UNVERIFIED against the audit text, which is not on disk.

### v2.11.0
- **Change (L24, L25):** changed default: Guard Policy is `off` on every shipped scope except `enterprise` (`security-patch` and `infra` were `strict`, the others `relaxed`); the `collaborators` setting is `off` except on `enterprise`.
- **Condition:** a team memory holding `Mode: strict` still wins (L24).
- **Audience:** teams on `security-patch` or `infra` that relied on `strict`; all other scopes moved from `relaxed` to `off`.
- **Exception:** `enterprise` unchanged; team memory `Mode: strict`.
- **Protection impact:** HIGH. The default protection level drops for scopes that had `strict` or `relaxed`.
- **Breaking for scripts (L26 to L28):** `testing-posture fingerprint --reapprove` retired; composed plan writes no scope file; Windows `install.ps1` behaviour under UAC.
- **Claims:** applicability-2, aws-developer-impact-1, how-to-use-15 cite L24. Reader check: the previous values per scope and the team-memory override appear in both languages, and the text does not read as a recommendation to leave the default.

### v2.11.1
- **Change (L26):** `install.sh` and `aidlc uninstall` take opt-in `--allow-root` (or `AIDLC_ALLOW_ROOT=1`) for containers and CI where root is the only user; without it, and under `sudo`, root is still refused. A project's `.env` no longer reaches the engine or the tools it starts; the native engine never runs a project's bunfig preload.
- **Change (L37):** on Kiro CLI and Kiro IDE a push or a recursive delete asks first. Turning a check off applies at once and offers to turn it off everywhere.
- **Change (L28):** `aidlc config` refresh stops instead of overwriting an agent file you edited; a conflict names the config command that takes `--force`.
- **Protection impact:** `--allow-root` weakens the root refusal when set; the `.env` change removes an exposure path; the push and recursive-delete confirmation exists only on the two Kiro harnesses (condition) and could be misread as universal.
- **Coverage in claims:** "recursive delete" appears in 4 English claims, "push" 5, `.env` 2, `--allow-root` 4 (en and ja), `--force` 1. The Japanese claims do not contain the English phrase "recursive delete"; whether they say it in Japanese is a reader check. **Unknown:** what `--force` overwrites is not described beyond L28.

### v2.11.2
- **Change (L87 to L89):** breaking for scripts: a copied project's `config` with no `--from` (for example `config --force` or `--yes`) in a project with no `.aidlc-version` pin on a machine that also has a native `aidlc` is treated differently; a run that does not set `AIDLC_UNATTENDED=1` and is not in autonomous Construction is treated as a person driving; on Claude Code an Amazon Bedrock answer goes to the git-ignored `.claude/settings.local.json` and `harness.json` no longer holds the AWS profile.
- **Change (L30):** the review summary says which open findings Approve accepts as risk and who decided; findings changed after review read `Changed after review` (under Guard Policy off or relaxed; under strict a changed file is reviewed again).
- **Change (L56):** `/aidlc intent add-repo` clones with your own git and credentials.
- **Audience:** scripts and CI jobs that refresh a copied project, drive AI-DLC without `AIDLC_UNATTENDED=1`, or take Bedrock settings from the committed project (L10).
- **Protection impact:** credentials location moves; approval wording distinguishes accepted-as-risk findings from fixed ones. Claims specific-changes-25 and -28 carry the finding wording; specific-changes-43 carries credentials in both languages. **Unknown:** the exact CI configuration change needed is only as named in L87 to L89.

### v2.11.3
- **Change (L16):** the native `aidlc` is built with Bun 1.4.4, which fixes CVE-2026-111497, an out-of-bounds write in Bun's bundled Brotli decoder that CISA lists as exploited in the wild. A native `aidlc` 2.11.2 or earlier is exposed (the line continues in the source). The CVE id appears in 3 English and 3 Japanese claims.
- **Change (L43):** under Guard Policy strict, a change you ask for in the main checkout while Units are built goes in and is kept when they land (guard scope while Units build side by side).
- **Change (L48, L82):** a system package install no approved plan names is held, in unattended runs too.
- **Condition for guard scope:** the L43 statement is limited to Guard Policy strict and to side-by-side builds. The word "across sessions" does not occur in the 2.11.3 section, so the audit theme "guard scope across sessions" is NOT SUPPORTED by a literal reading; the nearest text is L223 (a bare `/aidlc` in a new session carries on). UNVERIFIED against the audit text.
- **Protection impact:** upgrade urgency for the CVE; installs of unrequested system packages are now confirmed.

### v2.11.4
- **Change (L14, L137 to L146):** Kiro harness names change (`--harness kiro` now Kiro IDE and Kiro CLI v3; `kiro-v2` for CLI V2); `infra` plan runs 15 stages instead of 13 with a code plan approval (L145); `aidlc unit` commands exit 0 or 2 on `--help` or an unknown word (L140); system package install held in unattended runs also on finished work (L144); `copilot -p` jobs need an added `--allow-tool` for the engine (L138); share, push and publish questions name the files they commit (L73).
- **AWS impact:** the `infra` plan writes Terraform or CDK under the person's code plan approval, runs only static checks in Build and Test, and applies what was approved in Environment Provisioning. The CHANGELOG names no AWS service change beyond the `infra` plan (the record's aws-developer-impact-3 says so). The class of aws-developer-impact-1 is DIRECT_IMPACT with only "CDK" as an AWS term; `adp.aws_impact` flags it (REVIEW). Whether "applies what you approved" is a direct effect on the user's AWS resources depends on the target of the plan, which the section does not state. **Unknown:** the target cloud and account of the `infra` plan.
- **Conditions:** breaking-for-scripts lines carry per-script conditions (L10, L137 to L146). The count of "breaking" in the section is 11 and in the claims 1; the claims state the conditions as separate items, so the reader check is that each condition keeps its audience.

### v2.11.5
- **Change (L52):** `aidlc engine worktree purge` and `restore` refuse a word they do not read (for example `purge --slug payments 30`), where purge deleted every parked attempt for that slug, "the only copies kept". `list` and `info` refuse too (breaking for scripts, L100).
- **Change (L21):** under a Guard Policy locked at strict, a request typed with a lower setting starts at the team's strict.
- **Change (L47):** "Approve it as it is" at a Unit checkpoint approves a Unit whose check did not pass, in one step, recorded with the words and the failed run.
- **Change (L71, L97):** `aidlc config` no longer downgrades a project set up with a newer AI-DLC; it exits 5 with the step to take.
- **Protection impact:** the old behaviour deleted copies that exist nowhere else; the claims carry "the only copies kept" for the purge. Both the old and new behaviour of purge are in 7 English and 7 Japanese claims. **Unknown:** how to recover parked attempts already deleted is not stated.

### v2.12.0
- **Change (L125, L128, L133):** new team work on a remote keeps each Unit's record under `refs/aidlc/claims/...` in the Unit's own code repository; AI-DLC's own files at the top of `aidlc/` move; on a copy install the commands run as `bun --config=<harness folder>/tools/aidlc-bunfig.toml --no-env-file ...`; on a copy install AI-DLC's own hooks no longer run a `preload` from the project's `bunfig.toml` or load its `.env` (L93).
- **Change (L21, L28):** pushing a Unit is offered with the files named; `/aidlc intent delete <name>` removes a set-aside piece of work in one step: its folder, its place in the list, and the code its Bolts made (the line continues in the source).
- **Change (L62):** at a Unit or walking skeleton checkpoint whose check ran to its end and did not pass, "approve it as it is" goes through, unless the team locked Guard Policy to strict (approval scope).
- **Exit codes:** L121 to L135 list changed exit codes (for example 4 to 0, 2 for repairs and for `workspace-sync` without a `url`). The word "exit" appears in 34 English claims and 0 Japanese claims; Japanese uses 終了コード, so this count means nothing. Reader check: per command, the old and new exit code match the official line in both languages.
- **Environment variables:** no `AIDLC_*` variable appears in the 2.12.0 section; the audit theme "env vars" is NOT SUPPORTED as an `AIDLC_*` omission. The `--no-env-file` and bunfig statements above are the environment-related text.
- **Unknown:** what `intent delete` does to the Bolts' code beyond the line is not visible in the trigger line.

## Findings to carry into the review (candidates, not defects)

| ID | Version | Candidate | Basis | Status |
| --- | --- | --- | --- | --- |
| SR-01 | v2.11.0 | Previous Guard Policy value per scope and the `Mode: strict` override must both be visible | L24 | semantic review pending |
| SR-02 | v2.11.1 | Push and recursive-delete confirmation is limited to Kiro CLI and Kiro IDE | L37 | semantic review pending |
| SR-03 | v2.11.1 | `--allow-root` is opt-in and weakens the root refusal when set | L26 | semantic review pending |
| SR-04 | v2.11.2 | accepted-as-risk findings vs fixed findings, and the strict exception | L30 | semantic review pending |
| SR-05 | v2.11.4 | aws-developer-impact-1 DIRECT_IMPACT with CDK only | `adp.aws_impact` | REVIEW finding, reproducible |
| SR-06 | v2.11.5 | purge deleted "the only copies kept" before the fix | L52 | semantic review pending |
| SR-07 | v2.12.0 | exit code old/new pairs per command | L121 to L135 | semantic review pending |
| SR-08 | v2.12.0 | approval of a failed check is blocked only when the team locked strict | L62 | semantic review pending |
| SR-09 | v2.8.1, v2.11.3, v2.12.0 | audit themes CVE/pinning, guard scope across sessions, env vars not supported by a literal reading | search of sections | UNVERIFIED against the audit text |

How these were checked is reproducible with `scripts/phase1_1_safety_review.py` and `tests/adp/test_adp_phase11_safety_review.py` (offline part). A human reader decides each row.
