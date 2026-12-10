# WP3: AI-DLC fact check (v2.11.5 and v2.11.4)

Status: AI cross-check complete. This is NOT human verification and NOT an independent model review. Nothing is approved or published.

## Method

- Subject: the existing analyses in `docs/evidence/phase-1/final-refinement/aidlc-final/` (unchanged). Every claim of both records is classified.
- Sources used (permitted only): `aidlc-git-files`, `aidlc-tags`, `aidlc-release-meta`. The Release Notes body (`aidlc-release-notes`, permission UNCONFIRMED) was not read. No kiro.dev, Issues or Pull Requests.
- Pinned upstream: v2.11.5 = `30d674ed196c7051222130ce344bf513c82eff2b`, v2.11.4 = `61fdb122428d86b56b7e8d598787095f2c97d3e1` (tag-to-commit mapping read with `gh api repos/awslabs/aidlc-workflows/git/ref/tags/<tag>`, both lightweight tags pointing at those commits; VERIFIED). Files were read from `raw.githubusercontent.com` at those commits (VERIFIED, network was available).
- Per claim: (1) every cited reference re-verified at the pinned commit (line, line hash, quote, range hash, blob SHA); (2) mechanical grounding: every code span, version number and number of the English claim text must occur in the cited lines; (3) for the claims marked `AI_READ` the auditing agent opened the cited lines and compared meaning (long lines were displayed cut at a few hundred characters). Claims marked `AI_TOKEN_CHECK` got only (1) and (2) plus a skim.
- Classes: SUPPORTED, PARTIALLY_SUPPORTED, UNSUPPORTED, CONTRADICTED (FACT claims), INFERENCE and UNKNOWN (claims that declare themselves so; kept as declared, with the basis checked for existence only).
- Behavior labels: every command behavior in both articles is `NOT_EXECUTED`. It is documented (CHANGELOG, guides) or implemented in code at the pinned commit. Upstream measurements (for example 0.49 s to 0.23 s per call, 3 to 12 approval cards to none) are `REPORTED`, not reproduced.
- Machine-readable result: `docs/evidence/phase-1/technical-evidence-audit/claim-audit.json`.

## Result

| version | claims | SUPPORTED | PARTIALLY_SUPPORTED | UNSUPPORTED | CONTRADICTED | INFERENCE | UNKNOWN |
|---|---|---|---|---|---|---|---|
| v2.11.5 | 53 | 42 | 3 | 0 | 0 | 3 | 5 |
| v2.11.4 | 68 | 53 | 3 | 0 | 0 | 8 | 4 |

No claim was classified UNSUPPORTED or CONTRADICTED at the depth checked. That is not a statement that none exists: `AI_TOKEN_CHECK` claims were not read line by line against their sources.

Depth of check of the FACT claims:

| version | FACT claims | AI_READ | AI_TOKEN_CHECK |
|---|---|---|---|
| v2.11.5 | 45 | 27 | 18 |
| v2.11.4 | 56 | 23 | 33 |

## Focus areas

| focus (topic tag) | v2.11.5 claims | v2.11.5 not SUPPORTED | v2.11.4 claims | v2.11.4 not SUPPORTED |
|---|---|---|---|---|
| BREAKING_CHANGE | 20 | 5 | 30 | 5 |
| CLI_BEHAVIOR | 29 | 6 | 32 | 5 |
| EXIT_CODE | 14 | 4 | 7 | 0 |
| VERSION_COMPAT | 14 | 3 | 21 | 3 |
| KIRO_RELATION | 12 | 2 | 14 | 4 |
| AWS_IMPACT | 2 | 2 | 3 | 2 |
| APPLICABILITY_CONSTRAINT | 16 | 1 | 18 | 1 |

Topic tags are assigned mechanically from the claim text and section (exit code wording, `Breaking for scripts` lines, `aidlc` commands or flags, version words, `Kiro`, the AWS section, applicability and constraints). One claim can carry several tags.

## Findings (claims that are not plainly SUPPORTED)

- **v2.11.5 `specific-changes-2`: PARTIALLY_SUPPORTED** (CLI_BEHAVIOR, VERSION_COMPAT). CHANGELOG line 72 names four cases that get one line with their own step: a copied install, a pinned project, a package manager's install and an unattended run. The claim says 'other installs and unattended runs', which drops the pinned project. Candidate action: TEXT_CORRECTED.
- **v2.11.5 `aws-developer-impact-2`: INFERENCE** (BREAKING_CHANGE, CLI_BEHAVIOR, AWS_IMPACT). WEAK_AWS_LINK: the item states itself that no source mentions AWS and that an AWS pipeline running these commands is an assumption. The impact is generic CI/CD, not AWS-specific. Removed in the candidate. Candidate action: REMOVED.
- **v2.11.5 `applicability-1`: PARTIALLY_SUPPORTED** (BREAKING_CHANGE, CLI_BEHAVIOR, VERSION_COMPAT, APPLICABILITY_CONSTRAINT). CHANGELOG line 71 (r1): the question is asked 'at a terminal on a native install'. The claim drops the terminal condition; line 72 says an unattended run only gets one line. Candidate action: TEXT_CORRECTED.
- **v2.11.5 `compatibility-2`: PARTIALLY_SUPPORTED** (EXIT_CODE, BREAKING_CHANGE, CLI_BEHAVIOR, VERSION_COMPAT). aidlc-doctor.ts L584-597: emitDoctorUsage prints JSON only when --json is set; otherwise it prints the message as plain text (exit 2 either way). The claim says the usage errors print JSON, which also covers '--export with --quiet' and '--output without --export' without --json, where no JSON is printed. Candidate action: TEXT_CORRECTED.
- **v2.11.4 `specific-changes-10`: PARTIALLY_SUPPORTED** (VERSION_COMPAT). CITATION_GAP: the claim lists `skeleton: on`; in core/scopes/aidlc-infra.md it is at line 9, but the cited ranges are L10 and L10-L15. The value is true at the pinned commit; the evidence does not cover it. Removed from the candidate claim. Candidate action: TEXT_CORRECTED.
- **v2.11.4 `how-to-use-2`: PARTIALLY_SUPPORTED** (CLI_BEHAVIOR, KIRO_RELATION). OVERGENERAL_ADVICE: the claim tells every script that refreshes a Kiro CLI (V2) project to pass --harness kiro-v2. CHANGELOG line 8 says a refresh keeps the project's harness, so only scripts that pass `--harness kiro` need to change. Candidate action: TEXT_CORRECTED.
- **v2.11.4 `security-considerations-2`: PARTIALLY_SUPPORTED** (BREAKING_CHANGE, CLI_BEHAVIOR, VERSION_COMPAT). LOOSE_PARAPHRASE: CHANGELOG line 144 says such an install 'is held in unattended runs'. The claim says an unattended job 'no longer installs' it, drops the condition 'which no approved plan names', and replaces it with 'nobody asked for'. Candidate action: TEXT_CORRECTED.

