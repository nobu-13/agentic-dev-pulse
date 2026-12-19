"""WP8b verification round: direct tests of safety boundaries that the mutation run (task-wp8b-pilot1-prep/mutation-results.md) showed were not pinned
by a test of their own. Each test fails when the named guard is removed. Synthetic data only, no network."""
import copy
import importlib.util
import json
import os

import pytest
from adp import division as DV
from adp import permission_gate as G
from adp import registry as R
from adp import scheduled_params as SP
from adp.collection import CollectionResult, SourceOutcome
from adp.util import REPO_ROOT, read_json
from adp_helpers import NOW
from test_adp_collection_first import evidence, zeta
from test_adp_route_groups import cfg as route_cfg
from wp8a_nonet import no_real_socket  # noqa: F401  (autouse fixture)

TODAY = NOW.date().isoformat()


def _granted(**ev):
    base = dict(confirmed_at="2025-01-01", expires_at="2026-01-01")
    base.update(ev)
    s = zeta("GRANTED", permission_evidence={"PUBLISH": evidence("PUBLISH", **base)})
    s["conditions"] = [{"text": "c", "satisfied": False}]
    return s


# ---- expired grant (registry.expired_time_limited_grant / stale_evidence / conditions_met) ----------------------------------------------------

def test_only_a_permitting_basis_makes_a_grant_an_expired_grant():
    d = G.evaluate(_granted(basis=["HUMAN_DECISION"]), "PUBLISH", NOW)  # stale confirmation: unmet conditions still stop it, but it is not a refused grant
    assert not d and d.code == "CONDITIONS_UNSATISFIED" and d.detail == "EVIDENCE_STALE"
    s = _granted(basis=["HUMAN_DECISION"])
    s["conditions"][0]["satisfied"] = True
    assert G.evaluate(s, "PUBLISH", NOW).allowed
    d = G.evaluate(_granted(), "PUBLISH", NOW)
    assert not d and d.code == "EVIDENCE_EXPIRED" and d.state == "PROHIBITED"


def test_a_grant_that_expires_today_is_not_expired_yet():
    assert G.evaluate(_granted(expires_at=TODAY), "PUBLISH", NOW).allowed
    assert not G.evaluate(_granted(expires_at="2026-12-08"), "PUBLISH", NOW).allowed


def test_a_condition_counts_as_satisfied_only_when_it_is_exactly_true():
    s = _granted(basis=["HUMAN_DECISION"])
    s["conditions"] = [{"text": "c", "satisfied": "yes"}]
    assert G.evaluate(s, "PUBLISH", NOW).code == "CONDITIONS_UNSATISFIED"
    s["conditions"] = ["not a dict"]
    assert G.evaluate(s, "PUBLISH", NOW).code == "CONDITIONS_UNSATISFIED"


# ---- registry.evidence_stop through check_stage ---------------------------------------------------------------------------------------------

@pytest.mark.parametrize("rec,expected", [
    (evidence("PUBLISH", revoked=False, revoked_at="2026-12-02"), (False, "EVIDENCE_REVOKED")),
    (evidence("PUBLISH", revoked=True), (False, "EVIDENCE_REVOKED")),
    (dict(evidence("PUBLISH"), revoked="no"), (False, "EVIDENCE_MALFORMED")),
    (dict(evidence("PUBLISH"), basis="LICENSE"), (False, "EVIDENCE_MALFORMED")),
    ("x", (False, "EVIDENCE_MALFORMED")),
    (evidence("PUBLISH", confirmed_at="2025-01-01", expires_at="2026-01-01"), (False, "EVIDENCE_EXPIRED")),  # old: (True, None); see test-contract-mapping.md
    (evidence("PUBLISH", basis=["HUMAN_DECISION"], confirmed_at="2025-01-01", expires_at="2026-01-01"), (True, None)),  # stale confirmation
])
def test_check_stage_publish_evidence_outcomes(rec, expected):
    assert R.check_stage(zeta("GRANTED", permission_evidence={"PUBLISH": rec}), "publish", NOW) == expected


# ---- division route groups ----------------------------------------------------------------------------------------------------------------------

def _col(outs):
    return CollectionResult("syn", "COMPLETE", outs, [], {})


