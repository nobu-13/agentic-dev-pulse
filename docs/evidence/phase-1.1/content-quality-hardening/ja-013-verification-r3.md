# JA-013 independent re-verification (round 3)

Classification: **SPEC_DOCUMENTATION_GAP**. Not EVIDENCE_INTEGRITY_VIOLATION. The prior "CONFIRMED" was not taken as settled, and the checks below were rerun from raw git objects.

Reproduce: clone `https://github.com/awslabs/aidlc-workflows.git`, then run `python3 scripts/phase1_1_ja013_verify.py --upstream <clone>`. Output: `ja-013-reproduction-r3.json`. The script reads no private audit text.

## Checked facts (pinned commit `30d674ed196c7051222130ce344bf513c82eff2b`, `CHANGELOG.md`)

| Check | Result |
|---|---|
| Pinned commit resolves in the upstream clone | yes |
| Git blob SHA recomputed from the bytes equals stored `b3c43106fee7f61059d694e47f7d94497fcf907b` | yes |
| Encoding, BOM, newlines | UTF-8, no BOM, 0 CR bytes, LF only, file ends with LF |
| Lines L6-L8 | L6 non-blank (35 chars), L7 blank, L8 non-blank (1250 chars) |
| Stored `range_sha256` in registered record `aidlc-release-v2.11.5` r1 | `348f3469...79db3` |
| `adp.pinning.range_sha256` on L6-L8 | equals stored |
| Project definition (strip, drop blank, join LF, no trailing LF) | equals stored |
| Plain LF join of L6-L8, with or without trailing LF | does not equal stored |
| Search of every (start, end) in L1-L45 | plain join: 0 matches. Project definition: L5-L8, L5-L9, L6-L8, L6-L9 |
| LINK references with `range_sha256` across the registered records | 544 checked, 0 objects missing. 544 reproduce under the project definition, 543 under plain join. The only one that differs is v2.11.5 r1 (it is the only range with a blank line) |

## How the two audits computed theirs

- JA reviewer: reports that no range in L1-L45 reproduces the stored value. That matches the "plain join" row above, so the reviewer used a plain definition. The reviewer's observation is correct for that definition. The reviewer's note that line content and URL are correct also holds.
- EN audit: reports 660/660 git-pinned references pass with its own implementation. The 660 includes QUOTE references. The LINK population here is 544. An implementation that passes v2.11.5 r1 must drop blank lines, so it follows the project definition. The EN text does not state its formula, so this is an inference from the pass result, not a quoted fact.

## Classification reasoning

- The stored hash, blob, line range and line content are intact. The registered record and the code agree. Nothing in approved evidence is wrong.
- A reader who follows `range-sha256-definition.md` reproduces the value. A reader who guesses "join the lines" does not, and the JA reviewer is that reader. That is a documentation and spec problem, so SPEC_DOCUMENTATION_GAP.
- It is CONFIRMED only in the weak sense that the reviewer's mismatch is real for a plain definition. It is not an evidence integrity violation.

## Residual gaps found by this re-verification (for the spec, not for approved evidence)

1. The definition says lines are split on LF and a trailing CR is stripped. The code (`adp.pinning.raw_lines`) folds CRLF and lone CR into LF before splitting, so a lone CR is a line break in code but not in the document. This file has no CR, so it does not affect JA-013. It would affect a file that has one.
2. `range_sha256` ignores blank lines, so several ranges can share one hash (L5-L8, L5-L9, L6-L8, L6-L9 here). It proves the non-blank text, not the exact start and end lines. The line range is bound by `line_start` and `line_end` in the reference, not by the hash alone.
3. The stored value is not re-hashed under a plain definition, because that would change approved evidence and break the common definition used by the other 543 references.
