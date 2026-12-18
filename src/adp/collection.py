"""Collection, Source Inventory and the Source Completeness Gate."""
import os
import shutil
import tempfile
from dataclasses import dataclass, field
from typing import Optional

from . import registry as R
from .adapters import EXHAUSTIVE_SCOPES, AdapterError, AdapterPartial, Candidate
from .util import ensure_outside_repo

STATES = ("COMPLETE", "COLLECTION_PARTIAL", "COLLECTION_FAILED", "NOT_ENABLED")


class PrivateStore:
    """Temp area for normalized text. Must sit outside any git working tree. Never committed, never published."""

    def __init__(self, root=None):
        if root is None:
            root = tempfile.mkdtemp(prefix="adp-private-")
            self._owned = True
        else:
            self._owned = False
            ensure_outside_repo(root)
            os.makedirs(root, exist_ok=True)
        ensure_outside_repo(root)
        self.root = os.path.realpath(root)

    def write(self, cand):
        if not cand.text:
            return None
        d = os.path.join(self.root, cand.source_id)
        os.makedirs(d, exist_ok=True)
        path = os.path.join(d, cand.update_id + ".txt")
        with open(path, "w", encoding="utf-8") as f:
            f.write(cand.text)
        return path

    def cleanup(self):
        if self._owned:
            shutil.rmtree(self.root, ignore_errors=True)


@dataclass
class MergedCandidate:
    candidate: Candidate
    source_ids: list
    unstable: bool = False

    @property
    def update_id(self):
        return self.candidate.update_id


@dataclass
class SourceOutcome:
    source_id: str
    role: str
    status: str  # OK, FAILED, DISABLED
    inventory_count: int = 0
    failure: Optional[dict] = None
    reason: Optional[str] = None
    scope: Optional[str] = None  # COMPLETE_HISTORY, INCREMENTAL_REACHED_KNOWN, LIMITED, INCOMPLETE, NOT_COLLECTED
    pages: int = 0


@dataclass
class CollectionResult:
    package_id: str
    state: str
    outcomes: list
    candidates: list
    inventory: dict
    stopped_sources: list = field(default_factory=list)

    def scope_summary(self):
        return {o.source_id: {"scope": o.scope, "pages": o.pages} for o in self.outcomes}

    def failures(self, role):
        return [o.failure for o in self.outcomes if o.status == "FAILED" and o.role == role]

    def disabled(self):
        return [o.source_id for o in self.outcomes if o.status == "DISABLED"]

    def collection_block(self):
        """The `collection` object of an update record (data-model.md section 4)."""
        status = {"COMPLETE": "COMPLETE", "COLLECTION_FAILED": "COLLECTION_FAILED"}.get(self.state, "COLLECTION_PARTIAL")
        return {"status": status, "failures": self.failures("REQUIRED"), "auxiliary_failures": self.failures("AUXILIARY"),
                "disabled_sources": sorted(self.disabled())}


def completeness(outcomes):
    """Source Completeness Gate. Only required sources decide the package state."""
    req = [o for o in outcomes if o.role == "REQUIRED"]
    if not req:
        return "NOT_ENABLED"
    failed = [o for o in req if o.status == "FAILED"]
    ok = [o for o in req if o.status == "OK"]
    if failed:
        return "COLLECTION_PARTIAL" if ok else "COLLECTION_FAILED"
    if any(o.status == "DISABLED" for o in req):
        return "NOT_ENABLED"
    # A truncated read (page cap, request budget) is healthy but not exhaustive: never COMPLETE.
    if any(o.scope is not None and o.scope not in EXHAUSTIVE_SCOPES for o in ok):
        return "COLLECTION_PARTIAL"
    return "COMPLETE"


def _failure(source_id, e):
    return {"source_id": source_id, "kind": e.kind, "http_status": e.http_status, "message_code": e.message_code}


