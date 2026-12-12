"""Phase 2 WP3: product classification, entry keys, ranked identity decision and the human review queue.

Implements docs/design/phase-2/wp1-1/dedupe-design.md. Identity signals are ranked, not combined. Any conflicting or
ambiguous signal sends the pair to the review queue and nothing is merged. Nothing here reads a network or a file.
Existing AI-DLC update IDs are not produced or changed by this module (new IDs use the `kiro-` namespace only).

Record ids (WP7.1-A). `resolve` first puts the entries into a canonical order (`order_key`), so every output (groups,
queue items, ids, content choice) is independent of input order. A record id is
`kiro-<slug(product)>-<sha256(anchor)[:12]>`, where the anchor is the identity key of the confirmed member set chosen by
key rank (url < guid < ver < slug, see `identity_keys`) and then by sorted value, never by input position. The id does
not depend on unrelated records. Two co-existing records can share an anchor only when they are in a review relation
(same entry URL or same source GUID but not merged); both then get `-<sha256(sorted member refs)[:6]>` (a digest, never
an ordinal). Persistent ids across runs (GUID change, URL change, batches) are kept by `kiro_identity.assign_ids`.
"""
import re
from dataclasses import dataclass, field
from itertools import combinations

from .kiro_feed import Entry
from .util import canonical_json, canonical_key, normalize_text, sha256_text, slug

SAME, DIFFERENT, RELATED, REVIEW = "SAME", "DIFFERENT", "RELATED", "REVIEW"
REVIEW_REASONS = ("GUID_CROSS_SOURCE_COLLISION", "URL_REUSE", "SLUG_COLLISION", "CONFLICT", "URL_CHANGED_MISMATCH")
AGGREGATE_GUID_REGENERATION = "GUID_REGENERATION"
FLAG_CONTENT_UPDATE, FLAG_URL_CHANGED, FLAG_SLUG_REVIEW = "CONTENT_UPDATE", "URL_CHANGED", "SLUG_COLLISION_REVIEW"
RELATED_TITLE_JACCARD = 0.5  # PROVISIONAL (INFERENCE): the threshold is UNKNOWN in the design; related links only, never merges

DIVISIONS = ("ide", "cli", "web", "crew", "powers")
UNCLASSIFIED = "unclassified"
_PRODUCT_TOKENS = (("ide", r"\bkiro ide\b|\bide\b"), ("cli", r"\bkiro cli\b|\bcli\b"), ("web", r"\bkiro web\b"),
                   ("crew", r"\bcrew\b"), ("powers", r"\bpowers?\b"))
_ITEM_TOKENS = (("Mobile", r"\bmobile\b"), ("Extensions", r"\bextensions?\b"), ("Models", r"\bmodels?\b"),
                ("Agents", r"\bagents?\b"))
_VERSION_RE = re.compile(r"\bv?(\d+\.\d+(?:\.\d+)?(?:-[0-9A-Za-z.]+)?)\b", re.I)


# ----------------------------------------------------------------------------------------------- classification

def norm_version(v):
    if not v:
        return None
    v = str(v).strip().lower()
    return v[1:] if v[:1] == "v" and v[1:2].isdigit() else v or None


def base_version(v):
    """Version without a prerelease suffix (1.2.0-rc1 -> 1.2.0)."""
    return v.split("-", 1)[0] if v else None


def classify(entry, label_map=None):
    """Return (primary, products, related_items, reason). Falls back to `unclassified`; never guesses a product.
    `label_map` is a reviewed {source label (lower case): division} table. Unmapped labels never change a record's labels."""
    label_map = {k.lower(): v for k, v in (label_map or {}).items()}
    found, reason = [], None
    if entry.product in DIVISIONS:
        found.append(entry.product)
        reason = "DECLARED"
    unmapped = False
    for lab in entry.labels:
        div = label_map.get(lab.lower())
        if div in DIVISIONS:
            found.append(div)
            reason = reason or "LABEL_MAP"
        else:
            unmapped = True
    hay = (entry.title + " " + " ".join(entry.labels)).lower()
    for div, pat in _PRODUCT_TOKENS:
        if re.search(pat, hay):
            found.append(div)
            reason = reason or "PRODUCT_TOKEN"
    products = tuple(dict.fromkeys(found))
    items = tuple(name for name, pat in _ITEM_TOKENS if re.search(pat, hay))
    if not products:
        return UNCLASSIFIED, (), items, "UNMAPPED_LABEL" if unmapped else "NO_PRODUCT_EVIDENCE"
    return products[0], products, items, reason


