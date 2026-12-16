"""WP7.2 final hardening, Track C: release status and availability consistency (synthetic only, no network, no real source).

The `Release status:` sentence is ONE synthetic fixture format. These tests do not make it the official format of any real source
(real source rules are WP8 work after H-1 approval). A clear contradiction is BLOCK, an undecidable case is REVIEW, and nothing is
ever inferred from a marker alone to reach PASS.
"""
import json
import socket
import tempfile
import types
from pathlib import Path

import pytest

from adp import kiro_dryrun as DR
from adp import kiro_release as KRL
from kiro_release_fx import copy_fx, rewrite
from test_adp_wp71_e2e import NOW, rel

FEATURE = "The spec template editor is in public preview."  # a clearly named feature (the shared fixture text)
OLD_FEATURE = "The feature is in public preview."  # the former fixture text: names no subject, so it cannot be told from the release


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def boom(*a, **k):
        raise AssertionError("network access attempted")
    monkeypatch.setattr(socket, "socket", boom)
    monkeypatch.setattr(socket, "create_connection", boom)
    monkeypatch.setattr(socket, "getaddrinfo", boom)
    monkeypatch.delenv("ADP_KIRO_VIEW", raising=False)


@pytest.fixture
def tmp_path():
    with tempfile.TemporaryDirectory(prefix="wp72-avail-") as d:
        yield Path(d).resolve()


def M(sid, text):
    return types.SimpleNamespace(source_id=sid, url="https://docs.example/" + sid, text=text)


AT = {"a": "2026-12-10T00:00:00Z", "b": "2026-12-10T00:00:00Z"}


def derive(*texts, product="ide", version="1.2.0"):
    return KRL.derive([M(k, t) for k, t in zip("ab", texts)], product, version, AT)


STABLE = "Kiro IDE 1.2.0 adds templates. Release status: stable."


# ---------------------------------------------------------------------------------------------------------------- derive
@pytest.mark.parametrize("sentence", ["The feature is in public preview.", "This feature is in public preview.", "It is in public preview.",
                                      "This is in beta."])
def test_unspecified_subject_preview_with_stable_is_review_never_pass(sentence):
    r = derive("Kiro IDE 1.2.0 adds templates. %s Release status: stable." % sentence)
    assert r["release_status"] == "unknown" and r["code"] == KRL.AMBIGUOUS and r["basis"] is None


def test_unspecified_subject_ga_with_prerelease_is_review():
    r = derive("The feature is generally available. Release status: preview.")
    assert r["release_status"] == "unknown" and r["code"] == KRL.AMBIGUOUS


def test_named_other_feature_marker_is_ignored():
    for s in ("The spec template editor is in public preview.", "Spec templates are in beta.", "The headless build command is in preview."):
        assert derive("Kiro IDE 1.2.0 adds templates. %s Release status: stable." % s)["release_status"] == "stable"


def test_the_release_itself_in_preview_with_stable_is_block():
    for s in ("The release is in public preview.", "This release is in public preview.", "Kiro IDE 1.2.0 is in public preview."):
        r = derive("Kiro IDE 1.2.0 adds templates. %s Release status: stable." % s)
        assert r["release_status"] == "unknown" and r["code"] == KRL.CONTRADICTION


@pytest.mark.parametrize("sentence", ["This release is in preview mode.", "Kiro IDE 1.2.0 is in preview, with a new settings panel.",
                                      "The release is in beta and adds a command."])
def test_release_level_preview_sentence_with_a_feature_noun_is_still_a_contradiction(sentence):
    """Review finding I-1 (final hardening v1): a feature noun (mode, settings, command) must not hide a release level marker."""
    r = derive("Kiro IDE 1.2.0 adds templates. %s Release status: stable." % sentence)
    assert r["release_status"] == "unknown" and r["code"] == KRL.CONTRADICTION