def collect_package(reg, package_id, adapters, now, store=None, manual=None, role_overrides=None, source_order=None):
    """Run every source of a package that passes the collect-stage gate.

    adapters: {source_id: adapter}. manual: {source_id: ManualAdapter}. A manual registration adds candidates
    but never makes a disabled required source healthy.
    source_order: optional list of source_ids (packages/<id>/package.json source_order). Not named sources follow in registry order.
    role_overrides: {source_id: role} from the package config (packages/<id>/package.json source_role_overrides). The package
    states which of its sources are alternates or auxiliary for it; the registry entry itself is not changed.
    """
    sources = reg.sources(package_id)
    if not sources:
        raise KeyError("unknown package: %s" % package_id)
    if source_order:  # package config: the sources that matter most for technical changes are read first (others keep registry order)
        rank = {sid: i for i, sid in enumerate(source_order)}
        sources = sorted(sources, key=lambda s: rank.get(s["source_id"], len(rank)))
    outcomes, merged, inventory, stopped = [], {}, {}, []

    def add(cands, sid):
        for c in cands:
            m = merged.get(c.update_id)
            if m is None:
                merged[c.update_id] = MergedCandidate(c, [sid])
            else:
                if sid not in m.source_ids:
                    m.source_ids.append(sid)
                if m.candidate.content_sha256 != c.content_sha256:
                    m.unstable = True

    for s in sources:
        sid, role = s["source_id"], (role_overrides or {}).get(s["source_id"], s["role"])
        manual_ok = False
        if manual and sid in manual:
            try:
                res = manual[sid].fetch(s)
            except AdapterError as e:
                outcomes.append(SourceOutcome(sid, role, "FAILED", failure=_failure(sid, e)))
                continue
            add(res.candidates, sid)
            inventory[sid] = [{"update_id": c.update_id, "published": c.published, "url": c.url,
                               "content_sha256": c.content_sha256} for c in res.candidates]
            manual_ok = s["method"] == "MANUAL"
        if s["method"] == "MANUAL":
            if manual_ok:
                outcomes.append(SourceOutcome(sid, role, "OK", len(inventory[sid]), scope="COMPLETE_HISTORY"))
            else:
                outcomes.append(SourceOutcome(sid, role, "DISABLED", reason="NO_MANUAL_INPUT", scope="NOT_COLLECTED"))
            continue
        ok, reason = R.check_stage(s, "collect", now)
        if not ok:
            outcomes.append(SourceOutcome(sid, role, "DISABLED", reason=reason, scope="NOT_COLLECTED"))
            continue
        adapter = adapters.get(sid)
        if adapter is None:
            outcomes.append(SourceOutcome(sid, role, "FAILED", failure={"source_id": sid, "kind": "NO_ADAPTER", "http_status": None, "message_code": "NO_ADAPTER"}))
            continue
        try:
            res = adapter.fetch(s)
        except AdapterPartial as e:
            # Pages read before the failure are kept as candidates, but the source is FAILED/INCOMPLETE.
            part = e.partial
            inventory[sid] = [{"update_id": c.update_id, "published": c.published, "url": c.url,
                               "content_sha256": c.content_sha256} for c in part.candidates]
            add(part.candidates, sid)
            outcomes.append(SourceOutcome(sid, role, "FAILED", len(part.candidates), failure=_failure(sid, e),
                                          scope="INCOMPLETE", pages=part.pages))
            if e.kind == "ACCESS_RESTRICTED":
                stopped.append(sid)
            continue
        except AdapterError as e:
            outcomes.append(SourceOutcome(sid, role, "FAILED", failure=_failure(sid, e), scope="INCOMPLETE"))
            if e.kind == "ACCESS_RESTRICTED":
                stopped.append(sid)  # no retry, no workaround; a re-evaluation trigger
            continue
        for c in res.candidates:
            if store is not None:
                store.write(c)
        inventory[sid] = [{"update_id": c.update_id, "published": c.published, "url": c.url,
                           "content_sha256": c.content_sha256} for c in res.candidates]
        add(res.candidates, sid)
        outcomes.append(SourceOutcome(sid, role, "OK", len(res.candidates),
                                      scope=getattr(res, "scope", "COMPLETE_HISTORY"), pages=getattr(res, "pages", 0)))
    state = completeness(outcomes)
    return CollectionResult(package_id, state, outcomes, sorted(merged.values(), key=lambda m: m.update_id),
                            inventory, stopped)
