# Model agreement (FEAT-002 / WP1)

Claude and Amazon Ergo reviewed the same 34 candidates independently. Their scores are shown side by side and are NOT averaged, merged or voted on. Where they disagree, the official source decides (VERIFIED) or the record stays UNVERIFIABLE.

## Counts of integrated records by detecting model

| Agreement | Records |
|---|---|
| ALL_THREE | 27 |
| CHATGPT_ONLY | 1 |
| CLAUDE_AND_ERGO | 9 |
| CLAUDE_ONLY | 168 |
| ERGO_ONLY | 9 |

- ALL_THREE: Claude, Ergo and the ChatGPT hypothesis (version-only titles) agree.
- CLAUDE_AND_ERGO: both models found the same problem (deduplicated, fixed once).
- CLAUDE_ONLY / ERGO_ONLY: found by one model; each was checked against the official source, not accepted or rejected for being single-model.
- CHATGPT_ONLY: CGPT-5, verified against CHANGELOG L28.

## Ergo-only records

- INT-013 ERGO-v0.1.7-F01 (v0.1.7, LOW): CONFIRMED. sentence is labelled FACT in the article; the cited lines state no audience
- INT-029 ERGO-v2.1.1-F01 (v2.1.1, LOW): PARTIALLY_CONFIRMED. crude 3-word-prefix measure (not a readability proof): one opener in 4 of 19 en claims
- INT-035 ERGO-v2.1.2-F01 (v2.1.2, LOW): PARTIALLY_CONFIRMED. crude 3-word-prefix measure (not a readability proof): one opener in 2 of 20 en claims
- INT-036 ERGO-v2.1.2-F02 (v2.1.2, LOW): UNVERIFIABLE. no checkable anchor
- INT-045 ERGO-v2.1.4-F01 (v2.1.4, LOW): CONFIRMED. cited lines exist at the fixed commit and every quoted token was found in the source lines or article
- INT-046 ERGO-v2.1.4-F02 (v2.1.4, LOW): CONFIRMED. crude 3-word-prefix measure (not a readability proof): one opener in 6 of 23 en claims
- INT-057 ERGO-v2.1.6-F02 (v2.1.6, LOW): NOT_CONFIRMED. crude 3-word-prefix measure (not a readability proof): one opener in 1 of 26 en claims
- INT-080 ERGO-v2.6.18-F02 (v2.6.18, LOW): CONFIRMED. crude 3-word-prefix measure (not a readability proof): one opener in 8 of 25 en claims
- INT-097 ERGO-v2.8.1-F01 (v2.8.1, LOW): CONFIRMED. crude 3-word-prefix measure (not a readability proof): one opener in 7 of 26 en claims

## Claude findings on claims that Ergo classified

Ergo's claim-verification marks FACT/INFERENCE/UNKNOWN claims SUPPORTED, PARTIALLY_SUPPORTED or CONTRADICTED. A Claude finding is not rejected because Ergo marked the claim SUPPORTED: the finding is judged on its own cited lines.

| Ergo classification of the claim | Integrated validity | Claude-only records |
|---|---|---|
| PARTIALLY_SUPPORTED | CONFIRMED | 1 |
| SUPPORTED | CONFIRMED | 107 |
| SUPPORTED | PARTIALLY_CONFIRMED | 11 |
| SUPPORTED | UNVERIFIABLE | 6 |

The many CONDITION_LOSS records sit on claims Ergo called SUPPORTED. Ergo's classification checks that the claim is backed by the cited line, whereas Claude's finding is that a Quick Summary item or action drops a condition the cited line keeps. These do not contradict each other. Where the cited line shows the condition is dropped, the record is CONFIRMED.

## Severity disagreements

The merged record keeps the highest asserted severity. Each original severity is listed so a reader can overrule it.

| Record | Original severities |
|---|---|
| INT-014 | {"v0.1.7-F01": "LOW", "ERGO-v0.1.7-F02": "SUGGESTION"} |
| INT-021 | {"v0.1.8-F04": "LOW", "ERGO-v0.1.8-F01": "SUGGESTION"} |
| INT-025 | {"v1.0.0-F04": "LOW", "ERGO-v1.0.0-F01": "SUGGESTION"} |
| INT-027 | {"v1.0.1-F01": "LOW", "ERGO-v1.0.1-F01": "SUGGESTION"} |
| INT-053 | {"v2.1.5-F01": "LOW", "ERGO-v2.1.5-F01": "SUGGESTION"} |
| INT-064 | {"v2.1.6-F07": "LOW", "ERGO-v2.1.6-F03": "SUGGESTION"} |
| INT-069 | {"v2.1.7-F05": "LOW", "ERGO-v2.1.7-F01": "SUGGESTION"} |
| INT-070 | {"v2.2.0-F01": "LOW", "ERGO-v2.2.0-F02": "SUGGESTION"} |
| INT-076 | {"v2.3.0-F02": "LOW", "ERGO-v2.3.0-F01": "SUGGESTION"} |
| INT-082 | {"v2.6.18-F02": "LOW", "ERGO-v2.6.18-F03": "SUGGESTION"} |
| INT-091 | {"v2.7.0-F05": "LOW", "ERGO-v2.7.0-F01": "SUGGESTION"} |
| INT-094 | {"v2.8.0-F02": "LOW", "ERGO-v2.8.0-F01": "SUGGESTION"} |
| INT-101 | {"v2.8.1-F04": "LOW", "ERGO-v2.8.1-F02": "SUGGESTION"} |
| INT-106 | {"v2.8.2-F04": "LOW", "ERGO-v2.8.2-F01": "SUGGESTION"} |
| INT-113 | {"v2.9.0-F05": "LOW", "ERGO-v2.9.0-F01": "SUGGESTION"} |
| INT-120 | {"v2.10.0-F06": "LOW", "ERGO-v2.10.0-F01": "SUGGESTION"} |
| INT-123 | {"v2.11.0-F03": "MEDIUM", "ERGO-v2.11.0-F01": "SUGGESTION"} |
| INT-145 | {"v2.11.1-F16": "LOW", "ERGO-v2.11.1-F02": "SUGGESTION"} |
| INT-155 | {"v2.11.2-F08": "LOW", "ERGO-v2.11.2-F02": "SUGGESTION"} |
| INT-165 | {"v2.11.3-F07": "LOW", "ERGO-v2.11.3-F01": "SUGGESTION"} |

