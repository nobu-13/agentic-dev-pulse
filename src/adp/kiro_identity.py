"""Phase 2 WP7.1-A: persistent Kiro record identity map (adp-kiro-identity-map/v1).

`kiro_dedupe.resolve` gives each record a stateless id that depends only on the record's own identity material (see the
kiro_dedupe module docstring). This module keeps ids stable across runs: a record that a confirmed SAME match links to a
known id keeps that id, so a GUID change or URL change of a confirmed record, a backfill order change or a split into
batches does not mint a new id. Ambiguous matches are never merged or given a known id automatically.

Interface (all functions are pure except load_map / save_map, which touch only the explicit path given):

    resolve_and_assign(entries, identity_map=None, queue=None, *, run_id, at)
        -> (resolution, records, new_map, report)      # kiro_dedupe.resolve + assign_ids
    assign_ids(resolution, identity_map=None, *, run_id, at, queue_ambiguous=True)
        -> (records, new_map, report)
        records:  copies of resolution.records with the persistent record_id (sorted by record_id); a provisional
                  record also carries the flag ID_PROVISIONAL. resolution.records is not changed.
        new_map:  the updated map (the input map is not changed). Byte-identical for an identical re-run.
        report:   adp-kiro-identity-report/v1 dict: per record decision, reasons, linked ids, review pair ids, links
                  remapped to the persistent ids.
        Side effect: when queue_ambiguous is true, each ambiguous match against the map is added to
        resolution.queue (so the record is not publishable until a human decides the pair). A later run that passes
        the same queue with a decision reuses it: SAME links the id, DIFFERENT does not.
    empty_map() -> map
    load_map(path, repo_root=None) -> map             # missing file: empty_map(); damaged or conflicting: error
    save_map(path, identity_map, repo_root=None) -> real path   # atomic; refuses a conflicting transition
    dumps(identity_map) -> str                        # canonical JSON text written by save_map
    validate_map(identity_map) -> [(code, detail)]
    check_transition(old_map, new_map) -> [(code, detail)]
    check_map_path(path, repo_root=None) -> real path
    lookup(identity_map, alias) -> record id or None   # alias: an identity key, e.g. "url:https://...", "guid:src:g"
    id_for_ref(identity_map, ref) -> record id or None # ref: Entry.ref of an observation

Errors raise IdentityMapError with a stable `.code` (and `.errors`, the full list):
    MAP_PATH_INVALID, MAP_ROOT_INVALID, MAP_ROOT_NOT_KIRO, MAP_ROOT_FOREIGN, MAP_ROOT_FORBIDDEN, MAP_CORRUPT,
    MAP_SCHEMA, MAP_FIELD, RECORD_ID_FORMAT, RECORD_STATUS, RECORD_FIELD, OBSERVATION_FIELD, OBSERVATION_REF_MISMATCH,
    OBSERVATION_CONFLICT (one observation under two ids), ALIAS_CONFLICT (one alias under two ids), INDEX_MISMATCH,
    RETIRED_TARGET, MAP_SHA256, ID_REMOVED, ID_REASSIGNED, ALIAS_REASSIGNED, FIRST_SEEN_CHANGED, ORIGIN_CHANGED,
    STATUS_DOWNGRADE, HISTORY_REWRITTEN, ID_COLLISION, RUN_ID_INVALID, AT_INVALID.

Matching. The map stores, per id, the identity material of every observation (source id, kind, guid, url, anchor, url
scope, date, version, title slug, product; never text). A new run compares each record member with the stored
observations through `kiro_dedupe.decide`, the same ranked decision table as within a run:
    exact ref match                 -> link (the same observation)
    reviewer decision SAME          -> link;   reviewer decision DIFFERENT -> no link
    SAME (no slug review flag)      -> link
    REVIEW, or SAME needing a slug review -> ambiguous: never linked automatically, queued for a human
The target is the earliest (first_seen, id) CONFIRMED linked id, else the earliest PROVISIONAL one. A target reached
only through a non-exact link is dropped when the record is in an open in-run review or is also ambiguous with another
id. Two records claiming one id: the one holding that id's earliest observation keeps it; the other is ID_SPLIT.
A record without a target gets a fresh id: its stateless id, or `<stateless>-<sha256(sorted refs)[:6]>` when that id
is held by a different origin (a digest, never an ordinal). A record that is in review or ambiguous is PROVISIONAL: its
id is stored (status PROVISIONAL, observations, no aliases) so an identical re-run returns the same id, but it is never
promoted without a clean run. When a clean record links a PROVISIONAL id and a CONFIRMED one, the provisional id is
RETIRED (merged_into) and its observations move to the confirmed id. CONFIRMED ids are never removed or reassigned.

Aliases: every identity key of a confirmed record's members (`kiro_dedupe.identity_keys`) with first_seen. An alias is
held by one id only; an alias already held by another id is reported as shared and not added.

Known limits: batch dependence. Ids equal the one-batch ids for any split into batches, except where two observations of one
record (or of a pair under review) share no anchor key:
    URL change, same GUID (dedupe cases D4, D17): the one-batch id is reached only when the batch holding the anchor URL
        comes first; otherwise the first seen id is kept, stays stable in every later run and is never reassigned.
    GUID regeneration, URL unchanged (D16): in one batch both observations of each URL are in an open URL_REUSE review, so
        both get digest-suffixed PROVISIONAL ids. One observation per batch: the first seen one was clean when it was
        assigned, so it is CONFIRMED under its unsuffixed stateless id; the later one gets a suffixed PROVISIONAL id, an open
        review pair against the confirmed id and is not publishable. Nothing ambiguous is confirmed or linked automatically;
        a human SAME decision on the pair links it (the provisional id is then RETIRED into the confirmed one).
These cases are pinned by tests/adp/test_adp_wp71_identity.py (residual URL change, GUID regeneration).

Roots: the map file must be a .json file in a directory named kiro-* (kiro_run_state.check_root semantics) and never
under data/ or docs/evidence/. Synthetic use only in Phase 2. No network, no clock: callers pass `at` and `run_id`.
"""
import copy
import json
import os
import re
import tempfile
from dataclasses import replace