def prepare(entry, label_map=None):
    """Classified copy of an entry; the version is read from the title only when the source did not state one."""
    primary, products, items, reason = classify(entry, label_map)
    version = norm_version(entry.version)
    if version is None:
        m = _VERSION_RE.search(entry.title)
        version = norm_version(m.group(1)) if m else None
    return entry.with_(product=primary, products=products, related_items=items, class_reason=reason, version=version)


# ----------------------------------------------------------------------------------------------------- entry key

def _url_id(e):
    return canonical_key(e.url) + ("#" + e.anchor if e.anchor else "")


def _entry_level_url(e):
    """True when the URL (plus anchor) identifies this entry. A shared page without an anchor does not."""
    return bool(e.anchor) or e.url_scope == "entry"


def entry_key(e):
    """Tagged key from the strongest available signal: guid, url(+anchor), ver, slug."""
    if e.guid:
        return "guid:%s:%s" % (e.source_id, e.guid)
    if _entry_level_url(e):
        return "url:" + _url_id(e)
    if e.version:
        return "ver:%s:%s" % (e.product, norm_version(e.version))
    return "slug:%s:%s:%s" % (e.product, e.date or "undated", e.title_slug)


_KEY_RANK = {"guid": 0, "url": 1, "ver": 2, "slug": 3}
_ANCHOR_RANK = {"url": 0, "guid": 1, "ver": 2, "slug": 3}


def identity_keys(e):
    """All identity keys of one entry (not only the strongest): url (entry level only), guid, ver, slug. GUID, version and
    slug keys are source qualified, so equal keys in two records imply a SAME or REVIEW relation, never an unrelated one.
    The URL key is first in anchor rank because it is shared by RSS, Atom and HTML copies of one entry."""
    keys = []
    if _entry_level_url(e):
        keys.append("url:" + _url_id(e))
    if e.guid:
        keys.append("guid:%s:%s" % (e.source_id, e.guid))
    if e.version:
        keys.append("ver:%s:%s:%s" % (e.source_id, e.product, norm_version(e.version)))
    keys.append("slug:%s:%s:%s:%s" % (e.source_id, e.product, e.date or "undated", e.title_slug))
    return keys


def anchor_key(members):
    """The anchor of a member set: lowest (rank, value) over all identity keys of all members. Order independent."""
    return min((k for m in members for k in identity_keys(m)), key=lambda k: (_ANCHOR_RANK[k.split(":", 1)[0]], k))


def record_id_for(product, anchor):
    return "kiro-%s-%s" % (slug(product), sha256_text(anchor)[:12])


def order_key(e):
    """Canonical observation order from source facts only (plus content to order otherwise identical observations)."""
    return (e.source_id, e.kind, e.date or "", e.url, e.guid or "", e.anchor or "", e.title_slug, e.version or "",
            e.url_scope, e.ref, e.content_sha256)


def canonical_key_collisions(entries):
    """Entries that share one canonical key (page level) but have different entry keys. Informational: they are never merged."""
    groups = {}
    for e in entries:
        groups.setdefault(canonical_key(e.url), set()).add(entry_key(e))
    return {ck: sorted(keys) for ck, keys in sorted(groups.items()) if len(keys) > 1}


# --------------------------------------------------------------------------------------------------- decision

@dataclass(frozen=True)
class Verdict:
    outcome: str
    reason: str
    flags: tuple = ()
    aliases: tuple = ()
    signals: tuple = ()


def _tokens(e):
    return set(t for t in e.title_slug.split("-") if t)


def _jaccard(a, b):
    ta, tb = _tokens(a), _tokens(b)
    return len(ta & tb) / len(ta | tb) if ta | tb else 0.0


def _v(outcome, reason, *signals, flags=(), aliases=()):
    return Verdict(outcome, reason, tuple(flags), tuple(aliases), tuple(signals))