Most disagreements are version-only title findings: Claude rated them LOW (MEDIUM for v2.11.0), Ergo SUGGESTION. The title fix is treated as RECOMMENDED, not mandatory.

## Where Ergo is stricter

Ergo reports 4 required findings (v2.1.6, v2.11.2, v2.11.5, v2.12.0); all four are also mandatory Claude findings, so there is no mandatory finding that only one model saw. Ergo raised formulaic repetition (7 records) and v0.1.7 audience-as-FACT, which Claude only partly touches (v2.1.3-F02, v2.8.1-F05).

## Where Claude is stricter

Claude found all CRITICAL (v2.11.5 how-to-use-6) and one of two HIGH items (v2.1.4 aws-developer-impact-1) that Ergo did not report; Ergo marked the underlying claims SUPPORTED. The official lines (v2.11.5 L52, L100; v2.1.4 L7, L9, L12) show the claims are backed but the recommended action built on them is unsafe or wrong. Both are CONFIRMED by manual reading. Claude also found 49 MEDIUM findings against Ergo's 3.

## Per-version scores, side by side (not combined)

Scores are each reviewer's own judgment (INFERENCE) on its own rubric weighting; the two columns are not comparable as an average.

| Version | Claude total | Ergo total |
|---|---|---|
| v0.1.0 | 96 | 100 |
| v0.1.1 | 96 | 100 |
| v0.1.2 | 93 | 100 |
| v0.1.3 | 93 | 100 |
| v0.1.4 | 93 | 100 |
| v0.1.5 | 93 | 100 |
| v0.1.6 | 93 | 100 |
| v0.1.7 | 96 | 99 |
| v0.1.8 | 93 | 100 |
| v1.0.0 | 92 | 100 |
| v1.0.1 | 97 | 100 |
| v2.1.1 | 96 | 99 |
| v2.1.2 | 97 | 99 |
| v2.1.3 | 98 | 99 |
| v2.1.4 | 90 | 99 |
| v2.1.5 | 97 | 100 |
| v2.1.6 | 87 | 96 |
| v2.1.7 | 92 | 100 |
| v2.2.0 | 94 | 99 |
| v2.3.0 | 93 | 100 |
| v2.6.18 | 93 | 98 |
| v2.7.0 | 89 | 100 |
| v2.8.0 | 96 | 100 |
| v2.8.1 | 94 | 99 |
| v2.8.2 | 93 | 100 |
| v2.9.0 | 96 | 100 |
| v2.10.0 | 95 | 100 |
| v2.11.0 | 90 | 100 |
| v2.11.1 | 76 | 99 |
| v2.11.2 | 78 | 99 |
| v2.11.3 | 87 | 100 |
| v2.11.4 | 85 | 100 |
| v2.11.5 | 65 | 97 |
| v2.12.0 | 79 | 90 |

Averages are deliberately not computed here.

## ChatGPT hypotheses

- CGPT-1 Version-number-only titles: CONFIRMED. 27 of 27 analyzed titles are version-only in both reviewers' findings (Claude 27 TITLE, Ergo 27 version-only title); each integrated title record is script-checked.
- CGPT-2 Unnatural, literal Japanese translation: CONFIRMED_FOR_LISTED_ITEMS. 31 integrated records describe literal or unnatural Japanese (24 with CONFIRMED or PARTIALLY_CONFIRMED anchors). The claim 'the Japanese is unnatural overall' is not supported: both reviewers rate ja mostly readable; only listed items need fixing.
- CGPT-3 FACT and recommendation are mixed: PARTIALLY_CONFIRMED. Reviewers report cases where an inference or a derived action is stated as FACT or as a required action (21 of 21 listed records anchored). The article format already labels each item [FACT|INFERENCE|UNKNOWN] and an action class, so a systemic mix is not shown.
- CGPT-4 AWS Developer Impact lacks unique value: PARTIALLY_CONFIRMED. Both reviewers find that most AWS Developer Impact claims correctly say the CHANGELOG names no AWS service; the defects are invented AWS links (CodeBuild, CodePipeline, 'Kiro is an AWS product') and wrong scope (15 of 15 listed records anchored). 'Lacks unique value' is a value judgment (INFERENCE); no reviewer rated it as a defect by itself.
- CGPT-5 v2.12.0 deletion: Quick Summary may lack the conditions under which restoration is possible: CONFIRMED. Not raised by Claude or Ergo. Verified against CHANGELOG L28 and v2.12.0 Quick Summary item 7.
