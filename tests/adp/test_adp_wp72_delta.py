"""WP7.2 final delta (R4): prompt generation tracking in the default pipeline, product-subject availability sentences, and
feature sentences without a listed keyword. Synthetic fixtures only, no network, no real source.

Track A: the prompt generation of a stored analysis is recorded in the analysis index and read back, so step 13 can classify
PROMPT_CHANGED and step 14 refuses to reuse an analysis made under another generation (or one without a recorded generation).
Track B: a sentence whose grammatical subject is the record's own product ("Kiro IDE is in preview mode.") is a release level marker.
Track C: a feature sentence with no listed feature noun is an unclear subject (REVIEW), never an exception that lets it pass."""
import types

import pytest

from adp import kiro_dryrun as DR
from adp import kiro_release as KRL
from adp import kiro_revision_compat as RC
from adp import kiro_run_state as RS

from test_adp_wp72_github_e2e import DAY, NOW, gfx, no_network, ok, run, set_file_statements, tmp_path  # noqa: F401
from test_adp_wp72_revision_wiring import CHANGED, bound_artifact, supply  # noqa: F401
from test_adp_wp72_review import C1, C2, st  # noqa: F401

OTHER_GEN = "adp-kiro-analysis/v999|adp-kiro-analysis-input/v999"


def M(sid, text):
    return types.SimpleNamespace(source_id=sid, url="https://docs.example/" + sid, text=text)


AT = {"a": "2026-12-10T00:00:00Z", "b": "2026-12-10T00:00:00Z"}


def derive(*texts, product="ide", version="1.2.0"):
    return KRL.derive([M(k, t) for k, t in zip("ab", texts)], product, version, AT)


def state_root(out):
    return str(out / "kiro-run")


def mutate_index(out, fn):
    st_ = RS.load(state_root(out))
    for entry in st_["dryrun"]["analysis"].values():
        fn(entry)
    RS.save(state_root(out), st_, NOW)


# ======================================================================================================== Track A
def test_the_analysis_index_records_the_prompt_generation(tmp_path):
    d, out, r1 = ok(tmp_path)
    idx = RS.load(state_root(out))["dryrun"]["analysis"]
    assert idx and all(e["prompt_generation"] == DR.PROMPT_GENERATION for e in idx.values())


def test_same_record_same_generation_is_reused_without_a_stop(tmp_path):
    d, out, r1 = ok(tmp_path)
    r2 = run(d, out, "run-002", NOW + DAY)
    assert r2["outcome"] == "COMPLETED" and r2["analysed"] == []


def test_an_unchanged_record_with_a_changed_generation_is_not_reused(tmp_path, monkeypatch):
    d, out, r1 = ok(tmp_path)
    monkeypatch.setattr(DR, "PROMPT_GENERATION", OTHER_GEN)
    r2 = run(d, out, "run-002", NOW + DAY)
    assert r2["outcome"] == "REFUSED" and r2["stop"]["code"] == "ANALYSIS_PROMPT_GENERATION_STALE" and r2["stop"]["step"] == 14
    assert r2["preview"] is None and r2["new_previews"] == 0


@pytest.mark.parametrize("value", ["missing", None, "", "   ", 5, ["x"]])
def test_a_missing_or_invalid_stored_generation_is_not_reused(tmp_path, value):
    d, out, r1 = ok(tmp_path)
    mutate_index(out, (lambda e: e.pop("prompt_generation")) if value == "missing" else (lambda e: e.update(prompt_generation=value)))
    r2 = run(d, out, "run-002", NOW + DAY)
    assert r2["outcome"] == "REFUSED" and r2["stop"]["code"] == "ANALYSIS_PROMPT_GENERATION_STALE"
    assert DR.PROMPT_GENERATION_UNRECORDED in r2["stop"]["detail"] and r2["preview"] is None


def test_a_content_update_under_a_new_generation_needs_reanalysis_and_names_prompt_changed(tmp_path, monkeypatch):
    d, out, r1 = ok(tmp_path)
    set_file_statements(d, CHANGED)
    monkeypatch.setattr(DR, "PROMPT_GENERATION", OTHER_GEN)
    r2 = run(d, out, "run-002", NOW + DAY)
    assert r2["outcome"] == "REFUSED" and r2["stop"]["code"] == "REVISION_REANALYSIS_UNVERIFIED" and r2["stop"]["step"] == 13
    assert "PROMPT_CHANGED" in r2["stop"]["detail"] and r2["preview"] is None


def test_a_content_update_with_a_missing_stored_generation_names_prompt_changed(tmp_path):
    d, out, r1 = ok(tmp_path)
    mutate_index(out, lambda e: e.pop("prompt_generation"))
    set_file_statements(d, CHANGED)
    r2 = run(d, out, "run-002", NOW + DAY)
    assert r2["stop"]["code"] == "REVISION_REANALYSIS_UNVERIFIED" and "PROMPT_CHANGED" in r2["stop"]["detail"]