## Observations that changed no classification

- v2.11.5 `unknowns-3` (can doctor `status` disagree with its exit code?) stays UNKNOWN because the cited range is `aidlc-doctor.ts` L584-L739. Reading the same file at the pinned commit outside that range (VERIFIED): `withWorkflowFindings` (L428-L436) copies the report and only adds `warn` rows and increments `warnings`, so `shown.failed` equals `report.failed`. From the code, `status: failed` goes with `report.failed > 0`, which gives exit 1 unless the update state is `invalid-config` (exit 2). `collectDoctorReport` was not read. Because that text is not in the evidence of the record, the candidate keeps the UNKNOWN. To resolve it, a new analysis run would need the range L420-L440 as a supplement.
- v2.11.4 `aws-developer-impact-1` is `DIRECT_IMPACT` with a stage file that says `condition: Execute when AWS environments need provisioning or validation` (cited quote) and the scopes guide's `CDK/CloudFormation updates`. Supported as documentation of the stage. It is not a statement that the stage was executed or that AWS accounts are touched; the analysis already says so (`aws-developer-impact-3`, UNKNOWN).
- v2.11.4 `constraints-1` and `unknowns-1` (plan approval for unattended `infra` runs): the scope file says plan approval is lowered for "undirected work" and does not define it. Both stay open as the analysis states. Nothing here resolves it.
- The registry marks the three sources `GRANTED`, but the grant text says `Agent-proposed ... Not verified by a human`. Terms of use are therefore UNKNOWN until a human confirms them (see WP4).

## Claim table

Columns: class, depth, topics, number of references, first pinned permalink. The full machine-readable table is in `claim-audit.json`.

### v2.11.5