from . import kiro_dedupe as D
from . import kiro_run_state as KRS
from .kiro_feed import Entry
from .util import REPO_ROOT, canonical_json, sha256_text

SCHEMA = "adp-kiro-identity-map/v1"
REPORT_SCHEMA = "adp-kiro-identity-report/v1"
PACKAGE = "kiro"
MAP_FILE = "kiro-identity-map.json"
FORBIDDEN_ROOTS = ("data", os.path.join("docs", "evidence"))
CONFIRMED, PROVISIONAL, RETIRED = "CONFIRMED", "PROVISIONAL", "RETIRED"
STATUSES = (CONFIRMED, PROVISIONAL, RETIRED)
FLAG_PROVISIONAL = "ID_PROVISIONAL"
R_IN_RUN_REVIEW, R_AMBIGUOUS, R_MERGE, R_SPLIT = "IN_RUN_REVIEW", "AMBIGUOUS_MAP_MATCH", "ID_MERGE", "ID_SPLIT"
OBS_FIELDS = ("source_id", "kind", "title_slug", "url", "guid", "anchor", "url_scope", "date", "version", "product",
              "products", "first_seen")
RECORD_FIELDS = ("status", "first_seen", "first_run", "origin", "observations", "aliases", "history", "merged_into",
                 "merged_ids", "flags")
HISTORY_EVENTS = ("CREATED", "CREATED_PROVISIONAL", "OBSERVED", "CONFIRMED", "RETIRED", "ABSORBED")
_ID_RE = re.compile(r"^kiro-[a-z0-9][a-z0-9._-]*$")
_RUN_ID_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{2,79}$")  # same rule as kiro_run_state run ids
_AT_RE = re.compile(r"^\d{4}-\d{2}-\d{2}(T\d{2}:\d{2}:\d{2}Z)?$")


