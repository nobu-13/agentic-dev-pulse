"""Phase 1.1 WP5: language residue scan. P=positive N=negative B=boundary R=regression (audit: English sentences in JA pages).
A clean scan does not show that a Japanese text is a faithful translation; it shows only that no unmarked English prose remains."""
import json

from adp import lang_residue as L
from adp.util import REPO_ROOT


def test_P_english_prose_detected():
    assert L.is_english_prose("The changelog does not say whether any consumer exists.")


def test_N_japanese_and_code_not_flagged():
    assert not L.is_english_prose("ハーネスは `--harness kiro` を使う。The tool reads files")
    assert not L.is_english_prose("https://github.com/awslabs/aidlc-workflows/releases/tag/v2.11.4")
    assert not L.is_english_prose("`one two three four five six`")


def test_B_word_count_boundary_and_titles():
    assert not L.is_english_prose("Only three words")
    assert L.is_english_prose("Exactly four words here")
    assert not L.is_english_prose("AI-DLC | Agentic Dev Pulse")          # title case product name, not a sentence
    assert not L.is_english_prose("CHANGELOG.md:L10-L10")                # locator, not prose


def test_R_localized_pair_with_english_ja_is_hit_and_fallback_is_hit():
    doc = {"a": {"en": "This works well for all users.", "ja": "This works well for all users."},
           "b": {"en": "x", "ja": ""}, "c": {"en": "Fine text here ok.", "ja": "問題ありません。"},
           "d": {"en": "Two sentences exist.", "ja": "日本語。 The second sentence is English only."}}
    hits = L.scan_localized(doc, "t")
    causes = {(h["field"], h["root_cause"]) for h in hits}
    assert ("a", L.FALLBACK) in causes and ("b", L.FALLBACK) in causes and ("d", L.AGENT_OUTPUT) in causes
    assert not [h for h in hits if h["field"] == "c"]


def test_R_marked_english_is_not_a_defect_but_unmarked_is():
    marked = '<p lang="en">This basis text is English only</p><p>今日は晴れ</p>'
    unmarked = "<p>This basis text is English only</p>"
    s1 = L.summarize(L.scan_html_pages({"updates/x/index.html": marked}))
    s2 = L.summarize(L.scan_html_pages({"updates/x/index.html": unmarked}))
    assert s1["total"] == 0 and s1["marked_english_fallback"] == 1
    assert s2["total"] == 1


def test_R_origins_classify_basis_and_note():
    doc = {"record": {"claims": [{"basis": "The changelog gives no concrete scenario, so this is a suggestion."}]},
           "labels": {"analysis": {"note": "Written by the Kiro agent from the input bundle."}}}
    o = L.data_string_origins([doc])
    page = {"updates/x/index.html": "<p>The changelog gives no concrete scenario, so this is a suggestion.</p><p>Written by the Kiro agent from the input bundle.</p>"}
    causes = {h["root_cause"] for h in L.scan_html_pages(page, o)}
    assert causes == {L.SCHEMA_LACKS_JA, L.RENDERER}


def test_R_approved_site_data_has_no_untranslated_pairs():
    """The approved data has ja text for every localized pair. English in JA pages came from English-only fields, not from these pairs."""
    # The registered approved revisions (adp_helpers.registered_era_details). The merge-gated content updates quote three product
    # messages verbatim inside 「」 in the Japanese text (v2.11.1, v2.11.2, v2.12.0); they are listed, not translated.
    from adp_helpers import registered_era_details
    hits = []
    for name, d in registered_era_details():
        hits += L.scan_localized(d, name)
    assert hits == []
    now = []
    for f in sorted((REPO_ROOT / "data/site-data/updates").glob("*.json")):
        now += [h["where"] for h in L.scan_localized(json.loads(f.read_text(encoding="utf-8")), f.name)]
    assert sorted(now) == ["aidlc-release-v2.11.1.json", "aidlc-release-v2.11.2.json", "aidlc-release-v2.12.0.json"]