| claim | kind | class | depth | topics | refs | first permalink |
|---|---|---|---|---|---|---|
| specific-changes-1 | FACT | SUPPORTED | AI_READ | EXIT_CODE BREAKING_CHANGE CLI_BEHAVIOR VERSION_COMPAT | 4 | https://github.com/awslabs/aidlc-workflows/blob/30d674ed196c7051222130ce344bf513c82eff2b/CHANGELOG.md#L97 |
| specific-changes-2 | FACT | PARTIALLY_SUPPORTED | AI_READ | CLI_BEHAVIOR VERSION_COMPAT | 1 | https://github.com/awslabs/aidlc-workflows/blob/30d674ed196c7051222130ce344bf513c82eff2b/CHANGELOG.md#L72 |
| specific-changes-3 | FACT | SUPPORTED | AI_READ | EXIT_CODE BREAKING_CHANGE CLI_BEHAVIOR VERSION_COMPAT | 3 | https://github.com/awslabs/aidlc-workflows/blob/30d674ed196c7051222130ce344bf513c82eff2b/CHANGELOG.md#L98 |
| specific-changes-4 | FACT | SUPPORTED | AI_READ | EXIT_CODE BREAKING_CHANGE CLI_BEHAVIOR | 2 | https://github.com/awslabs/aidlc-workflows/blob/30d674ed196c7051222130ce344bf513c82eff2b/CHANGELOG.md#L76 |
| specific-changes-5 | FACT | SUPPORTED | AI_READ | EXIT_CODE BREAKING_CHANGE CLI_BEHAVIOR | 3 | https://github.com/awslabs/aidlc-workflows/blob/30d674ed196c7051222130ce344bf513c82eff2b/CHANGELOG.md#L100 |
| specific-changes-6 | FACT | SUPPORTED | AI_READ | EXIT_CODE BREAKING_CHANGE CLI_BEHAVIOR | 3 | https://github.com/awslabs/aidlc-workflows/blob/30d674ed196c7051222130ce344bf513c82eff2b/CHANGELOG.md#L83 |
| specific-changes-7 | FACT | SUPPORTED | AI_READ | EXIT_CODE BREAKING_CHANGE CLI_BEHAVIOR KIRO_RELATION | 3 | https://github.com/awslabs/aidlc-workflows/blob/30d674ed196c7051222130ce344bf513c82eff2b/CHANGELOG.md#L102 |
| specific-changes-8 | FACT | SUPPORTED | AI_READ | CLI_BEHAVIOR VERSION_COMPAT KIRO_RELATION | 2 | https://github.com/awslabs/aidlc-workflows/blob/30d674ed196c7051222130ce344bf513c82eff2b/CHANGELOG.md#L91 |
| specific-changes-9 | FACT | SUPPORTED | AI_READ | CLI_BEHAVIOR KIRO_RELATION | 2 | https://github.com/awslabs/aidlc-workflows/blob/30d674ed196c7051222130ce344bf513c82eff2b/CHANGELOG.md#L12 |
| specific-changes-10 | FACT | SUPPORTED | AI_READ | CLI_BEHAVIOR KIRO_RELATION | 3 | https://github.com/awslabs/aidlc-workflows/blob/30d674ed196c7051222130ce344bf513c82eff2b/CHANGELOG.md#L16 |
| specific-changes-11 | FACT | SUPPORTED | AI_READ | CLI_BEHAVIOR | 3 | https://github.com/awslabs/aidlc-workflows/blob/30d674ed196c7051222130ce344bf513c82eff2b/CHANGELOG.md#L27 |
| specific-changes-12 | FACT | SUPPORTED | AI_READ | CLI_BEHAVIOR | 4 | https://github.com/awslabs/aidlc-workflows/blob/30d674ed196c7051222130ce344bf513c82eff2b/CHANGELOG.md#L29 |
| specific-changes-13 | FACT | SUPPORTED | AI_READ |  | 1 | https://github.com/awslabs/aidlc-workflows/blob/30d674ed196c7051222130ce344bf513c82eff2b/CHANGELOG.md#L37-L41 |
| specific-changes-14 | FACT | SUPPORTED | AI_READ |  | 5 | https://github.com/awslabs/aidlc-workflows/blob/30d674ed196c7051222130ce344bf513c82eff2b/CHANGELOG.md#L47 |
| specific-changes-15 | FACT | SUPPORTED | AI_READ |  | 3 | https://github.com/awslabs/aidlc-workflows/blob/30d674ed196c7051222130ce344bf513c82eff2b/CHANGELOG.md#L49 |
| specific-changes-16 | FACT | SUPPORTED | AI_READ | CLI_BEHAVIOR VERSION_COMPAT | 3 | https://github.com/awslabs/aidlc-workflows/blob/30d674ed196c7051222130ce344bf513c82eff2b/CHANGELOG.md#L58 |
| specific-changes-17 | FACT | SUPPORTED | AI_READ |  | 1 | https://github.com/awslabs/aidlc-workflows/blob/30d674ed196c7051222130ce344bf513c82eff2b/CHANGELOG.md#L65 |
| specific-changes-18 | FACT | SUPPORTED | AI_READ | CLI_BEHAVIOR VERSION_COMPAT | 2 | https://github.com/awslabs/aidlc-workflows/blob/30d674ed196c7051222130ce344bf513c82eff2b/CHANGELOG.md#L74 |
| specific-changes-19 | FACT | SUPPORTED | AI_READ |  | 6 | https://github.com/awslabs/aidlc-workflows/blob/30d674ed196c7051222130ce344bf513c82eff2b/CHANGELOG.md#L66 |
| aws-developer-impact-1 | UNKNOWN | UNKNOWN | NOT_APPLICABLE | KIRO_RELATION AWS_IMPACT | 0 |  |
| aws-developer-impact-2 | INFERENCE | INFERENCE | NOT_APPLICABLE | BREAKING_CHANGE CLI_BEHAVIOR AWS_IMPACT | 2 | https://github.com/awslabs/aidlc-workflows/blob/30d674ed196c7051222130ce344bf513c82eff2b/CHANGELOG.md#L10 |
| use-cases-1 | INFERENCE | INFERENCE | NOT_APPLICABLE | BREAKING_CHANGE | 2 | https://github.com/awslabs/aidlc-workflows/blob/30d674ed196c7051222130ce344bf513c82eff2b/CHANGELOG.md#L71 |
| how-to-use-1 | FACT | SUPPORTED | AI_READ | CLI_BEHAVIOR VERSION_COMPAT | 1 | https://github.com/awslabs/aidlc-workflows/blob/30d674ed196c7051222130ce344bf513c82eff2b/CHANGELOG.md#L10 |
| how-to-use-2 | INFERENCE | INFERENCE | NOT_APPLICABLE | EXIT_CODE BREAKING_CHANGE CLI_BEHAVIOR | 1 | https://github.com/awslabs/aidlc-workflows/blob/30d674ed196c7051222130ce344bf513c82eff2b/CHANGELOG.md#L97 |
| how-to-use-3 | FACT | SUPPORTED | AI_TOKEN_CHECK | EXIT_CODE BREAKING_CHANGE CLI_BEHAVIOR | 4 | https://github.com/awslabs/aidlc-workflows/blob/30d674ed196c7051222130ce344bf513c82eff2b/CHANGELOG.md#L76 |
| how-to-use-4 | FACT | SUPPORTED | AI_TOKEN_CHECK | CLI_BEHAVIOR | 1 | https://github.com/awslabs/aidlc-workflows/blob/30d674ed196c7051222130ce344bf513c82eff2b/CHANGELOG.md#L56 |
| how-to-use-5 | FACT | SUPPORTED | AI_READ | EXIT_CODE BREAKING_CHANGE | 2 | https://github.com/awslabs/aidlc-workflows/blob/30d674ed196c7051222130ce344bf513c82eff2b/CHANGELOG.md#L73 |
| how-to-use-6 | FACT | SUPPORTED | AI_TOKEN_CHECK | CLI_BEHAVIOR KIRO_RELATION | 2 | https://github.com/awslabs/aidlc-workflows/blob/30d674ed196c7051222130ce344bf513c82eff2b/CHANGELOG.md#L91 |
| how-to-use-7 | FACT | SUPPORTED | AI_TOKEN_CHECK | CLI_BEHAVIOR KIRO_RELATION | 1 | https://github.com/awslabs/aidlc-workflows/blob/30d674ed196c7051222130ce344bf513c82eff2b/CHANGELOG.md#L12 |
| applicability-1 | FACT | PARTIALLY_SUPPORTED | AI_TOKEN_CHECK | BREAKING_CHANGE CLI_BEHAVIOR VERSION_COMPAT APPLICABILITY_CONSTRAINT | 3 | https://github.com/awslabs/aidlc-workflows/blob/30d674ed196c7051222130ce344bf513c82eff2b/CHANGELOG.md#L71 |
| applicability-2 | FACT | SUPPORTED | AI_TOKEN_CHECK | BREAKING_CHANGE VERSION_COMPAT APPLICABILITY_CONSTRAINT | 2 | https://github.com/awslabs/aidlc-workflows/blob/30d674ed196c7051222130ce344bf513c82eff2b/CHANGELOG.md#L56 |
| applicability-3 | FACT | SUPPORTED | AI_TOKEN_CHECK | BREAKING_CHANGE CLI_BEHAVIOR APPLICABILITY_CONSTRAINT | 4 | https://github.com/awslabs/aidlc-workflows/blob/30d674ed196c7051222130ce344bf513c82eff2b/CHANGELOG.md#L76 |
| applicability-4 | FACT | SUPPORTED | AI_TOKEN_CHECK | BREAKING_CHANGE APPLICABILITY_CONSTRAINT | 3 | https://github.com/awslabs/aidlc-workflows/blob/30d674ed196c7051222130ce344bf513c82eff2b/CHANGELOG.md#L83 |
| applicability-5 | FACT | SUPPORTED | AI_TOKEN_CHECK | BREAKING_CHANGE CLI_BEHAVIOR KIRO_RELATION APPLICABILITY_CONSTRAINT | 6 | https://github.com/awslabs/aidlc-workflows/blob/30d674ed196c7051222130ce344bf513c82eff2b/CHANGELOG.md#L73 |
| applicability-6 | FACT | SUPPORTED | AI_TOKEN_CHECK | VERSION_COMPAT KIRO_RELATION APPLICABILITY_CONSTRAINT | 3 | https://github.com/awslabs/aidlc-workflows/blob/30d674ed196c7051222130ce344bf513c82eff2b/CHANGELOG.md#L12 |
| applicability-7 | FACT | SUPPORTED | AI_TOKEN_CHECK | APPLICABILITY_CONSTRAINT | 5 | https://github.com/awslabs/aidlc-workflows/blob/30d674ed196c7051222130ce344bf513c82eff2b/CHANGELOG.md#L16 |
| applicability-8 | FACT | SUPPORTED | AI_TOKEN_CHECK | APPLICABILITY_CONSTRAINT | 4 | https://github.com/awslabs/aidlc-workflows/blob/30d674ed196c7051222130ce344bf513c82eff2b/CHANGELOG.md#L29 |
| applicability-9 | FACT | SUPPORTED | AI_TOKEN_CHECK | APPLICABILITY_CONSTRAINT | 1 | https://github.com/awslabs/aidlc-workflows/blob/30d674ed196c7051222130ce344bf513c82eff2b/CHANGELOG.md#L37-L41 |
| applicability-10 | FACT | SUPPORTED | AI_TOKEN_CHECK | APPLICABILITY_CONSTRAINT | 7 | https://github.com/awslabs/aidlc-workflows/blob/30d674ed196c7051222130ce344bf513c82eff2b/CHANGELOG.md#L45 |
| applicability-11 | FACT | SUPPORTED | AI_TOKEN_CHECK | APPLICABILITY_CONSTRAINT | 3 | https://github.com/awslabs/aidlc-workflows/blob/30d674ed196c7051222130ce344bf513c82eff2b/CHANGELOG.md#L58 |
| applicability-12 | FACT | SUPPORTED | AI_TOKEN_CHECK | CLI_BEHAVIOR APPLICABILITY_CONSTRAINT | 3 | https://github.com/awslabs/aidlc-workflows/blob/30d674ed196c7051222130ce344bf513c82eff2b/CHANGELOG.md#L65 |
| applicability-13 | FACT | SUPPORTED | AI_TOKEN_CHECK | APPLICABILITY_CONSTRAINT | 6 | https://github.com/awslabs/aidlc-workflows/blob/30d674ed196c7051222130ce344bf513c82eff2b/CHANGELOG.md#L66 |
| applicability-14 | FACT | SUPPORTED | AI_READ | VERSION_COMPAT APPLICABILITY_CONSTRAINT | 2 | https://github.com/awslabs/aidlc-workflows/blob/30d674ed196c7051222130ce344bf513c82eff2b/CHANGELOG.md#L8 |
| constraints-1 | FACT | SUPPORTED | AI_TOKEN_CHECK | CLI_BEHAVIOR KIRO_RELATION APPLICABILITY_CONSTRAINT | 1 | https://github.com/awslabs/aidlc-workflows/blob/30d674ed196c7051222130ce344bf513c82eff2b/docs/guide/harnesses/kiro.md#L661-L672 |
| constraints-2 | FACT | SUPPORTED | AI_READ | KIRO_RELATION APPLICABILITY_CONSTRAINT | 1 | https://github.com/awslabs/aidlc-workflows/blob/30d674ed196c7051222130ce344bf513c82eff2b/CHANGELOG.md#L91 |
| compatibility-1 | FACT | SUPPORTED | AI_READ | EXIT_CODE BREAKING_CHANGE CLI_BEHAVIOR VERSION_COMPAT | 2 | https://github.com/awslabs/aidlc-workflows/blob/30d674ed196c7051222130ce344bf513c82eff2b/CHANGELOG.md#L6 |
| compatibility-2 | FACT | PARTIALLY_SUPPORTED | AI_READ | EXIT_CODE BREAKING_CHANGE CLI_BEHAVIOR VERSION_COMPAT | 4 | https://github.com/awslabs/aidlc-workflows/blob/30d674ed196c7051222130ce344bf513c82eff2b/core/tools/aidlc-doctor.ts#L584-L597 |
| compatibility-3 | FACT | SUPPORTED | AI_READ | EXIT_CODE BREAKING_CHANGE VERSION_COMPAT | 1 | https://github.com/awslabs/aidlc-workflows/blob/30d674ed196c7051222130ce344bf513c82eff2b/docs/guide/12-cli-commands.md#L958-L963 |
| security-considerations-1 | FACT | SUPPORTED | AI_READ | BREAKING_CHANGE | 3 | https://github.com/awslabs/aidlc-workflows/blob/30d674ed196c7051222130ce344bf513c82eff2b/CHANGELOG.md#L52 |
| unknowns-1 | UNKNOWN | UNKNOWN | NOT_APPLICABLE | EXIT_CODE CLI_BEHAVIOR | 0 |  |
| unknowns-2 | UNKNOWN | UNKNOWN | NOT_APPLICABLE | KIRO_RELATION | 0 |  |
| unknowns-3 | UNKNOWN | UNKNOWN | NOT_APPLICABLE | EXIT_CODE | 0 |  |
| unknowns-4 | UNKNOWN | UNKNOWN | NOT_APPLICABLE |  | 0 |  |