def test_feature_noun_sentence_naming_neither_release_nor_version_stays_a_feature():
    r = derive("Kiro IDE 1.2.0 adds templates. The preview mode is in public preview. Release status: stable.")
    assert r["release_status"] == "stable" and r["code"] is None


def test_the_shared_fixture_feature_level_preview_stays_decided_stable():
    r = derive("Kiro IDE 1.2.0 adds templates. %s It requires a paid plan. Release status: stable." % FEATURE)
    assert r["release_status"] == "stable" and r["code"] is None and r["basis"]


@pytest.mark.parametrize("marker", ["Kiro IDE 1.2.0 is in public preview.", "This release is in public preview.",
                                    "The product is in beta.", "This version is a prerelease."])
def test_release_level_preview_with_stable_statement_is_a_contradiction(marker):
    r = derive("Kiro IDE 1.2.0 adds templates. %s Release status: stable." % marker)
    assert r["release_status"] == "unknown" and r["code"] == KRL.CONTRADICTION and r["basis"] is None


def test_release_level_ga_with_prerelease_statement_is_a_contradiction():
    r = derive("Kiro IDE 1.2.0 is generally available. Release status: public preview.")
    assert r["code"] == KRL.CONTRADICTION


def test_ga_in_one_source_and_preview_in_another_is_a_contradiction_even_without_a_statement():
    r = derive("This release is generally available.", "This release is in public preview.")
    assert r["code"] == KRL.CONTRADICTION


def test_retired_with_a_stable_statement_is_a_contradiction():
    assert derive("This version has been retired. Release status: stable.")["code"] == KRL.CONTRADICTION


def test_deprecated_in_one_source_retired_in_another_is_review_not_pass():
    r = derive("This version is deprecated. Release status: stable.", "This version has been retired.")
    assert r["code"] == KRL.CONTRADICTION  # retired vs stable is clear
    r = derive("This version is deprecated.", "This version has been retired. Release status: draft.")
    assert r["release_status"] == "unknown" and r["code"] == KRL.AMBIGUOUS


def test_deprecated_alone_does_not_change_a_stable_statement():
    assert derive("This version is deprecated. Release status: stable.")["release_status"] == "stable"


def test_unclear_subject_preview_marker_is_review_never_pass():
    r = derive("Teams are in public preview. Release status: stable.")
    assert r["release_status"] == "unknown" and r["code"] == KRL.AMBIGUOUS


@pytest.mark.parametrize("limited,universal,kind", [
    ("It is only available in the US region.", "It is available in all regions.", "region"),
    ("It requires a paid plan.", "It is available to all users.", "plan"),
    ("It is only from version 1 on.", "It works in all versions.", "version")])
def test_limited_vs_for_all_is_review(limited, universal, kind):
    r = derive("Kiro IDE 1.2.0 adds templates. %s Release status: stable." % limited, "%s" % universal)
    assert r["release_status"] == "unknown" and r["code"] == KRL.AMBIGUOUS and kind in r["detail"]


def test_a_limit_alone_does_not_block_a_decided_status():
    for s in ("It requires a paid plan.", "It is only available in the US region.", "It requires version 1."):
        assert derive("Kiro IDE 1.2.0 adds templates. %s Release status: stable." % s)["release_status"] == "stable"


def test_graduation_wording_is_not_a_preview_marker():
    assert derive("This release is no longer in preview. Release status: stable.")["release_status"] == "stable"


def test_markers_about_another_version_or_product_do_not_apply():
    assert derive("Kiro IDE 1.1.0 was in preview. Kiro CLI is in beta. Release status: stable.")["release_status"] == "stable"


def test_target_product_mismatch_and_version_mismatch_are_review():
    assert derive("Release status: stable (product: cli).")["code"] == KRL.SCOPE_MISMATCH
    assert derive("Release status: stable (version: 9.9.9).")["code"] == KRL.SCOPE_MISMATCH