def test_the_previous_state_carries_the_stored_generation_not_the_current_constant(tmp_path):
    d, out, r1 = ok(tmp_path)
    entry = next(iter(RS.load(state_root(out))["dryrun"]["analysis"].values()))
    assert DR._stored_prompt_generation(entry) == DR.PROMPT_GENERATION
    assert DR._stored_prompt_generation(dict(entry, prompt_generation=OTHER_GEN)) == OTHER_GEN
    assert DR._stored_prompt_generation({}) == DR.PROMPT_GENERATION_UNRECORDED
    assert DR._stored_prompt_generation(None) == DR.PROMPT_GENERATION_UNRECORDED


def _states(tmp_path, stored_generation):
    d, out, r1 = ok(tmp_path)
    obs = next(iter(RS.load(state_root(out))["dryrun"]["observed"].values()))
    claims = [{"id": "s1", "type": "SOURCE_FACT", "text": "t"}]
    prev = DR._revision_state("rid", claims, obs, stored_generation)
    cur = DR._revision_state("rid", claims, obs)
    return prev, cur


def test_only_the_prompt_generation_changed_is_prompt_changed_and_awaits_reanalysis(tmp_path):
    prev, cur = _states(tmp_path, OTHER_GEN)
    res = RC.classify_revision(prev, cur, require_binding=True)
    assert res["scenarios"] == ["PROMPT_CHANGED"] and res["awaiting_independent_reanalysis"] is True


def test_identical_generation_and_claims_is_unchanged(tmp_path):
    prev, cur = _states(tmp_path, DR.PROMPT_GENERATION)
    res = RC.classify_revision(prev, cur, require_binding=True)
    assert res["scenarios"] == ["UNCHANGED"] and res["awaiting_independent_reanalysis"] is False


def test_an_old_generation_reanalysis_record_and_gate_binding_are_not_reused(tmp_path):
    prev, cur = _states(tmp_path, OTHER_GEN)
    old = dict(cur, prompt_generation=OTHER_GEN)
    art = bound_artifact(prev, old)
    rec = RC.make_reanalysis_record(prev, old, reviewer_identity="r", verdict="CONFIRMED",
                                    reanalysis_artifact_sha256=RC.sha256_text(RC.canonical_json(art)))
    res = RC.classify_revision(prev, cur, rec, art, require_binding=True)
    assert "PROMPT_CONTRACT_MISMATCH" in res["reanalysis_record"]["codes"] and res["reanalysis_record"]["status"] == "REJECTED"


def test_a_gate_result_bound_under_an_old_generation_is_refused_at_the_preview(tmp_path, monkeypatch):
    from adp import kiro_review as KR
    orig = KR.bind_gate

    def old_binding(res, files, **k):
        return orig(res, files, **dict(k, prompt_generation=OTHER_GEN))
    monkeypatch.setattr(DR.KR, "bind_gate", old_binding)
    res = run(gfx(tmp_path), tmp_path / "out", "run-001", NOW)
    assert res["outcome"] == "REFUSED" and res["stop"]["code"] == "PREVIEW_BINDING_REFUSED"
    assert "PROMPT_GENERATION_MISMATCH" in res["stop"]["detail"] and res["preview"] is None


def test_resume_after_a_refused_run_records_the_current_generation_only(tmp_path, monkeypatch):
    d, out = gfx(tmp_path), tmp_path / "out"
    monkeypatch.setattr(DR, "PROMPT_GENERATION", OTHER_GEN)
    from adp import kiro_review as KR
    orig = KR.bind_gate
    monkeypatch.setattr(DR.KR, "bind_gate", lambda res, files, **k: orig(res, files, **dict(k, prompt_generation="stale")))
    r1 = run(d, out, "run-001", NOW)
    assert r1["outcome"] == "REFUSED" and not RS.load(state_root(out))["dryrun"]["analysis"]  # nothing of the refused run is trusted
    monkeypatch.undo()
    r2 = run(d, out, "run-001", NOW + DAY)  # same run id, resumed under the current generation
    assert r2["outcome"] == "COMPLETED"
    idx = RS.load(state_root(out))["dryrun"]["analysis"]
    assert idx and all(e["prompt_generation"] == DR.PROMPT_GENERATION for e in idx.values())


# ======================================================================================================== Track B
@pytest.mark.parametrize("sentence", ["Kiro IDE is in preview mode.", "Kiro IDE is in public preview.", "Kiro IDE is in beta.",
                                      "The Kiro IDE is still in preview.", "Kiro IDE remains in preview."])
def test_product_name_subject_preview_with_a_stable_statement_is_a_contradiction(sentence):
    r = derive("Kiro IDE 1.2.0 adds templates. %s Release status: stable." % sentence)
    assert r["release_status"] == "unknown" and r["code"] == KRL.CONTRADICTION and r["basis"] is None


def test_product_name_subject_ga_with_a_prerelease_statement_is_a_contradiction():
    r = derive("Kiro IDE is generally available. Release status: public preview.")
    assert r["code"] == KRL.CONTRADICTION


