# Definition of `range_sha256`

Evidence references of type LINK carry `range_sha256`. It lets anyone check that the lines a reference points to are the lines that were read at analysis time. This file states the exact definition so a reader can reproduce a value without reading the source code. Code: `range_sha256` in `src/adp/pinning.py`.

## Definition

Input: the file at the pinned commit (`source_commit_sha`), and the inclusive, 1-based line range `line_start` to `line_end` of the reference.

1. Take the lines of the range. Before splitting, every CRLF (`\r\n`) and every lone CR (`\r`) in the decoded file is folded into LF (`adp.pinning.raw_lines`), so a lone CR is a line break. Lines are then split on LF and numbered from 1 the way GitHub numbers them. Leftover whitespace in a line is handled in step 2.
2. Strip leading and trailing whitespace from each line.
3. **Drop every line that is empty after stripping.** Blank lines inside the range do not count.
4. Join the remaining lines with one LF. There is no LF after the last line.
5. Encode as UTF-8, take SHA-256, write lowercase hex.

```python
import hashlib

def range_sha256(lines):          # lines[start-1:end] of the file at the pinned commit
    text = "\n".join(t.strip() for t in lines if t.strip())
    return hashlib.sha256(text.encode("utf-8")).hexdigest()
```

Related values in the same record, so they are not confused:

| Field | What it hashes |
|---|---|
| `blob_sha` | Git blob id of the whole file (`sha1("blob <bytes>\0" + bytes)`), equal to `git hash-object` and the `sha` of the GitHub contents API. |
| `range_sha256` | The definition above, for a LINK reference. |
| `quote_sha256`, `source_line_sha256` | SHA-256 of a quoted excerpt, and of the whole stripped upstream line it sits on (QUOTE references). |
| `section_sha256`, `analyzed_range_sha256` | Same definition as `range_sha256`, for the CHANGELOG section and the analyzed range (`audit-input-manifest`). |

## What differs from a plain reading

A reader who joins lines `start..end` with LF and hashes the result gets a different value whenever the range contains a blank line. It also differs if a trailing LF is added. The definition above is the only one that reproduces the stored values.

## What the hash does not prove

Because blank lines are dropped (step 3), the hash proves the non-blank text of the range, not the exact first and last line. Several ranges can produce one value. For the worked example below, the pinned file gives the same hash for L5-L8, L5-L9, L6-L8 and L6-L9 (checked over every start and end in L1 to L45, `ja-013-reproduction-r3.json`). The exact lines of a reference are bound by its `line_start` and `line_end` fields, not by `range_sha256` alone. A validator must check both.

## Worked example: aidlc-release-v2.11.5, reference r1 (`CHANGELOG.md:L6-L8`)

Pinned commit `30d674ed196c7051222130ce344bf513c82eff2b`, file blob `b3c43106fee7f61059d694e47f7d94497fcf907b`. The file has no CR bytes.

| Line | Content | Blank |
|---|---|---|
| 6 | `Compatibility: breaking for scripts` | no |
| 7 | (empty) | **yes** |
| 8 | `AI-DLC 2.11.5 rolls up the user-visible changes merged since ...` (1250 characters) | no |

| Computation | Value | Equals stored `348f3469...79db3` |
|---|---|---|
| Project definition (lines 6 and 8, joined by LF) | `348f3469c9b39de301077ec8f4028404fa5427ee6e64f963cc9524b749b79db3` | yes |
| Plain LF join of lines 6 to 8 (blank line 7 kept) | `8048f124add33da0a2460169da2fe39bac3171a1ad9bb123526b9a13936e91ec` | no |
| Plain LF join with a trailing LF | `4bc228f714a7165460c8e1e5ac08b40a5315c8d2b66c33dcee801770fc06c426` | no |

Machine-readable result: `ja-013-reproduction-r2.json`.

## Adjudication of JA-013 (round 2 JA reviewer, F-L1)

Status: **CONFIRMED** as a reproducibility and documentation defect. It is not a content or evidence integrity error.

- The reviewer's computation is correct for the definition the reviewer used, and the mismatch is real. It was reproduced here.
- The stored value is correct under the project definition. `verify-refs` reports MATCH for it because it uses that definition. The earlier round 0 adjudication "NOT_REPRODUCED" was right about the stored value but wrong to stop there: it did not explain why an independent reader gets a different value, and the definition was not written anywhere a reader could find it.
- Scope: of the 544 LINK references with a `range_sha256` across the 27 analyzed records, 543 reproduce under both the plain and the project definition. Exactly one, v2.11.5 r1, contains a blank line and reproduces only under the project definition. Checked against the CHANGELOG fetched at each pinned commit.
- The approved record and its evidence are not changed. The fix is this definition, the clarified docstring in `src/adp/pinning.py`, and a test (`tests/adp/test_adp_phase11_range_hash_definition.py`) that pins the definition on a range with a blank line.
- Not done, by design: re-hashing v2.11.5 r1 under the plain definition. That would change approved evidence and would break the other 543 references' common definition.