def test_a_route_counts_only_when_its_own_status_is_ok_whatever_its_scope_says():
    outs = [SourceOutcome("syn-feed", "AUXILIARY", "FAILED", scope="COMPLETE_HISTORY"), SourceOutcome("syn-page", "AUXILIARY", "FAILED", scope="COMPLETE_HISTORY"),
            SourceOutcome("syn-crew", "REQUIRED", "OK", scope="COMPLETE_HISTORY")]
    d = DV.evaluate(route_cfg(), _col(outs))["divisions"]["ide"]
    assert d["route_groups"]["changelog"]["state"] == "NO_VALID_ROUTE" and d["collection_state"] != "COMPLETE"


def test_a_failed_own_source_keeps_a_division_with_a_complete_route_group_incomplete():
    c = route_cfg()
    c["source_ids"].append("syn-own")
    c["divisions"]["ide"]["source_ids"] = ["syn-own"]
    ok = lambda sid, role: SourceOutcome(sid, role, "OK", scope="COMPLETE_HISTORY")
    good = [ok("syn-feed", "AUXILIARY"), ok("syn-page", "AUXILIARY"), ok("syn-crew", "REQUIRED"), ok("syn-own", "REQUIRED")]
    assert DV.evaluate(c, _col(good))["divisions"]["ide"]["collection_state"] == "COMPLETE"
    bad = good[:3] + [SourceOutcome("syn-own", "REQUIRED", "FAILED", scope="NOT_COLLECTED")]
    d = DV.evaluate(c, _col(bad))["divisions"]["ide"]
    assert d["route_groups"]["changelog"]["state"] == "COMPLETE" and d["collection_state"] != "COMPLETE"


# ---- scheduled_params.validate --------------------------------------------------------------------------------------------------------------------

def _params():
    return copy.deepcopy(read_json(os.path.join(str(REPO_ROOT), SP.PARAMS_DIR, "kiro.json")))


def _probs(fn):
    p = _params()
    fn(p)
    return SP.validate(p, "kiro")


def _sr(path):
    def f(p):
        p["state_root"]["path"] = path
        p["state_root"]["argument"] = "--state-root " + path
        for k in p["cli_arguments"]:
            p["cli_arguments"][k] = p["cli_arguments"][k].replace(_params()["state_root"]["path"], path)
    return f


def test_shipped_parameters_are_valid():
    assert SP.validate(_params(), "kiro") == []


@pytest.mark.parametrize("path", ["/etc/kiro-x", "kiro-x", "<WORK>/../kiro-x", "<WORK>/state", "<WORK>/other-x"])
def test_state_root_must_be_a_package_state_root_under_work(path):
    assert any("state_root.path" in x for x in _probs(_sr(path)))


def test_a_boolean_is_not_a_request_budget():
    def f(p):
        p["request_budget"]["value"] = True
        p["request_budget"]["argument"] = "--request-budget 1"
    assert any("positive int" in x for x in _probs(f))


def test_an_em_dash_in_the_parameters_is_refused():
    assert "em dash in parameters" in _probs(lambda p: p["prompt_additions"].update(agent=p["prompt_additions"]["agent"] + " \u2014 x"))


# ---- Registry.load_with_overlay ------------------------------------------------------------------------------------------------------------------

def _overlay(mutate=None):
    doc = read_json(os.path.join(str(REPO_ROOT), "sources.json"))
    for s in doc["sources"]:
        if s["source_id"] in P.PILOT_SOURCES:
            s.update(enabled=True, enabled_by="x", enabled_at="2026-12-17", verified_by="x", verified_at="2026-12-17")
    if mutate:
        mutate(doc)
    return doc


def _put(tmp_path, doc, name="ov.json"):
    p = tmp_path / name
    p.write_text(json.dumps(doc))
    return str(p)


def _load(tmp_path, doc=None, path=None):
    return R.Registry.load_with_overlay("kiro", str(tmp_path / "kiro-s"), overlay=path or _put(tmp_path, doc))


