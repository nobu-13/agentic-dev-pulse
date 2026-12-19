# Terms and rights design (WP1.1)

Status: DESIGN_ONLY_NOT_APPROVED. This is not legal advice. H-1 is UNAPPROVED (no basis is recorded) and stays UNRESOLVED. No source is enabled by this document.

## 1. What was read

The kiro.dev page footer links to the AWS Site Terms at https://aws.amazon.com/terms/ (Architect observation, 2026-12-12). The Architect read the version marked "Last Updated June 4, 2025". The section LICENSE AND SITE ACCESS says, in substance:

- It grants a limited license to access and make personal use of the AWS Site. It does not allow downloading (other than page caching) or modifying the site or part of it, except with express written consent of AWS.
- The license excludes resale or commercial use, any derivative use of the site or its contents, and the use of data mining, robots or similar data gathering and extraction tools.
- The site or its parts may not be reproduced, duplicated, copied, sold, resold, visited or otherwise exploited for a commercial purpose without express written consent or license of AWS.
- Unauthorized use terminates the license.

The COPYRIGHT section says content is the property of AWS or its content suppliers. AWS documentation on docs.aws.amazon.com has its own open licenses (CC-BY-SA-4.0 for docs, MIT-0 for code samples). Those licenses are not extended to kiro.dev by anything seen.

Labels: text of the Site Terms VERIFIED (Architect, paraphrased here). UNCONFIRMED: whether the AWS Site Terms govern kiro.dev, and whether kiro.dev has its own terms (a guessed `/terms/` path returned 404, see `../wp1/fetch-log.md`). Only the footer link is known.

## 2. Principles that stay in force

1. A robots.txt "Allow" is not a license. It tells crawlers what is technically welcome, not what the terms permit.
2. Offering an RSS or Atom feed is not a general permission to reuse its content.
3. A human approval inside this project does not replace permission from the rights holder. A human may only RECORD evidence of a rights basis. A human decision to accept risk never changes a value and cannot grant rights the project does not hold.
4. H-1 is UNAPPROVED: no basis is recorded. Nothing in this document, or in any other document under `docs/design/phase-2`, resolves it.
5. The only basis that moves a stage from UNCONFIRMED to PERMITTED is (a) written confirmation from the rights holder that covers that stage, or (b) a license text that is verified to govern that exact source and that covers that stage. If the basis is not confirmed, the value stays UNCONFIRMED and the source stays disabled.
6. An unapproved source is never enabled. `enabled` stays false until the gate conditions in section 5 hold.
7. Mock-data development and real-source approval are separate tracks (section 6).
8. Where the terms and the product design conflict (for example "robots or data gathering tools" and an automated adapter), the stricter reading applies until the rights holder says otherwise.

## 3. Staged rights matrix

Four stages, judged separately per source. Values: PERMITTED, PROHIBITED, UNCONFIRMED, NOT_APPLICABLE.

| Stage | Meaning | kiro.dev changelog page | kiro.dev RSS/Atom | kiro.dev blog | KiroCrew GitHub (Apache-2.0 repo, per WP1) |
|---|---|---|---|---|---|
| Acquire | Any automated or scripted retrieval | UNCONFIRMED (the Site Terms exclude robots and similar extraction tools, if they apply) | UNCONFIRMED | UNCONFIRMED | PERMITTED under the registry entry, subject to GitHub API terms (not re-read in WP1.1) |
| Process | Reading the content with code or AI to produce analysis, hashes and records | UNCONFIRMED (derivative use is excluded by the Site Terms, if they apply) | UNCONFIRMED | UNCONFIRMED | PERMITTED for repository metadata and files per license; release notes CONDITIONAL |
| Publish | Showing our summaries, facts and insights on the site | UNCONFIRMED | UNCONFIRMED | UNCONFIRMED | PERMITTED for metadata, CONDITIONAL for release notes text |
| Redistribute | Letting others receive source content itself (raw text, full translation, mirrors, datasets, feeds) | PROHIBITED by project policy (quote limit 200 characters, no raw bodies, no full translation); legal status UNCONFIRMED | same | same | PERMITTED only as the license allows; not planned |