def test_insufficient_evidence_is_review_and_a_marker_alone_is_not_a_statement():
    assert derive("Kiro IDE 1.2.0 adds templates.")["code"] == KRL.NO_STATEMENT
    r = derive("This release is generally available.")
    assert r["release_status"] == "unknown" and r["code"] == KRL.NO_STATEMENT and r["basis"] is None


def test_verify_basis_refuses_a_status_the_other_sentences_contradict():
    ms = [M("a", "This release is in public preview. Release status: stable.")]
    st = "Release status: stable."
    basis = {"source_id": "a", "anchor": ms[0].url, "statement": st, "statement_sha256": KRL.sha256_text(st), "product": "ide",
             "version": "1.2.0", "scope": "record", "confirmed_at": AT["a"]}
    assert "RELEASE_STATUS_BASIS_CONFLICT" in KRL.verify_basis("stable", basis, ms, "ide", "1.2.0")
    ok = [M("a", "Release status: stable.")]
    assert KRL.verify_basis("stable", basis, ok, "ide", "1.2.0") == []


# ---------------------------------------------------------------------------------------------------------- pipeline
def go(d, out):
    return DR.run_dry(str(d), str(out), now=NOW, run_id="run-001")


def gate(out):
    return json.loads(rel(out, "runs/run-001/gate-result.json"))


def test_fixture_with_release_level_preview_and_stable_blocks_and_writes_no_preview(tmp_path):
    d = copy_fx(tmp_path)
    rewrite(d, lambda t: t.replace(FEATURE, "Kiro IDE 1.2.0 is in public preview."))
    out = tmp_path / "out"
    res = go(d, out)
    assert gate(out)["verdict"] == "BLOCK" and KRL.GATE_CHECK_CONTRADICTION in gate(out)["reason_codes"]
    assert res["outcome"] == "REFUSED" and res["stop"]["code"] == "GATE_BLOCK" and res["preview"] is None
    assert not (out / "preview").exists() and not list(out.rglob("kiro-view.synthetic.json"))
    assert res["new_previews"] == 0 and res["analysed"] == []


def test_fixture_with_unclear_subject_preview_is_review_and_writes_no_preview(tmp_path):
    d = copy_fx(tmp_path)
    rewrite(d, lambda t: t.replace(FEATURE, "Teams are in public preview."))
    out = tmp_path / "out"
    res = go(d, out)
    assert gate(out)["verdict"] == "REVIEW" and res["stop"]["code"] == "GATE_REVIEW_REFUSED" and res["preview"] is None
    assert not (out / "preview").exists()


def test_original_fixture_sentence_pair_is_review_with_zero_previews(tmp_path):
    """Old fixture text "The feature is in public preview." + "Release status: stable." must not PASS."""
    d = copy_fx(tmp_path)
    rewrite(d, lambda t: t.replace(FEATURE, OLD_FEATURE))
    out = tmp_path / "out"
    res = go(d, out)
    assert gate(out)["verdict"] == "REVIEW" and res["stop"]["code"] == "GATE_REVIEW_REFUSED"
    assert res["preview"] is None and res["new_previews"] == 0 and res["analysed"] == []
    assert not (out / "preview").exists() and not list(out.rglob("kiro-view.synthetic.json"))


def test_release_itself_variant_of_the_original_pair_is_block_with_zero_previews(tmp_path):
    d = copy_fx(tmp_path)
    rewrite(d, lambda t: t.replace(FEATURE, "The release is in public preview."))
    out = tmp_path / "out"
    res = go(d, out)
    assert gate(out)["verdict"] == "BLOCK" and KRL.GATE_CHECK_CONTRADICTION in gate(out)["reason_codes"]
    assert res["preview"] is None and res["new_previews"] == 0 and not (out / "preview").exists()


def test_the_shared_fixture_still_reaches_pass(tmp_path):
    out = tmp_path / "out"
    res = go(copy_fx(tmp_path), out)
    assert gate(out)["verdict"] == "PASS" and res["preview"] and res["new_previews"] == 1 and res["preview_reused"] is False
