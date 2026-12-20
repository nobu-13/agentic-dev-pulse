"""WP8-A2: the Permission Gate is enforced in the transport and per downstream stage. Synthetic permissions stay in tests."""
import json
import os

import pytest
from adp import net_transport as NT
from adp import permission_gate as PG
from adp.registry import Registry
from adp.util import REPO_ROOT
from adp_helpers import NOW, KIRO_DEV_ENABLED
from kiro_synth_registry import synthetic_registry, synthetic_source
from wp8a_nonet import no_real_socket  # noqa: F401  (autouse fixture)

SID = "wp8a-perm"
EP = "https://feed.example.org/releases.json"
OK = (200, {"content-type": "application/json"}, b"{}")


class Fake:
    def __init__(self):
        self.calls = []

    def __call__(self, *a):
        self.calls.append(a)
        return OK


def transport(stages, f=None, registry=None):
    f = f or Fake()
    reg = registry or synthetic_registry([SID], stages=stages, endpoints=[EP])
    return NT.NetTransport(SID, reg, [EP], f, NT.Budget(5), now=NOW), f


def test_acquire_alone_allows_neither_process_nor_publish_nor_redistribute():
    reg = synthetic_registry([SID], stages=("ACQUIRE",), endpoints=[EP])
    t, f = transport(("ACQUIRE",), registry=reg)
    assert t(EP).status == 200
    for st in ("PROCESS", "PUBLISH", "REDISTRIBUTE"):
        with pytest.raises(NT.NetError) as e:
            NT.require_stage(SID, st, reg, NOW)
        assert e.value.code == "PERMISSION_DENIED" and st in e.value.detail


def test_each_downstream_stage_is_independent():
    for st in ("PROCESS", "PUBLISH", "REDISTRIBUTE"):
        reg = synthetic_registry([SID], stages=(st,), endpoints=[EP], prohibit_acquire=True)  # was: no ACQUIRE evidence; now a known prohibition
        assert NT.require_stage(SID, st, reg, NOW).allowed
        for other in {"PROCESS", "PUBLISH", "REDISTRIBUTE"} - {st}:
            with pytest.raises(NT.NetError):
                NT.require_stage(SID, other, reg, NOW)
        t, f = transport((st,), registry=reg)
        with pytest.raises(NT.NetError) as e:  # no ACQUIRE: the transport refuses and never calls the opener
            t(EP)
        assert e.value.code == "PERMISSION_DENIED" and f.calls == []


def test_unknown_stage_and_unregistered_source_are_denied():
    reg = synthetic_registry([SID])
    with pytest.raises(NT.NetError):
        NT.require_stage(SID, "BOGUS", reg, NOW)
    with pytest.raises(NT.NetError):
        NT.require_stage("nope", "PROCESS", reg, NOW)
    t = NT.NetTransport("nope", reg, [EP], Fake(), NT.Budget(1), now=NOW)
    with pytest.raises(NT.NetError) as e:
        t(EP)
    assert e.value.code == "PERMISSION_DENIED"


def test_revocation_between_pages_stops_before_the_next_request_and_spends_no_budget():
    doc = {"schema_version": "adp-sources/v1", "sources": [synthetic_source(SID, ("ACQUIRE", "PROCESS"), endpoints=[EP])]}
    f = Fake()
    t = NT.NetTransport(SID, Registry(doc, now=NOW), [EP], f, NT.Budget(5), now=NOW)
    t(EP)
    doc["sources"][0]["permission_evidence"]["ACQUIRE"].update(revoked=True, revoked_at="2026-12-08")
    t.registry = Registry(doc, now=NOW)
    with pytest.raises(NT.NetError) as e:
        t(EP)
    assert e.value.code == "PERMISSION_DENIED" and len(f.calls) == 1 and t.budget.used == 1


def test_disabled_or_expired_source_is_refused():
    s = synthetic_source(SID, ("ACQUIRE",), endpoints=[EP])
    s["enabled"] = False
    reg = Registry({"schema_version": "adp-sources/v1", "sources": [s]}, now=NOW)
    t, f = transport(("ACQUIRE",), registry=reg)
    with pytest.raises(NT.NetError) as e:
        t(EP)
    assert "SOURCE_DISABLED" in str(e.value) or e.value.code == "PERMISSION_DENIED"
    assert f.calls == []


def test_redirect_hop_rechecks_the_gate():
    doc = {"schema_version": "adp-sources/v1", "sources": [synthetic_source(SID, ("ACQUIRE",), endpoints=[EP])]}
    reg = Registry(doc, now=NOW)
    calls = []

    def opener(*a):
        calls.append(a)
        doc["sources"][0]["permission_evidence"]["ACQUIRE"].update(revoked=True, revoked_at="2026-12-08")
        t.registry = Registry(doc, now=NOW)
        return 302, {"Location": EP}, b""

    t = NT.NetTransport(SID, reg, [EP], opener, NT.Budget(5), now=NOW)
    with pytest.raises(NT.NetError) as e:
        t(EP)
    assert e.value.code == "PERMISSION_DENIED" and len(calls) == 1


def test_real_registry_has_no_synthetic_permission_and_kiro_stays_disabled():
    with open(os.path.join(str(REPO_ROOT), "sources.json"), encoding="utf-8") as fh:
        raw = json.load(fh)
    kiro = [s for s in raw["sources"] if s["package_id"] == "kiro"]
    crew = ("kiro-crew-git-files", "kiro-crew-git-tags") + tuple(KIRO_DEV_ENABLED)  # Crew: enabled by the owner on 2026-12-19; kiro.dev: WP9 collection targets; every other Kiro source stays disabled
    assert kiro and all(s["enabled"] is (s["source_id"] in crew) for s in kiro)
    reg = Registry.load()
    for s in reg.sources():
        if s["package_id"] == "kiro":
            for st in PG.STAGES:
                d = PG.permit(s["source_id"], st, reg, NOW)
                if s["source_id"] in crew and st != "REDISTRIBUTE":
                    assert d.allowed and d.state == "UNCONFIRMED" and d.code == PG.COLLECTABLE_CODE  # allowed, never a recorded grant
                else:
                    assert not d
    assert "synthetic" not in json.dumps(raw).lower().replace("synthetic_fixture", "")
    assert not any("wp8a" in s["source_id"] for s in raw["sources"])
