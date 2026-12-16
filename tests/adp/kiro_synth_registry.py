"""In-test synthetic registry for the Kiro modules. Every source id here is made up; no real registry entry is ever permitted.

The registry has PERMITTED evidence for the listed stages only, so a test can show that a missing stage is refused.
"""
from adp import permission_gate as PG
from adp.registry import Registry
from adp_helpers import NOW, make_source

ALL_STAGES = (PG.STAGE_PROCESS, PG.STAGE_PUBLISH, PG.STAGE_REDISTRIBUTE)


def synthetic_source(sid, stages=ALL_STAGES, n=0, endpoints=None):
    s = make_source(sid=sid, endpoints=endpoints or ["repos/example-org/example-repo-%d/tags" % n])
    s["eligibility_status"] = "ELIGIBLE"
    s["permission_evidence"] = {}
    for st in PG.STAGES:
        on = st in stages
        s[PG.STAGE_PERMISSION_KEY[st]] = {"state": "GRANTED" if on else "UNCONFIRMED",
                                          "basis": ["WRITTEN_PERMISSION"] if on else ["NONE"], "evidence": "synthetic"}
        if on:
            s["permission_evidence"][st] = {"basis": ["WRITTEN_PERMISSION"], "scope": [st], "confirmed_at": "2026-12-01",
                                            "expires_at": "2099-12-31", "revoked": False, "revoked_at": None}
    s["automation_permission"] = {"state": "GRANTED", "basis": ["LICENSE"], "evidence": "synthetic"}
    return s


def synthetic_registry(ids, stages=ALL_STAGES, endpoints=None):
    """Registry object with one synthetic source per id."""
    return Registry({"schema_version": "adp-sources/v1",
                     "sources": [synthetic_source(i, stages, n, endpoints) for n, i in enumerate(ids)]}, now=NOW)