class IdentityMapError(ValueError):
    def __init__(self, code, detail="", errors=None):
        super().__init__("%s%s" % (code, ": " + detail if detail else ""))
        self.code = code
        self.errors = errors or [(code, detail)]


# ----------------------------------------------------------------------------------------------------- map I/O

def check_map_path(path, repo_root=None):
    """The map file must be a .json file whose directory is a kiro-* root outside data/ and docs/evidence/."""
    if not isinstance(path, (str, os.PathLike)) or not os.fspath(path) or not os.fspath(path).endswith(".json"):
        raise IdentityMapError("MAP_PATH_INVALID", "a .json file path is required")
    real = os.path.realpath(os.fspath(path))
    if os.path.isdir(real):
        raise IdentityMapError("MAP_PATH_INVALID", "path is a directory")
    repo = os.path.realpath(os.fspath(repo_root if repo_root is not None else REPO_ROOT))
    for bad in FORBIDDEN_ROOTS:  # stricter than run state: the whole docs/evidence tree is refused
        base = os.path.realpath(os.path.join(repo, bad))
        if real == base or real.startswith(base + os.sep):
            raise IdentityMapError("MAP_ROOT_FORBIDDEN", bad)
    try:
        KRS.check_root(os.path.dirname(real), repo)
    except KRS.KiroRunStateError as e:
        raise IdentityMapError(e.code.replace("STATE_ROOT_", "MAP_ROOT_"), str(e))
    return real


def empty_map():
    m = {"schema_version": SCHEMA, "package": PACKAGE, "records": {}, "aliases": {}}
    m["map_sha256"] = _digest(m)
    return m


def _digest(m):
    return sha256_text(canonical_json({k: v for k, v in m.items() if k != "map_sha256"}))


def dumps(m):
    return json.dumps(m, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def load_map(path, repo_root=None):
    real = check_map_path(path, repo_root)
    if not os.path.exists(real):
        return empty_map()
    try:
        with open(real, encoding="utf-8") as f:
            m = json.load(f)
    except (OSError, ValueError):
        raise IdentityMapError("MAP_CORRUPT", "unreadable")
    errs = validate_map(m)
    if errs:
        raise IdentityMapError(errs[0][0], errs[0][1], errs)
    return m


def save_map(path, m, repo_root=None):
    """Validate, refuse a conflicting transition from the map already at `path`, then write atomically."""
    real = check_map_path(path, repo_root)
    errs = validate_map(m)
    if errs:
        raise IdentityMapError(errs[0][0], errs[0][1], errs)
    if os.path.exists(real):
        terrs = check_transition(load_map(real, repo_root), m)
        if terrs:
            raise IdentityMapError(terrs[0][0], terrs[0][1], terrs)
    d = os.path.dirname(real)
    os.makedirs(d, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".tmp-", suffix=".json", dir=d)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(dumps(m))
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, real)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise
    return real


# -------------------------------------------------------------------------------------------------- validation

def _obs_entry(o):
    return Entry(source_id=o["source_id"], kind=o["kind"], title=o["title_slug"], url=o["url"], guid=o["guid"],
                 anchor=o["anchor"], url_scope=o["url_scope"], date=o["date"], version=o["version"], product=o["product"],
                 products=tuple(o["products"]), class_reason="IDENTITY_MAP")


def _obs_of(e, at):
    return {"source_id": e.source_id, "kind": e.kind, "title_slug": e.title_slug, "url": e.url, "guid": e.guid,
            "anchor": e.anchor, "url_scope": e.url_scope, "date": e.date, "version": e.version, "product": e.product,
            "products": list(e.products), "first_seen": at}


def _derived_index(records):
    return {a: rid for rid, r in records.items() for a in r["aliases"]}


