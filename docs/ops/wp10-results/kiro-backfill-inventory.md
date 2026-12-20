# Kiro backfill inventory

- Snapshot status: **COMPLETE**
- Plan: 2026-12-19T16:57:31Z (sha256 6b9ecb7dacb9), COLLECTION_PARTIAL
- Candidates: 492 (EXCLUDED 188, NEW 304)
- Crew CHANGELOG.md sections: 28; duplicates (kiro.dev Crew entry of a release that has a tag article): 17; with a stored analysis: 1

## Candidates by category and plan decision

| Category | NEW | EXCLUDED | Other |
|---|---|---|---|
| blog | 25 | 0 | 0 |
| cli | 72 | 0 | 0 |
| crew | 18 | 0 | 0 |
| extensions | 6 | 0 | 0 |
| file | 0 | 2 | 0 |
| general | 29 | 0 | 0 |
| ide | 55 | 0 | 0 |
| mobile | 3 | 0 | 0 |
| models | 42 | 0 | 0 |
| tag | 27 | 186 | 0 |
| web | 27 | 0 | 0 |

## Exclusion reasons

| Reason code | Count |
|---|---|
| CHANGELOG_SECTION_NOT_FOUND | 4 |
| PRERELEASE_INSIDER_NOT_INDIVIDUAL | 98 |
| PRERELEASE_NO_TECHNICAL_EVIDENCE | 74 |
| PRODUCT_TAG_UNCONFIRMED | 10 |
| SUPPORTING_FILE_ONLY | 2 |

## Kiro Crew CHANGELOG.md sections

| Section | Lines | State | Stable tag | Tag decision | rc tags | kiro.dev entry |
|---|---|---|---|---|---|---|
| 0.17.0 | 5-145 | RC_ONLY | - | - | 3 | - |
| 0.16.0 | 146-301 | STABLE_TAG | kiro-tag-v0.16.0 | NEW | 4 | kiro-changelog-crew-0-16 |
| 0.15.0 | 302-846 | STABLE_TAG | kiro-tag-v0.15.0 | NEW | 9 | kiro-changelog-crew-0-15 |
| 0.14.3 | 847-860 | STABLE_TAG | kiro-tag-v0.14.3 | NEW | 1 | - |
| 0.14.2 | 861-888 | STABLE_TAG | kiro-tag-v0.14.2 | NEW | 2 | kiro-changelog-crew-0-14-2 |
| 0.14.1 | 889-904 | STABLE_TAG | kiro-tag-v0.14.1 | NEW | 2 | kiro-changelog-crew-0-14-1 |
| 0.14.0 | 905-1118 | STABLE_TAG | kiro-tag-v0.14.0 | NEW | 7 | kiro-changelog-crew-0-14 |
| 0.13.1 | 1119-1154 | STABLE_TAG | kiro-tag-v0.13.1 | NEW | 2 | - |
| 0.13.0 | 1155-1354 | STABLE_TAG | kiro-tag-v0.13.0 | NEW | 7 | kiro-changelog-crew-0-13 |
| 0.12.2 | 1355-1392 | STABLE_TAG | kiro-tag-v0.12.2 | NEW | 2 | - |
| 0.12.1 | 1393-1541 | STABLE_TAG | kiro-tag-v0.12.1 | NEW | 3 | - |
| 0.12.0 | 1542-1691 | STABLE_TAG | kiro-tag-v0.12.0 | NEW | 10 | kiro-changelog-crew-0-12 |
| 0.11.1 | 1692-1741 | STABLE_TAG | kiro-tag-v0.11.1 | NEW | 3 | - |
| 0.11.0 | 1742-1914 | STABLE_TAG | kiro-tag-v0.11.0 | NEW | 5 | kiro-changelog-crew-0-11 |
| 0.10.0 | 1915-2094 | STABLE_TAG | kiro-tag-v0.10.0 | NEW | 5 | kiro-changelog-crew-0-10 |
| 0.9.0 | 2095-2278 | STABLE_TAG | kiro-tag-v0.9.0 | NEW | 9 | kiro-changelog-crew-0-9 |
| 0.8.0 | 2279-2808 | STABLE_TAG | kiro-tag-v0.8.0 | NEW | 16 | kiro-changelog-crew-0-8 |
| 0.7.2 | 2809-2812 | STABLE_TAG | kiro-tag-v0.7.2 | NEW | 2 | - |
| 0.7.1 | 2813-2830 | STABLE_TAG | kiro-tag-v0.7.1 | NEW | 2 | - |
| 0.7.0 | 2831-3479 | STABLE_TAG | kiro-tag-v0.7.0 | NEW | 9 | kiro-changelog-crew-0-7 |
| 0.6.0 | 3480-3789 | STABLE_TAG | kiro-tag-v0.6.0 | NEW | 7 | kiro-changelog-crew-0-6 |
| 0.5.0 | 3790-4192 | STABLE_TAG | kiro-tag-v0.5.0 | NEW | 11 | kiro-changelog-crew-0-5 |
| 0.4.1 | 4193-4207 | STABLE_TAG | kiro-tag-v0.4.1 | NEW | 1 | - |
| 0.4.0 | 4208-4333 | STABLE_TAG | kiro-tag-v0.4.0 | NEW | 14 | kiro-changelog-crew-0-4 |
| 0.3.0 | 4334-4630 | STABLE_TAG | kiro-tag-v0.3.0 | NEW | 13 | kiro-changelog-crew-0-3 |
| 0.2.0 | 4631-4779 | STABLE_TAG | kiro-tag-v0.2.0 | NEW | 8 | kiro-changelog-crew-0-2 |
| 0.1.3 | 4780-4786 | STABLE_TAG | kiro-tag-v0.1.3 | NEW | 2 | - |
| 0.1.2 | 4787-4953 | STABLE_TAG | kiro-tag-v0.1.2 | NEW | 4 | - |
| (none) | - | STABLE_TAG_NO_SECTION | kiro-tag-v0.1.0 | EXCLUDED CHANGELOG_SECTION_NOT_FOUND | 3 | kiro-changelog-crew-0-1 |
| (none) | - | STABLE_TAG_NO_SECTION | kiro-tag-v0.1.1 | EXCLUDED CHANGELOG_SECTION_NOT_FOUND | 1 | - |
| (none) | - | STABLE_TAG_NO_SECTION | kiro-tag-v0.11.2 | EXCLUDED CHANGELOG_SECTION_NOT_FOUND | 4 | - |
| (none) | - | STABLE_TAG_NO_SECTION | kiro-tag-v0.16.1 | EXCLUDED CHANGELOG_SECTION_NOT_FOUND | 1 | - |