def decide(a, b):
    """Pairwise outcome per the decision table. Entries must be prepared (classified)."""
    same_src = a.source_id == b.source_id
    known = a.product != UNCLASSIFIED and b.product != UNCLASSIFIED
    compat = known and bool(set(a.products or (a.product,)) & set(b.products or (b.product,)))
    va, vb = a.version, b.version
    same_url = _entry_level_url(a) and _entry_level_url(b) and _url_id(a) == _url_id(b)
    same_ver = bool(va and vb and va == vb)
    edited = (FLAG_CONTENT_UPDATE,) if a.content_sha256 != b.content_sha256 else ()

    if a.guid and b.guid:
        if same_src and a.guid == b.guid:
            if canonical_key(a.url) == canonical_key(b.url):
                return _v(SAME, "GUID_AND_URL", "S1", "S2", flags=edited)
            if a.title_slug == b.title_slug and a.date and a.date == b.date:
                return _v(SAME, "GUID_URL_CHANGED", "S1", flags=(FLAG_URL_CHANGED,) + edited,
                          aliases=(a.url, b.url) if a.url != b.url else ())
            return _v(REVIEW, "URL_CHANGED_MISMATCH", "S1")
        if same_src:
            if same_url:
                return _v(REVIEW, "URL_REUSE", "S1", "S2")
            if compat and same_ver:
                return _v(REVIEW, "CONFLICT", "S1", "S5")
            if compat and va and vb and base_version(va) == base_version(vb):
                return _v(RELATED, "PRERELEASE_OF", "S5")
            if compat and bool(va) != bool(vb) and a.title_slug == b.title_slug:
                return _v(RELATED, "VERSION_ADDED", "S4")
            return _v(DIFFERENT, "GUID_DIFFERS", "S1")
        if a.guid == b.guid:  # a GUID is unique only within one source
            conflict = bool(va and vb and va != vb) or (known and not compat)
            if (same_url or (compat and same_ver)) and compat and not conflict:
                return _v(SAME, "GUID_CORROBORATED", "S1", "S2" if same_url else "S5", flags=edited)
            return _v(REVIEW, "GUID_CROSS_SOURCE_COLLISION", "S1")

    if same_url:
        if known and not compat:
            return _v(REVIEW, "CONFLICT", "S2", "S5")
        if va and vb and va != vb:
            return _v(REVIEW, "URL_REUSE", "S2", "S5")
        if a.title_slug == b.title_slug and (not a.date or not b.date or a.date == b.date):
            return _v(SAME, "URL_SAME_ENTRY", "S2", flags=edited)
        return _v(REVIEW, "URL_REUSE", "S2")

    if known and not compat:
        return _v(DIFFERENT, "PRODUCT_DIFFERS", "S5")
    if va and vb:
        if va != vb:
            if compat and base_version(va) == base_version(vb):
                return _v(RELATED, "PRERELEASE_OF", "S5")
            return _v(DIFFERENT, "VERSION_DIFFERS", "S5")
        if not known:
            return _v(REVIEW, "CONFLICT", "S5")  # same version but the product is not known on both sides
        if same_src:
            return _v(REVIEW, "CONFLICT", "S5")
        return _v(RELATED, "SAME_PRODUCT_VERSION", "S5")
    if (va or vb) and compat and a.title_slug == b.title_slug:
        return _v(RELATED, "VERSION_ADDED", "S4")

    same_date = bool(a.date and a.date == b.date)
    same_slug = a.title_slug == b.title_slug
    if same_slug and (same_date or not (a.date and b.date)):
        if known and same_src and same_date and not (va or vb):
            return _v(SAME, "SLUG_SAME_SOURCE", "S4", flags=(FLAG_SLUG_REVIEW,) + edited)
        return _v(REVIEW, "SLUG_COLLISION", "S4")
    if same_slug and a.date and b.date:
        return _v(RELATED if compat else DIFFERENT, "RECURRING_TITLE", "S4")
    if compat and same_date and _jaccard(a, b) >= RELATED_TITLE_JACCARD:
        return _v(RELATED, "DATE_AND_TITLE_SIMILAR", "S4")
    return _v(DIFFERENT, "NO_SHARED_IDENTITY", "S4")


# ----------------------------------------------------------------------------------------------- review queue

class ReviewError(Exception):
    pass


def pair_id(a, b):
    return sha256_text("|".join(sorted((a.ref, b.ref))))[:16]