def validate_map(m):
    """Returns [(code, detail)]; empty means well formed, internally consistent and the hash matches."""
    if not isinstance(m, dict) or m.get("schema_version") != SCHEMA or m.get("package") != PACKAGE:
        return [("MAP_SCHEMA", "schema_version or package")]
    if set(m) != {"schema_version", "package", "records", "aliases", "map_sha256"} or not isinstance(m["records"], dict) \
            or not isinstance(m["aliases"], dict) or not isinstance(m["map_sha256"], str):
        return [("MAP_FIELD", "top level fields")]
    errs, ref_at, alias_at = [], {}, {}
    for rid, r in sorted(m["records"].items()):
        if not _ID_RE.match(rid):
            errs.append(("RECORD_ID_FORMAT", rid[:80]))
        if not isinstance(r, dict) or set(r) != set(RECORD_FIELDS):
            errs.append(("RECORD_FIELD", rid[:80]))
            continue
        if r["status"] not in STATUSES:
            errs.append(("RECORD_STATUS", rid))
            continue
        if not (isinstance(r["observations"], dict) and isinstance(r["aliases"], dict) and isinstance(r["history"], list)
                and isinstance(r["merged_ids"], list) and isinstance(r["flags"], list) and isinstance(r["origin"], str)
                and isinstance(r["first_seen"], str) and isinstance(r["first_run"], str)):
            errs.append(("RECORD_FIELD", rid))
            continue
        if r["status"] == RETIRED:
            tgt = m["records"].get(r["merged_into"])
            if not isinstance(tgt, dict) or tgt.get("status") == RETIRED or r["observations"] or r["aliases"]:
                errs.append(("RETIRED_TARGET", rid))
        elif r["merged_into"] is not None:
            errs.append(("RETIRED_TARGET", rid))
        if r["status"] != CONFIRMED and r["aliases"]:
            errs.append(("RECORD_STATUS", "%s: only confirmed ids hold aliases" % rid))
        if not all(isinstance(h, dict) and h.get("event") in HISTORY_EVENTS for h in r["history"]):
            errs.append(("RECORD_FIELD", "%s history" % rid))
        for ref, o in sorted(r["observations"].items()):
            if not isinstance(o, dict) or set(o) != set(OBS_FIELDS) or not isinstance(o.get("products"), list):
                errs.append(("OBSERVATION_FIELD", "%s %s" % (rid, ref[:20])))
                continue
            try:
                ok = _obs_entry(o).ref == ref
            except (TypeError, AttributeError):
                ok = False
            if not ok:
                errs.append(("OBSERVATION_REF_MISMATCH", "%s %s" % (rid, ref[:20])))
            if ref in ref_at:
                errs.append(("OBSERVATION_CONFLICT", "%s under %s and %s" % (ref, ref_at[ref], rid)))
            ref_at.setdefault(ref, rid)
        for a in sorted(r["aliases"]):
            if a in alias_at:
                errs.append(("ALIAS_CONFLICT", "%s under %s and %s" % (a[:80], alias_at[a], rid)))
            alias_at.setdefault(a, rid)
    if not errs and m["aliases"] != _derived_index(m["records"]):
        errs.append(("INDEX_MISMATCH", "alias index does not match the records"))
    if _digest(m) != m["map_sha256"]:
        errs.append(("MAP_SHA256", "hash does not match content"))
    return errs


def check_transition(old, new):
    """Refuse a new map that removes or reassigns what the old map assigned. Returns [(code, detail)]."""
    errs = []
    o_recs, n_recs = old["records"], new["records"]
    n_ref = {ref: rid for rid, r in n_recs.items() for ref in r["observations"]}
    for rid, r in sorted(o_recs.items()):
        n = n_recs.get(rid)
        if n is None:
            errs.append(("ID_REMOVED", rid))
            continue
        if n["first_seen"] != r["first_seen"]:
            errs.append(("FIRST_SEEN_CHANGED", rid))
        if n["origin"] != r["origin"] or n["first_run"] != r["first_run"]:
            errs.append(("ORIGIN_CHANGED", rid))
        allowed = {CONFIRMED: (CONFIRMED,), PROVISIONAL: STATUSES, RETIRED: (RETIRED,)}[r["status"]]
        if n["status"] not in allowed:
            errs.append(("STATUS_DOWNGRADE", "%s %s -> %s" % (rid, r["status"], n["status"])))
        if n["history"][:len(r["history"])] != r["history"]:
            errs.append(("HISTORY_REWRITTEN", rid))
        for ref in r["observations"]:
            ok = {rid} if r["status"] != PROVISIONAL else {rid, n.get("merged_into")}
            if n_ref.get(ref) not in ok:
                errs.append(("ID_REASSIGNED", "%s moved from %s to %s" % (ref, rid, n_ref.get(ref))))
    for a, rid in sorted(old["aliases"].items()):
        if new["aliases"].get(a) != rid:
            errs.append(("ALIAS_REASSIGNED", "%s: %s -> %s" % (a[:80], rid, new["aliases"].get(a))))
    return errs


