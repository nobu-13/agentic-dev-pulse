"""JA-013 (independent review round 2): the definition of range_sha256 is documented and pinned by a test.

The v2.11.5 reference r1 (CHANGELOG.md:L6-L8) has a blank line 7. Its stored hash is the hash of lines 6 and 8 joined by LF; a plain LF join of
lines 6 to 8 gives a different value. The text of the two non-blank lines is not stored in the repository, so the test uses a synthetic range
with the same shape (text, blank line, text) and checks the stored-value arithmetic with the real hashes of the evidence file.
"""
import hashlib
import json
import os

from adp import pinning as PIN

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
EVID = os.path.join(ROOT, "docs", "evidence", "phase-1.1", "content-quality-hardening")


def sha(t):
    return hashlib.sha256(t.encode("utf-8")).hexdigest()


def test_blank_lines_are_dropped_lines_are_stripped_no_trailing_lf():
    lines = ["Heading text  ", "", "   ", "Body text\r"]
    assert PIN.range_sha256(lines) == sha("Heading text\nBody text")
    assert PIN.range_sha256(lines) != sha("\n".join(lines))
    assert PIN.range_sha256(lines) != sha("Heading text\nBody text\n")


def test_a_range_without_blank_lines_equals_the_plain_lf_join():
    lines = ["a", "b", "c"]
    assert PIN.range_sha256(lines) == sha("a\nb\nc")


def test_reproduction_record_states_the_difference_for_v2_11_5_r1():
    r = json.load(open(os.path.join(EVID, "ja-013-reproduction-r2.json"), encoding="utf-8"))
    c = r["computations"]
    assert r["stored_range_sha256"] == c["project_definition_non_blank_stripped_joined_by_LF"]["value"]
    assert c["project_definition_non_blank_stripped_joined_by_LF"]["matches_stored"] is True
    assert c["naive_all_lines_L6_to_L8_joined_by_LF"]["matches_stored"] is False
    assert [x["blank"] for x in r["lines"]] == [False, True, False]
    assert r["lines"][1]["sha256_of_stripped_line"] == sha("")
    assert r["population"]["reproduce_under_project_definition"] == 544 and r["population"]["reproduce_under_naive_definition"] == 543


def test_stored_hash_of_the_published_record_is_the_one_in_the_reproduction_record():
    uid = "aidlc-release-v2.11.5"
    d = next(json.load(open(f, encoding="utf-8")) for f in _data_files(uid))
    r1 = next(x for x in d["evidence_references"] if x["ref_id"] == "r1")
    rec = json.load(open(os.path.join(EVID, "ja-013-reproduction-r2.json"), encoding="utf-8"))
    assert (r1["line_start"], r1["line_end"]) == (6, 8) and r1["range_sha256"] == rec["stored_range_sha256"]


def test_definition_file_states_the_rule_a_reader_needs():
    t = open(os.path.join(EVID, "range-sha256-definition.md"), encoding="utf-8").read()
    for needle in ("Drop every line that is empty after stripping", "no LF after the last line", "UTF-8", "SHA-256", "v2.11.5", "CONFIRMED"):
        assert needle in t, needle


def test_definition_file_states_cr_folding_and_the_multi_range_limit():
    t = open(os.path.join(EVID, "range-sha256-definition.md"), encoding="utf-8").read()
    for needle in ("lone CR", "adp.pinning.raw_lines", "What the hash does not prove", "L5-L8, L5-L9, L6-L8 and L6-L9", "`line_start` and `line_end`"):
        assert needle in t, needle
    from adp import pinning
    assert pinning.raw_lines(b"a\r\nb\rc\nd") == ["a", "b", "c", "d"]
    rec = json.load(open(os.path.join(EVID, "ja-013-reproduction-r3.json"), encoding="utf-8"))
    assert rec["classification"] == "SPEC_DOCUMENTATION_GAP" and rec["checks"]["range_blank_line_numbers"] == [7]


def _data_files(uid):
    base = os.path.join(ROOT, "data", "updates", uid)
    return [os.path.join(base, d, "data.json") for d in sorted(os.listdir(base))]