class ReviewQueue:
    """Human review queue. Items are never resolved by code; only `decide` with a named reviewer closes one."""

    def __init__(self):
        self.items, self.decisions = {}, {}

    def add(self, a, b, verdict, proposed):
        pid = pair_id(a, b)
        self.items.setdefault(pid, {
            "pair_id": pid, "entry_keys": sorted((entry_key(a), entry_key(b))), "refs": sorted((a.ref, b.ref)),
            "signals": list(verdict.signals), "reason": verdict.reason if verdict.reason in REVIEW_REASONS else "CONFLICT",
            "detail": verdict.reason, "proposed": proposed, "aggregate_reason": None, "source_ids": sorted({a.source_id, b.source_id})})
        return pid

    def decide(self, pid, outcome, reviewer, reason, at):
        if pid not in self.items:
            raise ReviewError("UNKNOWN_PAIR")
        if outcome not in (SAME, DIFFERENT):
            raise ReviewError("OUTCOME_MUST_BE_SAME_OR_DIFFERENT")
        if not (isinstance(reviewer, str) and reviewer.strip() and isinstance(reason, str) and reason.strip() and at):
            raise ReviewError("REVIEWER_REASON_AND_TIME_REQUIRED")
        self.decisions[pid] = {"outcome": outcome, "reviewer": reviewer, "reason": reason, "at": at}

    def open_items(self):
        return [i for p, i in sorted(self.items.items()) if p not in self.decisions]

    def blocked_refs(self):
        return {r for i in self.open_items() for r in i["refs"]}


# ---------------------------------------------------------------------------------------------------- records

@dataclass
class Record:
    record_id: str
    entry_key: str
    keys: tuple
    members: list = field(repr=False)
    aliases: tuple = ()
    flags: tuple = ()
    status: str = "ACTIVE"
    product: str = UNCLASSIFIED
    products: tuple = ()
    related_items: tuple = ()
    content_sha256: str = ""
    metadata_only: bool = False
    anchor: str = ""  # identity key the id digest is computed from (see anchor_key)

    @property
    def refs(self):
        return {m.ref for m in self.members}

    @property
    def source_refs(self):
        return sorted({(m.source_id, m.kind, m.url) for m in self.members})


@dataclass
class Resolution:
    records: list
    links: list
    queue: ReviewQueue
    collisions: dict

    def publishable(self, record):
        return record.status == "ACTIVE" and not (record.refs & self.queue.blocked_refs())

    def by_key(self, key):
        return next(r for r in self.records if key in r.keys)


def _make_record(members, aliases, flags):
    members = sorted(members, key=order_key)  # every derived field below is independent of input order
    keys = sorted({entry_key(m) for m in members}, key=lambda k: (_KEY_RANK[k.split(":", 1)[0]], k))
    primary = keys[0]
    # The id comes from the anchor (url first), so it does not change when a GUID entry of the same URL joins
    anchor = anchor_key(members)
    body = next((m for m in members if m.has_body), members[0])
    products = tuple(dict.fromkeys(p for m in members for p in (m.products or ())))
    prod = members[0].product if all(m.product == members[0].product for m in members) else (products[0] if products else UNCLASSIFIED)
    rid = record_id_for(prod, anchor)
    return Record(rid, primary, tuple(keys), list(members), tuple(sorted(set(aliases))), tuple(sorted(set(flags))), "ACTIVE",
                  prod, products, tuple(dict.fromkeys(i for m in members for i in m.related_items)),
                  body.content_sha256, all(m.kind == "github" and not m.has_body for m in members), anchor)


def _disambiguate(records):
    """Records that share an id (same anchor: a review relation) get a digest of their own member refs, never an ordinal.
    Identical refs (indistinguishable identity material) also use the member content. Anything else is refused."""
    by_id = {}
    for rec in records:
        by_id.setdefault(rec.record_id, []).append(rec)
    for rid, group in by_id.items():
        if len(group) < 2:
            continue
        for rec in group:
            rec.record_id = "%s-%s" % (rid, sha256_text(canonical_json(sorted(rec.refs)))[:6])
        if len({r.record_id for r in group}) < len(group):
            for rec in group:
                mat = [sorted(rec.refs), sorted(m.content_sha256 for m in rec.members)]
                rec.record_id = "%s-%s" % (rid, sha256_text(canonical_json(mat))[:6])
        if len({r.record_id for r in group}) < len(group):
            raise ValueError("RECORD_ID_UNRESOLVABLE: %s" % rid)
    if len({r.record_id for r in records}) < len(records):
        raise ValueError("RECORD_ID_UNRESOLVABLE")