The values for kiro.dev in this table are the design position, not a measured finding. The project policy values come from `sources.json` `project_policy` and the existing quality gate (VERIFIED in WP1).

### Rules for NOT_APPLICABLE

NOT_APPLICABLE is allowed only when all of the following hold, and is written with its reason:
1. The stage is not part of the approved design for that source and a technical control prevents it (for example, the code writes no raw body to git and a test proves it).
2. The scope statement for that source names the stage as out of scope.
3. A reviewer records that the control exists. NOT_APPLICABLE for Redistribute is allowed when the project only publishes its own summaries and facts with at most 200-character quotes and links back. It is never allowed for Acquire or Process when any code or AI reads the content.
4. NOT_APPLICABLE is not a way to avoid asking. If a later change adds the stage (mirrors, datasets, full translations), the value reverts to UNCONFIRMED until checked.

Important: a summary that quotes, translates or closely follows source text may still be a derivative use. So Publish is not NOT_APPLICABLE just because raw bodies are not stored. Publish stays UNCONFIRMED for kiro.dev.

## 4. Permission scope to request

A request to the rights holder should ask for written confirmation (YES/NO per item) of:
1. Automated retrieval (single GET per run, honest client identity, no crawling, conditional requests, stop on 403/429) of the changelog RSS or Atom, the changelog pages, and optional blog feed.
2. Machine and AI processing of the retrieved content for classification and analysis.
3. Publication of original summaries and analysis, with quotes of at most 200 characters, translation of summaries into Japanese, and a link to the original.
4. Historical retrieval (a bounded backfill, see `backfill-design.md`) and its rate.
5. Whether the project is non-commercial, and how the terms treat a free public tracker.
6. How changes to the permission or revocation are communicated.
7. Which terms govern kiro.dev (Site Terms, other terms, a content license).

## 5. Gate conditions before any real kiro.dev request

All must be true, each recorded and reviewable:
1. A basis per principle 5 is recorded for stages Acquire and Process at least: written confirmation from the rights holder, or a verified license text that governs that exact source. A decision to accept risk is not a basis. The record names the stage it covers.
2. The registry entry for that source is changed through a reviewed `sources.json` edit with the specific permission fields set.
3. `robots_status` verification is recorded for the exact path, as one input and not as a license.
4. Publish is separately resolved before any record built from that source leaves the review stage.
5. The WP2 code gate exists and passes.
6. Stop rules (403, 429, terms change) are implemented.

## 6. Mock-data development and real-source approval

| Track | Allowed now | Needs terms resolved |
|---|---|---|
| A: mock-data development | Gate code, adapters against synthetic fixtures (`.invalid`, `.example`, `.test` hosts), normalization and dedupe, taxonomy, UI with synthetic data, dry-run and review package tooling | no |
| B: real-source approval | Contact the rights holder, run the single-GET human procedure after investigation-only approval, record results, record the rights basis evidence (H-1 stays UNAPPROVED until then) | yes (this track gathers the evidence that can resolve it) |
| Join point | Real fetching, AI on real text, publishing real records, backfill | all of section 5 |

Track A must not embed real kiro.dev text in fixtures or tests. Fixtures are invented and structurally modeled only after the standards. Track A produces no published Kiro data.

## 7. Contact candidates (unverified)

A human must verify which channel is correct before use.
- Address printed in the AWS Site Terms ("Our Address"): Amazon Web Services, Inc., P.O. Box 81226, Seattle, WA 98108-1226. Candidate for a written request.
- Kiro official support or feedback channels shown on kiro.dev, and the Kiro GitHub organization and its issue tracker. Candidate channels. Which one is appropriate for a rights question is unknown.
- AWS Support or legal contact reached through the aws.amazon.com contact page. Candidate.

Record the response (date, channel, person or ticket id, exact scope granted, expiry) in a private note and commit only the scope summary after the owner agrees.

## 8. Not covered

The AWS Site Terms were read in the version above. Later changes, local law, GitHub terms for KiroCrew content, and third-party content in changelog entries (screenshots, quotes) are NOT_EXECUTED.