def test_product_name_subject_graduation_does_not_contradict_stable():
    assert derive("Kiro IDE is no longer in preview. Release status: stable.")["release_status"] == "stable"


def test_product_name_alone_is_never_a_statement():
    r = derive("Kiro IDE is in preview mode.")
    assert r["release_status"] == "unknown" and r["code"] == KRL.NO_STATEMENT and r["basis"] is None


def test_product_name_subject_preview_with_a_prerelease_statement_stays_prerelease():
    assert derive("Kiro IDE is in preview mode. Release status: preview.")["release_status"] == "prerelease"


def test_another_product_or_version_is_not_about_this_record():
    assert derive("Kiro CLI is in preview mode. Release status: stable.")["release_status"] == "stable"
    assert derive("Kiro IDE is in preview mode. Release status: stable.", product="cli")["release_status"] == "stable"
    assert derive("Kiro IDE 1.1.0 is in preview mode. Release status: stable.")["release_status"] == "stable"


def test_a_bare_kiro_subject_is_unclear_and_review():
    r = derive("Kiro is in preview. Release status: stable.")
    assert r["release_status"] == "unknown" and r["code"] == KRL.AMBIGUOUS


def test_a_product_name_followed_by_a_noun_is_not_a_product_subject():
    assert KRL._product_subject("Kiro IDE is in preview mode.", "ide")
    assert not KRL._product_subject("Kiro IDE spec editor is in public preview.", "ide")
    assert not KRL._product_subject("Kiro IDE is in preview mode.", "cli")
    r = derive("Kiro IDE spec editor is in public preview. Release status: stable.")
    assert r["release_status"] == "unknown" and r["code"] == KRL.AMBIGUOUS


@pytest.mark.parametrize("sentence", ["Kiro IDE has beta support for hooks.", "Kiro IDE now offers a preview of the spec editor.",
                                      "Kiro IDE is adding a preview panel for hooks.", "Kiro IDE gets a beta tool."])
def test_product_name_with_a_non_copular_predicate_is_not_a_release_marker(sentence):
    """Review v1 Major: only "<product> is/are/... <status wording>" is a product subject. Other predicates about a feature never
    become a BLOCK; with a stable statement the unclear subject is REVIEW, and the code is never CONTRADICTION."""
    assert not KRL._product_subject(sentence, "ide")
    r = derive("Kiro IDE 1.2.0 adds templates. %s Release status: stable." % sentence)
    assert r["release_status"] != "stable" or r["code"] is None
    assert r["code"] != KRL.CONTRADICTION


def test_feature_preview_and_product_preview_are_not_mixed():
    feature = "The spec template editor is in public preview."
    assert derive("%s Release status: stable." % feature)["release_status"] == "stable"
    assert derive("%s Kiro IDE is in preview mode. Release status: stable." % feature)["code"] == KRL.CONTRADICTION


# ======================================================================================================== Track C
@pytest.mark.parametrize("sentence", ["The spec editor is in public preview.", "Spec editing is in beta.", "The agent hooks are in public preview.",
                                      "Steering files are in preview."])
def test_feature_sentence_without_a_listed_keyword_with_stable_is_review_not_pass(sentence):
    r = derive("Kiro IDE 1.2.0 adds templates. %s Release status: stable." % sentence)
    assert r["release_status"] == "unknown" and r["code"] == KRL.AMBIGUOUS and r["basis"] is None


def test_pipeline_routes_the_spec_editor_sentence_to_review_with_no_preview(tmp_path):
    import json
    from kiro_release_fx import copy_fx, rewrite
    from test_adp_wp71_e2e import rel
    d = copy_fx(tmp_path)
    rewrite(d, lambda t: t.replace("The spec template editor is in public preview.", "The spec editor is in public preview."))
    out = tmp_path / "out"
    res = DR.run_dry(str(d), str(out), now=NOW, run_id="run-001")
    gate = json.loads(rel(out, "runs/run-001/gate-result.json"))
    assert gate["verdict"] == "REVIEW" and res["stop"]["code"] == "GATE_REVIEW_REFUSED"
    assert res["preview"] is None and res["new_previews"] == 0 and res["analysed"] == [] and not (out / "preview").exists()


def test_pipeline_blocks_a_product_name_preview_sentence_with_no_preview(tmp_path):
    import json
    from kiro_release_fx import copy_fx, rewrite
    from test_adp_wp71_e2e import rel
    d = copy_fx(tmp_path)
    rewrite(d, lambda t: t.replace("The spec template editor is in public preview.", "Kiro IDE is in preview mode."))
    out = tmp_path / "out"
    res = DR.run_dry(str(d), str(out), now=NOW, run_id="run-001")
    gate = json.loads(rel(out, "runs/run-001/gate-result.json"))
    assert gate["verdict"] == "BLOCK" and KRL.GATE_CHECK_CONTRADICTION in gate["reason_codes"]
    assert res["stop"]["code"] == "GATE_BLOCK" and res["preview"] is None and not (out / "preview").exists()