def resolve(entries, queue=None):
    """Group prepared entries into records. Merges only SAME verdicts with no conflict inside the group.
    The entries are put into `order_key` order first, so the result does not depend on input order."""
    queue = queue or ReviewQueue()
    entries = sorted(entries, key=order_key)
    n = len(entries)
    parent = list(range(n))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    verdicts, same_edges, related, reviewed = {}, [], [], set()
    for i, j in combinations(range(n), 2):
        v = decide(entries[i], entries[j])
        pid = pair_id(entries[i], entries[j])
        d = queue.decisions.get(pid)
        if v.outcome == REVIEW:
            queue.add(entries[i], entries[j], v, "NONE")
            d = queue.decisions.get(pid)
            if d and d["outcome"] == SAME:
                v = _v(SAME, "REVIEWED_SAME", *v.signals, flags=("REVIEWED",))
                reviewed.add((i, j))
            elif d:
                v = _v(DIFFERENT, "REVIEWED_DIFFERENT", *v.signals)
        elif v.outcome == SAME and (FLAG_SLUG_REVIEW in v.flags or d):
            if d:  # reviewed (slug collision, or a SAME edge that was queued as a CONFLICT inside a group)
                v = v if d["outcome"] == SAME else _v(DIFFERENT, "REVIEWED_DIFFERENT", *v.signals)
                if d["outcome"] == SAME:
                    reviewed.add((i, j))
            else:
                queue.add(entries[i], entries[j], _v(REVIEW, "SLUG_COLLISION", *v.signals), SAME)
        verdicts[(i, j)] = v
        if v.outcome == SAME:
            same_edges.append((i, j))
        elif v.outcome == RELATED:
            related.append((i, j, v.reason))
    for i, j in same_edges:
        parent[find(i)] = find(j)
    groups = {}
    for i in range(n):
        groups.setdefault(find(i), []).append(i)
    final = []
    for idx in groups.values():
        bad = [(i, j) for i, j in combinations(idx, 2) if verdicts[(i, j)].outcome in (REVIEW, DIFFERENT)]
        if bad:
            # Two signals disagree inside one group: ask a human and merge nothing automatically. Precedence: an edge
            # a reviewer decided SAME is honored (those members stay together) unless the disagreement is inside that
            # reviewed component, in which case it is split too.
            for i, j in same_edges:
                if i in idx and j in idx and (i, j) not in reviewed:
                    queue.add(entries[i], entries[j], _v(REVIEW, "CONFLICT", *verdicts[(i, j)].signals), SAME)
            sub = {i: i for i in idx}

            def sfind(x):
                while sub[x] != x:
                    x = sub[x]
                return x
            for i, j in reviewed:
                if i in sub and j in sub:
                    sub[sfind(i)] = sfind(j)
            comps = {}
            for i in idx:
                comps.setdefault(sfind(i), []).append(i)
            for comp in comps.values():
                if any(verdicts[(i, j)].outcome in (REVIEW, DIFFERENT) for i, j in combinations(comp, 2)):
                    final += [[i] for i in comp]
                else:
                    final.append(comp)
        else:
            final.append(idx)
    index_rec, records = {}, []
    for idx in final:
        mem = [entries[i] for i in idx]
        al, fl = [], []
        for i, j in combinations(idx, 2):
            al += list(verdicts[(i, j)].aliases)
            fl += list(verdicts[(i, j)].flags)
        al += [m.url for m in mem if len({canonical_key(x.url) for x in mem}) > 1]
        rec = _make_record(mem, al, fl)
        records.append(rec)
        for i in idx:
            index_rec[i] = rec
    _disambiguate(records)  # distinct records must never share an id
    links = sorted({tuple(sorted((index_rec[i].record_id, index_rec[j].record_id))) + (r,) for i, j, r in related
                    if index_rec[i] is not index_rec[j]})
    reuse = [i for i in queue.items.values() if i["detail"] == "URL_REUSE"]
    if len(reuse) >= 2 and len({s for i in reuse for s in i["source_ids"]}) == 1:
        for i in reuse:
            i["aggregate_reason"] = AGGREGATE_GUID_REGENERATION
    return Resolution(sorted(records, key=lambda r: r.record_id), links, queue, canonical_key_collisions(entries))


def mark_source_removed(records, source_id, present_keys):
    """Records only from `source_id` whose keys are all absent from the latest snapshot become SOURCE_REMOVED. Nothing is deleted."""
    present = set(present_keys)
    for r in records:
        if r.status == "ACTIVE" and {m.source_id for m in r.members} == {source_id} and not present & set(r.keys):
            r.status = "SOURCE_REMOVED"
    return records
