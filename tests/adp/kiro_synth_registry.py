"""In-test synthetic registry for the Kiro modules. Every source id here is made up; no real registry entry is ever permitted.

The registry has PERMITTED evidence for the listed stages only. Collection-first (WP8a): a stage that is merely unconfirmed is
no longer refused, so an unlisted stage is recorded as NOT_GRANTED (a known prohibition) and the test shows it is refused.
Use `unconfirmed=True` for the collection-first case: unlisted stages stay UNCONFIRMED and are allowed for ACQUIRE/PROCESS/PUBLISH.
"""
from adp import permission_gate as PG
from adp.registry import Registry
from adp_helpers import NOW, make_source

ALL_STAGES = (PG.STAGE_PROCESS, PG.STAGE_PUBLISH, PG.STAGE_REDISTRIBUTE)


def synthetic_source(sid, stages=ALL_STAGES, n=0, endpoints=None, unconfirmed=False, prohibit_acquire=False):
    s = make_source(sid=sid, endpoints=endpoints or ["repos/example-org/example-repo-%d/tags" % n])
    s["eligibility_status"] = "ELIGIBLE"
    s["permission_evidence"] = {}
    for st in PG.STAGES:
        on = st in stages
        s[PG.STAGE_PERMISSION_KEY[st]] = {"state": "GRANTED" if on else ("UNCONFIRMED" if unconfirmed else "NOT_GRANTED"),
                                          "basis": ["WRITTEN_PERMISSION"] if on else ["NONE"], "evidence": "synthetic"}
        if on:
            s["permission_evidence"][st] = {"basis": ["WRITTEN_PERMISSION"], "scope": [st], "confirmed_at": "2026-12-01",
                                            "expires_at": "2099-12-31", "revoked": False, "revoked_at": None}
    s["automation_permission"] = {"state": "GRANTED", "basis": ["LICENSE"], "evidence": "synthetic"}
    # ACQUIRE is not in ALL_STAGES but collection stays allowed (the legacy `collect` check and the collection-first gate both pass), so
    # it is prohibited only on request (prohibit_acquire=True), recorded as a known_prohibitions entry (an enabled entry cannot carry a NOT_GRANTED automation permission).
    banned = [] if unconfirmed else [st for st in PG.STAGES if st not in stages and (st != PG.STAGE_ACQUIRE or prohibit_acquire)]
    if prohibit_acquire:
        s["automation_permission"] = {"state": "UNCONFIRMED", "basis": ["NONE"], "evidence": "synthetic"}
    s["classification"] = {"scope": "IN_SCOPE", "prohibition_review": "RESOLVED", "scope_reason": "synthetic", "confirmed_terms": [], "unconfirmed": ["synthetic"],
                           "collectable_range": "synthetic", "technical_method": "synthetic",
                           "known_prohibitions": [{"stages": banned, "text": "synthetic known prohibition"}] if banned else []}
    return s


def synthetic_registry(ids, stages=ALL_STAGES, endpoints=None, **kw):
    """Registry object with one synthetic source per id. kw: unconfirmed, prohibit_acquire (see synthetic_source)."""
    return Registry({"schema_version": "adp-sources/v1",
                     "sources": [synthetic_source(i, stages, n, endpoints, **kw) for n, i in enumerate(ids)]}, now=NOW)
