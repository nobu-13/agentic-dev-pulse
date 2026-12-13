# Source coverage report (WP4)

Status: evidence from the repository only. No source was enabled. WP1 (recovery) adjudicated EN-004, EN-005, JA-015, JA-026 and JA-034 from the parsed audit texts: all five are `HUMAN_DECISION_REQUIRED` in `docs/evidence/phase-1.1/content-quality-hardening/unified-findings.json`, because the information they ask for comes from a release body or from files other than `CHANGELOG.md` at the pinned commit (see `finding-adjudication.md`).

## Approved sources and what the published records used

`sources.json` enables three sources, all for package `aidlc`, all with automation and publication permission GRANTED: `aidlc-git-files`, `aidlc-tags`, `aidlc-release-meta`. `tests/adp/test_adp_phase11_source_coverage.py` fails if another id becomes enabled.

| Source id | Enabled | Records citing it (`source_references`) | Evidence references citing it |
| --- | --- | --- | --- |
| aidlc-git-files | yes | 27 | 660 |
| aidlc-release-meta | yes | 17 | 0 |
| aidlc-tags | yes | 10 | 7 |
| aidlc-release-notes | no (DEFER, CONDITIONAL, permission UNCONFIRMED) | 0 | 0 |
| aidlc-pages | no (DEFER, PENDING) | 0 | 0 |
| aidlc-github-atom, aidlc-third-party | no (NOT_GRANTED, EXCLUDED) | 0 | 0 |

34 published records: 24 GitHub Releases and 10 tag-only entries. 27 are analyzed from `CHANGELOG.md` at the pinned commit, 7 are Metadata-only.

## Release notes gap: v2.8.0, v2.8.1, v2.8.2, v2.10.0

Each of the four records lists `aidlc-release-notes` among `collection.disabled_sources`, together with `aidlc-github-atom`, `aidlc-pages` and `aidlc-third-party`. The source is disabled because its registry entry has permission UNCONFIRMED and one unsatisfied condition ("Confirm that the license covers Release Notes bodies"; license scope "Unclear whether Release bodies are covered"). The four versions were analyzed from the CHANGELOG section (5, 8, 8 and 9 change units; all CHANGELOG sections found). A test (`test_R_audit_versions_without_release_notes_have_no_release_notes_evidence`) pins that none of their evidence comes from the release notes source.

What the release notes bodies would add is UNKNOWN: they were never read. The gap is real in one sense only: text that exists solely in a Release body is outside the analysis. Whether any exists for these four versions is not known from the repository.

## Why 7 entries are not analyzed

Seven Metadata-only records (v0.1.0 to v0.1.6, `FORMAL_RELEASE`, GitHub Release exists) carry these reasons in `data/updates/aidlc-metadata-only-*/*/data.json`:

| Versions | Code | Recorded detail |
| --- | --- | --- |
| v0.1.0, v0.1.1 | NO_CHANGELOG_FILE | No CHANGELOG.md at its tagged commit. A later CHANGELOG has a section for this version, which is not analyzed under the one-commit-per-version policy |
| v0.1.2 to v0.1.6 | NO_CHANGELOG_SECTION | No CHANGELOG section for this version at its tagged commit. The section appears in a later CHANGELOG, which is not analyzed under the same policy |

Whether to analyze from a later commit is recorded as a human policy decision. This work does not change it.

## Reader-visible scope statement

Added in WP4 (en and ja): a line on the package page, "Analysis reads only the sources that are enabled for a package. Text that exists only in a disabled source, such as the body of GitHub Release notes, is not read or analyzed here.", and an extended "Not analyzed" explanation on a Metadata-only page that names the tagged-commit CHANGELOG rule. `adp.reader_view.UNANALYSED_REASONS` holds per-code wording for a future per-entry reason display; the site data does not carry the reason code today, so the page text stays general.

## Disabled-by-default proposal

`src/adp/source_proposal.py` describes `aidlc-release-notes` as PROPOSAL_ONLY: `open_decisions` lists every permission and condition that is not satisfied, `reduce_body` refuses to read a disabled source unless the caller passes `synthetic=True`, and it cuts a synthetic body at the registry's `quote_limit_chars` (200) with hashes. Tests use synthetic data only. Enabling needs a reviewed `sources.json` change and a human decision (H-1).

## Open items

| ID | Item | State |
| --- | --- | --- |
| EN-004, EN-005, JA-015, JA-026, JA-034 | Correction needs a release body or a non-CHANGELOG file at the pinned commit (JA-026 and JA-034: Bedrock prerequisites in tool READMEs) | HUMAN_DECISION_REQUIRED (H-1) |
| SC-01 | Content of Release bodies for v2.8.0, v2.8.1, v2.8.2, v2.10.0 | UNKNOWN, needs the H-1 decision before it can be read |
| SC-02 | Analysis from a later commit for the 7 Metadata-only entries | human policy decision, not taken |
