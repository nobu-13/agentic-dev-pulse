# Initial publication targets (WP6)

Labels: VERIFIED, REPORTED, INFERENCE, UNKNOWN, NOT_EXECUTED, NOT_MEASURED.

Source: a fresh Inventory Snapshot (2026-12-10T08:51:05Z, COMPLETE) and `scripts/dual_publication_targets.py`. Output: `docs/evidence/phase-1/dual-agent-optimization/wp6/publication-targets.{json,md}` (full table of 34). Nothing is published. The Publication Gate and the Quality Gate are unchanged. `HUMAN_APPROVED` is not set.

## 1. The 34 candidates (VERIFIED)

| Group | Count | Analyzable | Metadata-only |
|---|---|---|---|
| Formal Releases (GitHub Release published, not draft, not prerelease) | 24 | 17 | 7 |
| Tag-only: a plain `vX.Y.Z` tag with no Release object | 10 | 10 | 0 |
| Total | 34 | 27 | 7 |

Tiers of the 27 analyzable: DETAILED 16, STANDARD 11. Out of the initial scope: 76 prereleases and 0 visible drafts (drafts cannot be listed without authentication, so 0 is a lower bound). Prereleases and drafts are not targets of `backfill-init` (VERIFIED by code and tests).

The 7 metadata-only versions are formal Releases v0.1.0 to v0.1.6. v0.1.0 and v0.1.1 have no CHANGELOG file at their commit, v0.1.2 to v0.1.6 have a CHANGELOG without a section for the version.

## 2. Tag-only versions: is there evidence that they are formal?

Permitted evidence only: tags, Release metadata and `CHANGELOG.md` at a commit (the three ELIGIBLE sources). The only in-scope positive proof of a formal release is a Release object, and none of the ten has one. The other signals all come from the project's own CHANGELOG, so they are not independent of the tag.

Checked for each of the ten (read-only, `wp6/tag-only-evidence.json`; VERIFIED by file):

1. The CHANGELOG at the tag commit has a dated heading `## [X.Y.Z] - YYYY-MM-DD` for exactly this version.
2. It is the newest heading of the file at that commit.
3. The same heading and date appear in the CHANGELOG of the latest formal release (v2.12.0).

All ten satisfy all three (v2.1.1 to v2.1.7, v2.2.0, v2.3.0, v2.6.18; dates 2026-06-26 to 2026-08-19). There is also a gap: the repository has no formal (non-prerelease) Release object between v1.0.1 (2026-06-30) and v2.7.0 (2026-09-01), which is consistent with the project not creating Releases in that period (INFERENCE).

**Classification decision.** Three CHANGELOG signals from one author are weaker than a Release object. I classify all ten as **"Tag-only / Release status unknown"**, with evidence grade `CHANGELOG_CORROBORATED` (not `formal`). They stay in the initial target list as candidates, because their CHANGELOG sections are analyzable, but publishing any of them needs an explicit human decision that a dated CHANGELOG entry is enough. The date shown for them must read "per CHANGELOG", never "released on" and never as a Release date (the snapshot has no Release date for them: UNKNOWN). If the human decides that this evidence is not enough, the ten fall back to metadata-only treatment without analysis, or are left out.

| Class | Count |
|---|---|
| FORMAL_RELEASE | 24 |
| TAG_ONLY_RELEASE_STATUS_UNKNOWN, grade CHANGELOG_CORROBORATED | 10 |
| TAG_ONLY_RELEASE_STATUS_UNKNOWN, grade WEAK or NONE | 0 |

## 3. Proposal: publishing metadata-only versions without passing them off as analyzed

This is a proposal. Nothing was implemented in the Publication Gate or the UI, and the UI was not touched. Whether the existing publish contract accepts such records is NOT_EXECUTED.

What exists today (VERIFIED by reading `src/adp/backfill.py` and `src/adp/sitedata.py`): a METADATA_ONLY backfill item gets a candidate file with facts only (version, commit, date, permalink, `summary: null`), `publishable: false`, `publication_contract_check: NOT_EXECUTED`, `human_approval: NOT_GRANTED`. Site data already derives an `analysis_state` per item (`ANALYZED`, `INSUFFICIENT_SOURCES`, `TEMPLATE`, `NOT_ANALYZED`).

Proposal, in order of strength:

1. **Separate record kind.** A metadata-only entry is a record whose analysis origin is not `AGENT_INFERENCE`. It carries `analysis_state: NOT_ANALYZED`, no `summary`, no claims, no quick summary, no `aws_developer_impact`, and no `change_coverage` object. It cannot be built by the analysis path, so it cannot be mistaken for an analyzed record by structure.
2. **Fixed, non-AI wording.** The only text is a fixed template in ja and en, for example "No analysis. Official information for this version is limited to its release metadata." plus version, date (or "date unknown"), commit permalink and release link. No sentence about contents.
3. **Separate display.** The site shows these entries in their own group or with a fixed "Not analyzed" label that cannot be set by an agent. The label comes from `analysis_state`, never from the entry text. UI work needs its own task and verification.
4. **Machine-checkable rule for the Publication Gate (a proposal to a human, not a change).** A record with `analysis_state: NOT_ANALYZED` must have no field that the analyzed schema calls analysis content. This tightens the Gate. It does not loosen it.
5. **Human gate stays.** `human_approval` for these entries is a human act like for analyzed ones. They are listed in a separate review batch so a reviewer sees "facts only".
6. **Tag-only entries.** For the ten tag-only versions the label reads "Tag-only / Release status unknown" in addition to the analysis state, so a reader sees both facts: there is no GitHub Release, and the date comes from the CHANGELOG.

Decisions that belong to a human: whether metadata-only entries are published at all (a list of seven empty entries may be noise); whether a dated CHANGELOG entry is enough for the ten tag-only versions; the wording of the fixed text.