def test_an_overlay_file_inside_the_repository_is_refused(tmp_path, monkeypatch):
    fake_repo = tmp_path / "repo"
    fake_repo.mkdir()
    monkeypatch.setattr(R, "REPO_ROOT", str(fake_repo))
    inside = _put(fake_repo, _overlay())
    with pytest.raises(ValueError, match="PILOT_REGISTRY_REFUSED"):
        _load(tmp_path, path=inside)
    _load(tmp_path, _overlay(), path=_put(tmp_path, _overlay()))  # the same content outside the repository is accepted


def test_a_relative_overlay_path_is_refused_even_when_the_file_exists(tmp_path, monkeypatch):
    _put(tmp_path, _overlay())
    monkeypatch.chdir(tmp_path)
    with pytest.raises(ValueError, match="PILOT_REGISTRY_REFUSED"):
        _load(tmp_path, path="ov.json")


def test_an_overlay_with_an_extra_top_level_key_or_another_schema_version_is_refused(tmp_path):
    for mutate in (lambda d: d.update(extra=1), lambda d: d.update(schema_version="adp-sources/v0")):
        with pytest.raises(ValueError, match="PILOT_REGISTRY_REFUSED"):
            _load(tmp_path, _overlay(mutate))


@pytest.mark.parametrize("field", ["eligibility_status", "publication_permission", "acquisition_permission", "process_permission"])
def test_an_overlay_cannot_change_eligibility_or_any_permission_of_a_kiro_source(tmp_path, field):
    def mutate(doc):
        s = next(x for x in doc["sources"] if x["package_id"] == "kiro")
        s[field] = "CHANGED" if isinstance(s.get(field), str) else dict(s.get(field) or {}, state="GRANTED", changed=True)
    with pytest.raises(ValueError, match="PILOT_REGISTRY_REFUSED"):
        _load(tmp_path, _overlay(mutate))


# ---- scripts/wp8b_pilot1.py ------------------------------------------------------------------------------------------------------------------------

_spec = importlib.util.spec_from_file_location("wp8b_pilot1_kills", os.path.join(REPO_ROOT, "scripts", "wp8b_pilot1.py"))
P = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(P)
URL = "https://api.github.com/repos/kirodotdev/KiroCrew/tags"


class _Inner:
    def __init__(self, resp=(200, {}, b"[]")):
        self.calls, self.resp = [], resp

    def __call__(self, method, url, headers, timeout, max_bytes):
        self.calls.append((method, url))
        return self.resp


@pytest.mark.parametrize("key", ["body", "body_html", "assets", "author", "content", "token", "authorization", "headers", "raw"])
def test_every_forbidden_key_is_rejected_by_the_redactor(key):
    for bad in ({key: "x"}, {"a": [{key.upper(): "x"}]}):
        with pytest.raises(ValueError, match="REDACTION"):
            P.walk_redaction(bad)


def test_the_report_is_redacted_before_it_is_written(tmp_path, monkeypatch):
    import test_adp_wp8b_pilot1 as T
    T.use_pre_enablement_baseline(monkeypatch)  # Pilot 1 reads the pre-enablement baseline of sources.json
    monkeypatch.setattr(T.P, "build_report", lambda **kw: {"body": "leak"})
    with pytest.raises(ValueError, match="REDACTION"):
        T.go(tmp_path, T.Net())
    assert not (tmp_path / "pilot" / "out" / "pilot1-report.json").exists()


def test_the_recorder_allows_get_only(tmp_path):
    inner = _Inner()
    rec = P.Recorder(inner, str(tmp_path))
    with pytest.raises(OSError):
        rec("POST", URL, {}, 1, 10)
    assert rec.stop == "ENDPOINT_MISMATCH" and inner.calls == []


@pytest.mark.parametrize("status,stop", [(403, "HTTP_403"), (429, "HTTP_429"), (500, "HTTP_500"), (404, "HTTP_404"), (301, "HTTP_301")])
def test_any_non_200_status_stops_the_recorder_and_nothing_more_is_requested(tmp_path, status, stop):
    inner = _Inner((status, {}, b"[]"))
    rec = P.Recorder(inner, str(tmp_path))
    assert rec("GET", URL, {}, 1, 10)[0] == status
    assert rec.stop == stop
    with pytest.raises(OSError):
        rec("GET", URL, {}, 1, 10)
    assert len(inner.calls) == 1