def lookup(m, alias):
    return m["aliases"].get(alias)


def id_for_ref(m, ref):
    return next((rid for rid, r in m["records"].items() if ref in r["observations"]), None)


# -------------------------------------------------------------------------------------------------- assignment

def _tokens(e):
    t = [("slug", e.title_slug)]
    if e.guid:
        t.append(("guid", e.guid))
    if D._entry_level_url(e):
        t.append(("url", D._url_id(e)))
    if e.version:
        t.append(("ver", e.version))
    return t


def _origin(rec):
    return sha256_text(canonical_json(sorted(rec.refs)))


def _history(at, run_id, event, refs=(), aliases=(), detail=None):
    return {"at": at, "run_id": run_id, "event": event, "refs": sorted(refs), "aliases": sorted(aliases), "detail": detail}


def resolve_and_assign(entries, identity_map=None, queue=None, *, run_id, at):
    res = D.resolve(entries, queue)
    recs, new_map, report = assign_ids(res, identity_map, run_id=run_id, at=at)
    return res, recs, new_map, report


def assign_ids(resolution, identity_map=None, *, run_id, at, queue_ambiguous=True):
    """See the module docstring. Returns (records, new_map, report)."""
    if not isinstance(run_id, str) or not _RUN_ID_RE.match(run_id):
        raise IdentityMapError("RUN_ID_INVALID")
    if not isinstance(at, str) or not _AT_RE.match(at):
        raise IdentityMapError("AT_INVALID")
    old = identity_map if identity_map is not None else empty_map()
    errs = validate_map(old)
    if errs:
        raise IdentityMapError(errs[0][0], errs[0][1], errs)
    m = copy.deepcopy(old)
    recs = m["records"]
    queue = resolution.queue
    blocked = queue.blocked_refs()
    obs, index = {}, {}
    for rid, r in sorted(recs.items()):
        for ref, o in r["observations"].items():
            e = _obs_entry(o)
            obs[ref] = (rid, e)
            for t in _tokens(e):
                index.setdefault(t, set()).add(ref)

    order = sorted(resolution.records, key=lambda r: r.record_id)
    info = {}
    for rec in order:
        exact, same, amb = set(), set(), {}
        for mbr in rec.members:
            if mbr.ref in obs:  # the same observation; it is still compared with the others (a decided SAME may link)
                exact.add(obs[mbr.ref][0])
            for oref in sorted(set().union(*(index.get(t, set()) for t in _tokens(mbr)))):
                rid, o = obs[oref]
                if oref == mbr.ref or rid in exact and obs.get(mbr.ref, (None,))[0] == rid:
                    continue
                a, b = sorted((mbr, o), key=D.order_key)
                d = queue.decisions.get(D.pair_id(a, b))
                if d:
                    if d["outcome"] == D.SAME:
                        same.add(rid)
                    continue
                v = D.decide(a, b)
                if v.outcome == D.SAME and D.FLAG_SLUG_REVIEW not in v.flags:
                    same.add(rid)
                elif v.outcome == D.SAME:
                    amb.setdefault(rid, []).append((a, b, D._v(D.REVIEW, "SLUG_COLLISION", *v.signals), D.SAME))
                elif v.outcome == D.REVIEW:
                    amb.setdefault(rid, []).append((a, b, v, "NONE"))
        info[rec.record_id] = {"exact": exact, "same": same, "amb": amb, "in_review": bool(rec.refs & blocked),
                               "excluded": set(), "reasons": set()}

    def first_obs(rid, refs):
        held = [(recs[rid]["observations"][r]["first_seen"], r) for r in refs if r in recs[rid]["observations"]]
        return min(held) if held else None

    def select(rec):
        i = info[rec.record_id]
        linked = (i["exact"] | i["same"]) - i["excluded"]
        conf = sorted(x for x in linked if recs[x]["status"] == CONFIRMED)
        prov = sorted(x for x in linked if recs[x]["status"] == PROVISIONAL)
        # an exact (same observation) link beats a decided or SAME link; a confirmed id beats a provisional one
        pool = [x for x in conf if x in i["exact"]] or conf or [x for x in prov if x in i["exact"]] or prov
        if len(conf) > 1:
            i["reasons"].add(R_MERGE)
        if not pool:
            return None
        target = min(pool, key=lambda x: (recs[x]["first_seen"], x))
        if target not in i["exact"]:
            if i["in_review"]:
                i["reasons"].add(R_IN_RUN_REVIEW)
                return None
            if set(i["amb"]) - {target}:
                i["reasons"].add(R_AMBIGUOUS)
                return None
        return target

    targets = {}
    for _ in range(len(order) + 1):
        targets = {rec.record_id: select(rec) for rec in order}
        claims = {}
        for rec in order:
            if targets[rec.record_id]:
                claims.setdefault(targets[rec.record_id], []).append(rec)
        conflict = False
        for tid, group in sorted(claims.items()):
            if len(group) < 2:
                continue
            conflict = True
            held = [(first_obs(tid, r.refs), r.record_id) for r in group if tid in info[r.record_id]["exact"]]
            winner = min(held)[1] if held else None
            for r in group:
                if r.record_id != winner:
                    info[r.record_id]["excluded"].add(tid)
                    info[r.record_id]["reasons"].add(R_SPLIT)
        if not conflict:
            break

    owner = {ref: rid for rid, r in recs.items() for ref in r["observations"]}
    claimed = {t for t in targets.values() if t}
    final, out_recs, rows, review_pairs, shared, used = {}, [], [], set(), {}, set()

    def add_aliases(tid, rec):
        added = []
        for a in sorted({k for mbr in rec.members for k in D.identity_keys(mbr)}):
            holder = m["aliases"].get(a)
            if holder is None:
                recs[tid]["aliases"][a] = at
                m["aliases"][a] = tid
                added.append(a)
            elif holder != tid:
                shared.setdefault(a, set()).update({holder, tid})
        return added

    for rec in order:
        i, sid = info[rec.record_id], rec.record_id
        tid = targets[sid]
        amb_other = sorted(set(i["amb"]) - {tid})
        if amb_other:
            i["reasons"].add(R_AMBIGUOUS)
        if i["in_review"]:
            i["reasons"].add(R_IN_RUN_REVIEW)
        clean = not i["in_review"] and not amb_other and R_SPLIT not in i["reasons"]
        if queue_ambiguous:
            for rid in amb_other:
                for a, b, v, proposed in i["amb"][rid]:
                    review_pairs.add(queue.add(a, b, v, proposed))
        added_refs, added_aliases, decision = [], [], None
        if tid is None:
            origin = _origin(rec)
            cands = [sid, "%s-%s" % (sid, origin[:6]), "%s-%s" % (sid, origin[:12])]
            tid = next((c for c in cands if c not in used and c not in claimed and (c not in recs or recs[c]["origin"] == origin)), None)
            if tid is None:
                raise IdentityMapError("ID_COLLISION", sid)
            if tid not in recs:
                recs[tid] = {"status": CONFIRMED if clean else PROVISIONAL, "first_seen": at, "first_run": run_id,
                             "origin": origin, "observations": {}, "aliases": {}, "history": [], "merged_into": None,
                             "merged_ids": [], "flags": sorted(i["reasons"])}
                fresh = [mbr for mbr in rec.members if mbr.ref not in owner]
                for mbr in fresh:
                    recs[tid]["observations"][mbr.ref] = _obs_of(mbr, at)
                    owner[mbr.ref] = tid
                added_refs = [mbr.ref for mbr in fresh]
                if clean:
                    added_aliases = add_aliases(tid, rec)
                recs[tid]["history"].append(_history(at, run_id, "CREATED" if clean else "CREATED_PROVISIONAL",
                                                     added_refs, added_aliases))
                decision = "NEW"
            else:
                decision = "REUSED_ORIGIN"
        else:
            decision = "REUSED"
        if decision != "NEW" and clean:
            t = recs[tid]
            for pid in sorted((i["exact"] | i["same"]) - {tid}):
                if recs[pid]["status"] == PROVISIONAL and pid not in claimed:  # superseded provisional id: retire and move its observations
                    moved = sorted(recs[pid]["observations"])
                    for ref in moved:
                        t["observations"][ref] = recs[pid]["observations"][ref]
                        owner[ref] = tid
                    recs[pid]["observations"] = {}
                    recs[pid]["status"], recs[pid]["merged_into"] = RETIRED, tid
                    recs[pid]["history"].append(_history(at, run_id, "RETIRED", moved, (), tid))
                    t["history"].append(_history(at, run_id, "ABSORBED", moved, (), pid))
                elif recs[pid]["status"] == CONFIRMED and pid not in t["merged_ids"]:
                    t["merged_ids"] = sorted(t["merged_ids"] + [pid])
            fresh = [mbr for mbr in rec.members if mbr.ref not in owner]
            for mbr in fresh:
                t["observations"][mbr.ref] = _obs_of(mbr, at)
                owner[mbr.ref] = tid
            added_refs = [mbr.ref for mbr in fresh]
            promoted = t["status"] == PROVISIONAL
            if promoted:
                t["status"] = CONFIRMED
            added_aliases = add_aliases(tid, rec)
            if promoted:
                t["history"].append(_history(at, run_id, "CONFIRMED", added_refs, added_aliases))
            elif added_refs or added_aliases:
                t["history"].append(_history(at, run_id, "OBSERVED", added_refs, added_aliases))
        if tid in used:
            raise IdentityMapError("ID_COLLISION", tid)
        used.add(tid)
        final[sid] = tid
        provisional = not clean or recs[tid]["status"] != CONFIRMED
        out_recs.append(replace(rec, record_id=tid, flags=tuple(sorted(set(rec.flags) | ({FLAG_PROVISIONAL} if provisional else set())))))
        rows.append({"record_id": tid, "stateless_id": sid, "decision": decision,
                     "status": PROVISIONAL if provisional else CONFIRMED, "reasons": sorted(i["reasons"]),
                     "linked_ids": sorted(i["exact"] | i["same"]), "ambiguous_ids": amb_other,
                     "observations_added": sorted(added_refs), "aliases_added": sorted(added_aliases)})
    m["map_sha256"] = _digest(m)
    errs = validate_map(m) + check_transition(old, m)
    if errs:  # a defect guard: assignment must never produce a conflicting map
        raise IdentityMapError(errs[0][0], errs[0][1], errs)
    links = sorted({tuple(sorted((final[a], final[b]))) + (r,) for a, b, r in resolution.links})
    rows.sort(key=lambda r: r["record_id"])
    report = {"schema_version": REPORT_SCHEMA, "run_id": run_id, "at": at, "records": rows,
              "id_changes": {s: f for s, f in sorted(final.items()) if s != f}, "review_pairs": sorted(review_pairs),
              "shared_aliases": {a: sorted(ids) for a, ids in sorted(shared.items())}, "links": [list(l) for l in links],
              "counts": {"records": len(rows), "new": sum(r["decision"] == "NEW" for r in rows),
                         "reused": sum(r["decision"] != "NEW" for r in rows),
                         "provisional": sum(r["status"] == PROVISIONAL for r in rows)}}
    return sorted(out_recs, key=lambda r: r.record_id), m, report