### v2.11.4

| claim | kind | class | depth | topics | refs | first permalink |
|---|---|---|---|---|---|---|
| specific-changes-1 | FACT | SUPPORTED | AI_READ | BREAKING_CHANGE CLI_BEHAVIOR VERSION_COMPAT KIRO_RELATION | 5 | https://github.com/awslabs/aidlc-workflows/blob/61fdb122428d86b56b7e8d598787095f2c97d3e1/CHANGELOG.md#L137 |
| specific-changes-2 | FACT | SUPPORTED | AI_READ | EXIT_CODE BREAKING_CHANGE CLI_BEHAVIOR VERSION_COMPAT KIRO_RELATION | 3 | https://github.com/awslabs/aidlc-workflows/blob/61fdb122428d86b56b7e8d598787095f2c97d3e1/CHANGELOG.md#L12 |
| specific-changes-3 | FACT | SUPPORTED | AI_READ | BREAKING_CHANGE CLI_BEHAVIOR | 2 | https://github.com/awslabs/aidlc-workflows/blob/61fdb122428d86b56b7e8d598787095f2c97d3e1/CHANGELOG.md#L16 |
| specific-changes-4 | FACT | SUPPORTED | AI_READ | EXIT_CODE BREAKING_CHANGE CLI_BEHAVIOR | 2 | https://github.com/awslabs/aidlc-workflows/blob/61fdb122428d86b56b7e8d598787095f2c97d3e1/CHANGELOG.md#L79 |
| specific-changes-5 | FACT | SUPPORTED | AI_READ | EXIT_CODE BREAKING_CHANGE CLI_BEHAVIOR | 2 | https://github.com/awslabs/aidlc-workflows/blob/61fdb122428d86b56b7e8d598787095f2c97d3e1/CHANGELOG.md#L74 |
| specific-changes-6 | FACT | SUPPORTED | AI_READ | EXIT_CODE BREAKING_CHANGE CLI_BEHAVIOR | 3 | https://github.com/awslabs/aidlc-workflows/blob/61fdb122428d86b56b7e8d598787095f2c97d3e1/CHANGELOG.md#L116 |
| specific-changes-7 | FACT | SUPPORTED | AI_READ | EXIT_CODE BREAKING_CHANGE CLI_BEHAVIOR | 3 | https://github.com/awslabs/aidlc-workflows/blob/61fdb122428d86b56b7e8d598787095f2c97d3e1/CHANGELOG.md#L99 |
| specific-changes-8 | FACT | SUPPORTED | AI_READ | BREAKING_CHANGE | 3 | https://github.com/awslabs/aidlc-workflows/blob/61fdb122428d86b56b7e8d598787095f2c97d3e1/CHANGELOG.md#L144 |
| specific-changes-9 | FACT | SUPPORTED | AI_READ | BREAKING_CHANGE | 6 | https://github.com/awslabs/aidlc-workflows/blob/61fdb122428d86b56b7e8d598787095f2c97d3e1/CHANGELOG.md#L145 |
| specific-changes-10 | FACT | PARTIALLY_SUPPORTED | AI_READ | VERSION_COMPAT | 3 | https://github.com/awslabs/aidlc-workflows/blob/61fdb122428d86b56b7e8d598787095f2c97d3e1/core/scopes/aidlc-infra.md#L10 |
| specific-changes-11 | FACT | SUPPORTED | AI_TOKEN_CHECK | EXIT_CODE BREAKING_CHANGE CLI_BEHAVIOR | 2 | https://github.com/awslabs/aidlc-workflows/blob/61fdb122428d86b56b7e8d598787095f2c97d3e1/CHANGELOG.md#L108 |
| specific-changes-12 | FACT | SUPPORTED | AI_TOKEN_CHECK | KIRO_RELATION | 3 | https://github.com/awslabs/aidlc-workflows/blob/61fdb122428d86b56b7e8d598787095f2c97d3e1/CHANGELOG.md#L26 |
| specific-changes-13 | FACT | SUPPORTED | AI_TOKEN_CHECK |  | 5 | https://github.com/awslabs/aidlc-workflows/blob/61fdb122428d86b56b7e8d598787095f2c97d3e1/CHANGELOG.md#L36 |
| specific-changes-14 | FACT | SUPPORTED | AI_TOKEN_CHECK |  | 5 | https://github.com/awslabs/aidlc-workflows/blob/61fdb122428d86b56b7e8d598787095f2c97d3e1/CHANGELOG.md#L44 |
| specific-changes-15 | FACT | SUPPORTED | AI_TOKEN_CHECK |  | 3 | https://github.com/awslabs/aidlc-workflows/blob/61fdb122428d86b56b7e8d598787095f2c97d3e1/CHANGELOG.md#L48 |
| specific-changes-16 | FACT | SUPPORTED | AI_TOKEN_CHECK | CLI_BEHAVIOR | 3 | https://github.com/awslabs/aidlc-workflows/blob/61fdb122428d86b56b7e8d598787095f2c97d3e1/CHANGELOG.md#L55 |
| specific-changes-17 | FACT | SUPPORTED | AI_TOKEN_CHECK |  | 5 | https://github.com/awslabs/aidlc-workflows/blob/61fdb122428d86b56b7e8d598787095f2c97d3e1/CHANGELOG.md#L62 |
| specific-changes-18 | FACT | SUPPORTED | AI_READ | VERSION_COMPAT | 9 | https://github.com/awslabs/aidlc-workflows/blob/61fdb122428d86b56b7e8d598787095f2c97d3e1/CHANGELOG.md#L71 |
| specific-changes-19 | FACT | SUPPORTED | AI_TOKEN_CHECK | CLI_BEHAVIOR | 5 | https://github.com/awslabs/aidlc-workflows/blob/61fdb122428d86b56b7e8d598787095f2c97d3e1/CHANGELOG.md#L84 |
| specific-changes-20 | FACT | SUPPORTED | AI_TOKEN_CHECK | VERSION_COMPAT | 5 | https://github.com/awslabs/aidlc-workflows/blob/61fdb122428d86b56b7e8d598787095f2c97d3e1/CHANGELOG.md#L93 |
| specific-changes-21 | FACT | SUPPORTED | AI_TOKEN_CHECK | CLI_BEHAVIOR VERSION_COMPAT | 4 | https://github.com/awslabs/aidlc-workflows/blob/61fdb122428d86b56b7e8d598787095f2c97d3e1/CHANGELOG.md#L105 |
| specific-changes-22 | FACT | SUPPORTED | AI_TOKEN_CHECK | CLI_BEHAVIOR VERSION_COMPAT | 4 | https://github.com/awslabs/aidlc-workflows/blob/61fdb122428d86b56b7e8d598787095f2c97d3e1/CHANGELOG.md#L114 |
| specific-changes-23 | FACT | SUPPORTED | AI_TOKEN_CHECK | CLI_BEHAVIOR VERSION_COMPAT | 2 | https://github.com/awslabs/aidlc-workflows/blob/61fdb122428d86b56b7e8d598787095f2c97d3e1/CHANGELOG.md#L18 |
| specific-changes-24 | FACT | SUPPORTED | AI_TOKEN_CHECK | CLI_BEHAVIOR KIRO_RELATION | 3 | https://github.com/awslabs/aidlc-workflows/blob/61fdb122428d86b56b7e8d598787095f2c97d3e1/CHANGELOG.md#L20 |
| specific-changes-25 | FACT | SUPPORTED | AI_TOKEN_CHECK |  | 4 | https://github.com/awslabs/aidlc-workflows/blob/61fdb122428d86b56b7e8d598787095f2c97d3e1/CHANGELOG.md#L129 |
| aws-developer-impact-1 | FACT | SUPPORTED | AI_READ | AWS_IMPACT | 7 | https://github.com/awslabs/aidlc-workflows/blob/61fdb122428d86b56b7e8d598787095f2c97d3e1/core/aidlc-common/stages/operation/environment-provisioning.md#L5 |
| aws-developer-impact-2 | INFERENCE | INFERENCE | NOT_APPLICABLE | BREAKING_CHANGE AWS_IMPACT | 5 | https://github.com/awslabs/aidlc-workflows/blob/61fdb122428d86b56b7e8d598787095f2c97d3e1/CHANGELOG.md#L10 |
| aws-developer-impact-3 | UNKNOWN | UNKNOWN | NOT_APPLICABLE | KIRO_RELATION AWS_IMPACT | 0 |  |
| use-cases-1 | INFERENCE | INFERENCE | NOT_APPLICABLE |  | 2 | https://github.com/awslabs/aidlc-workflows/blob/61fdb122428d86b56b7e8d598787095f2c97d3e1/docs/guide/05-scopes-and-depth.md#L76 |
| use-cases-2 | INFERENCE | INFERENCE | NOT_APPLICABLE | CLI_BEHAVIOR KIRO_RELATION | 1 | https://github.com/awslabs/aidlc-workflows/blob/61fdb122428d86b56b7e8d598787095f2c97d3e1/CHANGELOG.md#L24 |
| how-to-use-1 | FACT | SUPPORTED | AI_READ | CLI_BEHAVIOR KIRO_RELATION | 1 | https://github.com/awslabs/aidlc-workflows/blob/61fdb122428d86b56b7e8d598787095f2c97d3e1/CHANGELOG.md#L10 |
| how-to-use-2 | FACT | PARTIALLY_SUPPORTED | AI_READ | CLI_BEHAVIOR KIRO_RELATION | 1 | https://github.com/awslabs/aidlc-workflows/blob/61fdb122428d86b56b7e8d598787095f2c97d3e1/CHANGELOG.md#L12 |
| how-to-use-3 | INFERENCE | INFERENCE | NOT_APPLICABLE | BREAKING_CHANGE CLI_BEHAVIOR KIRO_RELATION | 1 | https://github.com/awslabs/aidlc-workflows/blob/61fdb122428d86b56b7e8d598787095f2c97d3e1/CHANGELOG.md#L137 |
| how-to-use-4 | FACT | SUPPORTED | AI_TOKEN_CHECK | BREAKING_CHANGE CLI_BEHAVIOR VERSION_COMPAT KIRO_RELATION | 2 | https://github.com/awslabs/aidlc-workflows/blob/61fdb122428d86b56b7e8d598787095f2c97d3e1/CHANGELOG.md#L12 |
| how-to-use-5 | FACT | SUPPORTED | AI_READ | BREAKING_CHANGE CLI_BEHAVIOR | 2 | https://github.com/awslabs/aidlc-workflows/blob/61fdb122428d86b56b7e8d598787095f2c97d3e1/CHANGELOG.md#L16 |
| how-to-use-6 | FACT | SUPPORTED | AI_TOKEN_CHECK | BREAKING_CHANGE CLI_BEHAVIOR | 2 | https://github.com/awslabs/aidlc-workflows/blob/61fdb122428d86b56b7e8d598787095f2c97d3e1/CHANGELOG.md#L139 |
| how-to-use-7 | FACT | SUPPORTED | AI_TOKEN_CHECK | VERSION_COMPAT | 1 | https://github.com/awslabs/aidlc-workflows/blob/61fdb122428d86b56b7e8d598787095f2c97d3e1/CHANGELOG.md#L14 |
| how-to-use-8 | FACT | SUPPORTED | AI_READ | BREAKING_CHANGE | 1 | https://github.com/awslabs/aidlc-workflows/blob/61fdb122428d86b56b7e8d598787095f2c97d3e1/CHANGELOG.md#L144 |
| how-to-use-9 | INFERENCE | INFERENCE | NOT_APPLICABLE | BREAKING_CHANGE VERSION_COMPAT | 3 | https://github.com/awslabs/aidlc-workflows/blob/61fdb122428d86b56b7e8d598787095f2c97d3e1/CHANGELOG.md#L10 |
| how-to-use-10 | INFERENCE | INFERENCE | NOT_APPLICABLE |  | 2 | https://github.com/awslabs/aidlc-workflows/blob/61fdb122428d86b56b7e8d598787095f2c97d3e1/core/aidlc-common/stages/operation/environment-provisioning.md#L47-L51 |
| how-to-use-11 | FACT | SUPPORTED | AI_TOKEN_CHECK | CLI_BEHAVIOR VERSION_COMPAT | 1 | https://github.com/awslabs/aidlc-workflows/blob/61fdb122428d86b56b7e8d598787095f2c97d3e1/CHANGELOG.md#L18 |
| how-to-use-12 | INFERENCE | INFERENCE | NOT_APPLICABLE | CLI_BEHAVIOR | 1 | https://github.com/awslabs/aidlc-workflows/blob/61fdb122428d86b56b7e8d598787095f2c97d3e1/CHANGELOG.md#L20 |
| applicability-1 | FACT | SUPPORTED | AI_TOKEN_CHECK | BREAKING_CHANGE CLI_BEHAVIOR KIRO_RELATION APPLICABILITY_CONSTRAINT | 4 | https://github.com/awslabs/aidlc-workflows/blob/61fdb122428d86b56b7e8d598787095f2c97d3e1/CHANGELOG.md#L8 |
| applicability-2 | FACT | SUPPORTED | AI_TOKEN_CHECK | CLI_BEHAVIOR VERSION_COMPAT KIRO_RELATION APPLICABILITY_CONSTRAINT | 5 | https://github.com/awslabs/aidlc-workflows/blob/61fdb122428d86b56b7e8d598787095f2c97d3e1/CHANGELOG.md#L24 |
| applicability-3 | FACT | SUPPORTED | AI_TOKEN_CHECK | BREAKING_CHANGE APPLICABILITY_CONSTRAINT | 3 | https://github.com/awslabs/aidlc-workflows/blob/61fdb122428d86b56b7e8d598787095f2c97d3e1/CHANGELOG.md#L16 |
| applicability-4 | FACT | SUPPORTED | AI_TOKEN_CHECK | BREAKING_CHANGE APPLICABILITY_CONSTRAINT | 12 | https://github.com/awslabs/aidlc-workflows/blob/61fdb122428d86b56b7e8d598787095f2c97d3e1/CHANGELOG.md#L14 |
| applicability-5 | FACT | SUPPORTED | AI_TOKEN_CHECK | BREAKING_CHANGE CLI_BEHAVIOR APPLICABILITY_CONSTRAINT | 6 | https://github.com/awslabs/aidlc-workflows/blob/61fdb122428d86b56b7e8d598787095f2c97d3e1/CHANGELOG.md#L99 |
| applicability-6 | FACT | SUPPORTED | AI_TOKEN_CHECK | BREAKING_CHANGE APPLICABILITY_CONSTRAINT | 2 | https://github.com/awslabs/aidlc-workflows/blob/61fdb122428d86b56b7e8d598787095f2c97d3e1/CHANGELOG.md#L92 |
| applicability-7 | FACT | SUPPORTED | AI_TOKEN_CHECK | BREAKING_CHANGE APPLICABILITY_CONSTRAINT | 16 | https://github.com/awslabs/aidlc-workflows/blob/61fdb122428d86b56b7e8d598787095f2c97d3e1/CHANGELOG.md#L10 |
| applicability-8 | FACT | SUPPORTED | AI_TOKEN_CHECK | BREAKING_CHANGE CLI_BEHAVIOR APPLICABILITY_CONSTRAINT | 2 | https://github.com/awslabs/aidlc-workflows/blob/61fdb122428d86b56b7e8d598787095f2c97d3e1/CHANGELOG.md#L108 |
| applicability-9 | FACT | SUPPORTED | AI_TOKEN_CHECK | VERSION_COMPAT APPLICABILITY_CONSTRAINT | 2 | https://github.com/awslabs/aidlc-workflows/blob/61fdb122428d86b56b7e8d598787095f2c97d3e1/CHANGELOG.md#L18 |
| applicability-10 | FACT | SUPPORTED | AI_TOKEN_CHECK | KIRO_RELATION APPLICABILITY_CONSTRAINT | 3 | https://github.com/awslabs/aidlc-workflows/blob/61fdb122428d86b56b7e8d598787095f2c97d3e1/CHANGELOG.md#L20 |
| applicability-11 | FACT | SUPPORTED | AI_TOKEN_CHECK | APPLICABILITY_CONSTRAINT | 3 | https://github.com/awslabs/aidlc-workflows/blob/61fdb122428d86b56b7e8d598787095f2c97d3e1/CHANGELOG.md#L129 |
| applicability-12 | FACT | SUPPORTED | AI_TOKEN_CHECK | VERSION_COMPAT APPLICABILITY_CONSTRAINT | 16 | https://github.com/awslabs/aidlc-workflows/blob/61fdb122428d86b56b7e8d598787095f2c97d3e1/CHANGELOG.md#L36 |
| applicability-13 | FACT | SUPPORTED | AI_TOKEN_CHECK | APPLICABILITY_CONSTRAINT | 10 | https://github.com/awslabs/aidlc-workflows/blob/61fdb122428d86b56b7e8d598787095f2c97d3e1/CHANGELOG.md#L62 |
| applicability-14 | FACT | SUPPORTED | AI_TOKEN_CHECK | APPLICABILITY_CONSTRAINT | 5 | https://github.com/awslabs/aidlc-workflows/blob/61fdb122428d86b56b7e8d598787095f2c97d3e1/CHANGELOG.md#L84 |
| applicability-15 | FACT | SUPPORTED | AI_READ | CLI_BEHAVIOR VERSION_COMPAT APPLICABILITY_CONSTRAINT | 5 | https://github.com/awslabs/aidlc-workflows/blob/61fdb122428d86b56b7e8d598787095f2c97d3e1/CHANGELOG.md#L113 |
| applicability-16 | FACT | SUPPORTED | AI_TOKEN_CHECK | VERSION_COMPAT APPLICABILITY_CONSTRAINT | 1 | https://github.com/awslabs/aidlc-workflows/blob/61fdb122428d86b56b7e8d598787095f2c97d3e1/CHANGELOG.md#L8 |
| constraints-1 | FACT | SUPPORTED | AI_READ | APPLICABILITY_CONSTRAINT | 5 | https://github.com/awslabs/aidlc-workflows/blob/61fdb122428d86b56b7e8d598787095f2c97d3e1/core/scopes/aidlc-infra.md#L14 |
| constraints-2 | INFERENCE | INFERENCE | NOT_APPLICABLE | BREAKING_CHANGE APPLICABILITY_CONSTRAINT | 3 | https://github.com/awslabs/aidlc-workflows/blob/61fdb122428d86b56b7e8d598787095f2c97d3e1/docs/guide/05-scopes-and-depth.md#L73 |
| compatibility-1 | FACT | SUPPORTED | AI_READ | EXIT_CODE BREAKING_CHANGE CLI_BEHAVIOR VERSION_COMPAT | 2 | https://github.com/awslabs/aidlc-workflows/blob/61fdb122428d86b56b7e8d598787095f2c97d3e1/CHANGELOG.md#L6 |
| compatibility-2 | FACT | SUPPORTED | AI_READ | BREAKING_CHANGE CLI_BEHAVIOR VERSION_COMPAT KIRO_RELATION | 2 | https://github.com/awslabs/aidlc-workflows/blob/61fdb122428d86b56b7e8d598787095f2c97d3e1/CHANGELOG.md#L8 |
| compatibility-3 | FACT | SUPPORTED | AI_READ | BREAKING_CHANGE VERSION_COMPAT | 1 | https://github.com/awslabs/aidlc-workflows/blob/61fdb122428d86b56b7e8d598787095f2c97d3e1/CHANGELOG.md#L14 |
| security-considerations-1 | FACT | SUPPORTED | AI_READ | BREAKING_CHANGE CLI_BEHAVIOR | 2 | https://github.com/awslabs/aidlc-workflows/blob/61fdb122428d86b56b7e8d598787095f2c97d3e1/CHANGELOG.md#L16 |
| security-considerations-2 | FACT | PARTIALLY_SUPPORTED | AI_READ | BREAKING_CHANGE CLI_BEHAVIOR VERSION_COMPAT | 4 | https://github.com/awslabs/aidlc-workflows/blob/61fdb122428d86b56b7e8d598787095f2c97d3e1/CHANGELOG.md#L94 |
| unknowns-1 | UNKNOWN | UNKNOWN | NOT_APPLICABLE |  | 0 |  |
| unknowns-2 | UNKNOWN | UNKNOWN | NOT_APPLICABLE |  | 0 |  |
| unknowns-3 | UNKNOWN | UNKNOWN | NOT_APPLICABLE |  | 0 |  |
