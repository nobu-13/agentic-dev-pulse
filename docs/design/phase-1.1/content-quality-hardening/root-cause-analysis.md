# Root cause analysis (candidates)

Every entry is a HYPOTHESIS until reproduced from the repo. The audit reports are not on disk, so the finding text is known only from headlines.

| ID | Theme | Root cause candidate | Status |
| --- | --- | --- | --- |
| RC-GA4-QUERY | EN-001 GA4 `page_location` carries `?q=` | Client analytics sends `location.href` or search state in the page URL. Check `site/src/scripts/analytics-client.ts` and `site/src/lib/analytics.ts` | hypothesis |
| RC-AWS-BADGE | AWS Direct impact badge contradicts text (v0.1.7, v0.1.8, v2.11.4, JA-245) | Badge derived from classification fields independently of the narrative text, with no cross-check in the Gate | hypothesis |
| RC-JA-ENGLISH | 276 English sentences in JA pages | JA fields carry source quotes or untranslated generator output, and no Gate rule bounds English residue | hypothesis |
| RC-STATUS-LINE | 'Human-approved / Facts not verified' | Status line combines approval state and verification state in one string, which reads as contradictory | hypothesis |
| RC-JARGON | Undefined AI-DLC terms | No glossary or first-use definition requirement in generator contract | hypothesis |
| RC-SOURCE-GAP | `aidlc-release-notes` disabled (v2.8.0, v2.8.1, v2.8.2, v2.10.0) | Source is CONDITIONAL / DEFER with permission UNCONFIRMED in `sources.json`. Coverage gap follows from that state | supported by sources.json, effect on content unverified |
| RC-SAFETY | Safety-condition omissions in v2.11.x, v2.12.0 | Summaries compress conditions; Gate does not require condition carry-over | hypothesis |
| RC-JA013-HASH | JA-013 `range_sha256` mismatch on v2.11.5 r1 | See adjudication: not reproduced | refuted for repo state (see finding-adjudication.md) |
| RC-METADATA-WORDING | Metadata-only wording | Fixed templates in `src/adp/metadata_only.py` and site i18n | hypothesis |
