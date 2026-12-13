"""WP7.2 XR-3 review follow-up (2026-12-14-120000-review.md): revision-compat reanalysis flag strictness, first-analysis HAND_EDIT and the
default-mode package note. Synthetic only."""
import json

import pytest

from adp import kiro_revision_compat as RC
from test_adp_wp72_review import C1, C2, RUN_NOW, run, st


@pytest.mark.parametrize("bad", ["no", "yes", 1, 0, "", None, [], {}])
def test_non_bool_independent_reanalysis_is_rejected(bad):
    with pytest.raises(RC.CompatError) as e:
        RC.classify_revision(st([C1]), st([C1, C2], independent_reanalysis=bad))
    assert e.value.code == "INPUT_MALFORMED"


def test_only_true_clears_awaiting_and_a_truthy_string_cannot():
    prev = st([C1])
    cur = st([C1, C2], independent_reanalysis=True)
    assert RC.classify_revision(prev, cur)["awaiting_independent_reanalysis"] is False
    assert RC.classify_revision(prev, st([C1, C2], independent_reanalysis=False))["awaiting_independent_reanalysis"] is True
    with pytest.raises(RC.CompatError):
        RC.classify_revision(prev, st([C1, C2], independent_reanalysis="no"))


def test_first_analysis_hand_edit_is_a_scenario_and_awaits_reanalysis():
    r = RC.classify_revision(None, st([C1], origin="HAND_EDIT"))
    assert r["scenarios"] == ["NEW", "HAND_EDIT"] and r["awaiting_independent_reanalysis"] is True
    assert r["approval"] is None and r["state"] == "CANDIDATE_UNAPPROVED"
    r2 = RC.classify_revision(None, st([C1], origin="HAND_EDIT", independent_reanalysis=True))
    assert r2["awaiting_independent_reanalysis"] is True, "a hand edit never counts as the independent reanalysis"


def test_first_agent_analysis_is_still_new_and_not_awaiting():
    r = RC.classify_revision(None, st([C1]))
    assert r["scenarios"] == ["NEW"] and r["awaiting_independent_reanalysis"] is False


def _package(out):
    return json.loads((out / "private-review" / "run-001" / "human-review-package.json").read_text(encoding="utf-8"))


def test_default_mode_package_note_does_not_claim_the_preview_was_refused(tmp_path):
    out, res = run(tmp_path)
    assert res["preview"]
    notes = " ".join(_package(out)["notes"])
    assert "no preview were produced" not in notes and "strict_preview is off" in notes


def test_strict_mode_package_note_still_states_the_refusal(tmp_path):
    out, res = run(tmp_path, strict_preview=True)
    assert res["preview"] is None
    assert "no analysis and no preview were produced" in " ".join(_package(out)["notes"])


def test_default_mode_package_lists_no_refusal_code_and_strict_mode_does(tmp_path):
    out, _ = run(tmp_path)
    assert _package(out)["preview_refusal_codes"] == []
    (tmp_path / "s").mkdir()
    out2, _ = run(tmp_path / "s", strict_preview=True)
    assert _package(out2)["preview_refusal_codes"] == ["GATE_REVIEW_REFUSED"]
