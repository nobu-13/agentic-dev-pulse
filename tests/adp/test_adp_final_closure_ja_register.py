"""Final closure WP6: Japanese register helper and bilingual glossary readings."""
import copy

from adp import glossary as G
from adp import ja_register as R


def test_plain_endings_are_detected_and_polite_ones_are_not():
    assert R.is_plain("これは提案である。")
    assert R.is_plain("書かれていない。")
    assert R.is_plain("影響しうる。")
    assert not R.is_plain("これは提案です。")
    assert not R.is_plain("書かれていません。")
    assert not R.is_plain("")


def test_conversion_changes_only_the_sentence_tail():
    src = "CHANGELOG は削除を述べている。実行は観察されていない。これは仮定である。"
    out, unresolved = R.to_desu_masu(src)
    assert out == "CHANGELOG は削除を述べています。実行は観察されていません。これは仮定です。"
    assert unresolved == []


def test_particle_before_nai_gets_arimasen_and_verbs_get_masen():
    assert R.to_desu_masu("ソースにない。")[0] == "ソースにありません。"
    assert R.to_desu_masu("手順は定めていない。")[0] == "手順は定めていません。"
    assert R.to_desu_masu("変更しない。")[0] == "変更しません。"
    assert R.to_desu_masu("影響しうる。")[0] == "影響する可能性があります。"


def test_code_spans_and_identifiers_are_untouched():
    src = "`aidlc update` は --local-run-dir を受け付けない。"
    out, _ = R.to_desu_masu(src)
    assert "`aidlc update`" in out and "--local-run-dir" in out and out.endswith("受け付けません。")


def test_unconvertible_sentence_is_returned_unchanged_and_listed():
    out, unresolved = R.to_desu_masu("一つに変える。")
    assert out == "一つに変える。" and unresolved == ["一つに変える。"]


def test_already_polite_text_is_a_fixed_point():
    t = "この分析は CHANGELOG だけを読んでいます。"
    assert R.to_desu_masu(t) == (t, [])


def test_shipped_glossary_japanese_is_polite_and_readings_need_status():
    doc = G.load("aidlc")
    assert G.validate(doc) == []
    for e in doc["entries"]:
        if e.get("definition_ja"):
            assert R.plain_sentences(e["definition_ja"]) == [], e["term"]
    readings = [e for e in doc["entries"] if e.get("reading_ja")]
    assert len(readings) >= 15
    assert all(e["reading_ja_status"] == "REVIEW_REQUIRED" for e in readings)


def test_reading_without_status_or_on_unverified_term_is_rejected():
    doc = copy.deepcopy(G.load("aidlc"))
    for e in doc["entries"]:
        if e["term"] == "Unit":
            del e["reading_ja_status"]
        if e["term"] == "Construction":
            e["reading_ja"] = "コンストラクション"
    errs = G.validate(doc)
    assert any(x.startswith("Unit: reading_ja needs reading_ja_status") for x in errs)
    assert any(x.startswith("Construction: UNVERIFIED_DEFINITION must not carry a reading_ja") for x in errs)


def test_english_quotes_and_hashes_are_unchanged_by_the_register_rewrite():
    doc = G.load("aidlc")
    from adp.util import sha256_text
    for e in doc["entries"]:
        if e["status"] == G.VERIFIED:
            assert e["definition_en_sha256"] == sha256_text(e["definition_en"])
