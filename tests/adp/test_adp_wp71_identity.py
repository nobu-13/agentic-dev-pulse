"""WP7.1-A record id stability: order independent stateless ids (kiro_dedupe) and the persistent identity map
(kiro_identity). Synthetic data only, no network, all map files under pytest temp dirs named kiro-*."""
import copy
import itertools
import json
import os
import random
import socket

import pytest
from adp import kiro_dedupe as D
from adp import kiro_division as KD
from adp import kiro_identity as KI
from adp.kiro_feed import Entry
from adp.util import REPO_ROOT, canonical_json, sha256_text

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "fixtures", "kiro_synthetic", "identity", "corpus.json"), encoding="utf-8") as _f:
    CORPUS = json.load(_f)["entries"]
with open(os.path.join(HERE, "fixtures", "kiro_synthetic", "dedupe_cases.json"), encoding="utf-8") as _f:
    CASES = json.load(_f)["cases"]
AT1, AT2, AT3 = "2026-05-01T00:00:00Z", "2026-05-02T00:00:00Z", "2026-05-03T00:00:00Z"


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def boom(*a, **k):
        raise AssertionError("network access attempted")
    monkeypatch.setattr(socket, "socket", boom)
    monkeypatch.setattr(socket, "getaddrinfo", boom)


def mk(raw):
    raw = {k: v for k, v in raw.items() if k != "name"}
    raw["labels"] = tuple(raw.get("labels", ()))
    return D.prepare(Entry(**raw))


ALL = {c["name"]: mk(c) for c in CORPUS}


def corpus(*names):
    return [ALL[n] for n in (names or [c["name"] for c in CORPUS])]


def snapshot(res):
    recs = [(r.record_id, r.entry_key, r.keys, r.anchor, r.aliases, r.flags, r.product, r.products, r.related_items,
             r.content_sha256, r.metadata_only, tuple(sorted(r.refs)), res.publishable(r)) for r in res.records]
    return recs, res.links, res.queue.open_items(), res.collisions


def ids_by_ref(records):
    return {m.ref: r.record_id for r in records for m in r.members}


def run(entries, m=None, at=AT1, run_id="run-1", queue=None):
    res, recs, new_map, report = KI.resolve_and_assign(entries, m, queue, run_id=run_id, at=at)
    return res, recs, new_map, report


def run_batches(batches, at=AT1):
    """Sequential runs sharing one map, like a backfill. Returns the final id of every observation."""
    m, final = None, {}
    for n, b in enumerate(batches):
        _, recs, m, _ = run(b, m, at=at, run_id="batch-%d" % n)
        final.update(ids_by_ref(recs))
    return final, m


# ---------------------------------------------------------------------------------------- stateless id format

def test_stateless_id_is_a_digest_of_the_anchor_identity_key():
    (r,) = D.resolve([ALL["alpha_rss"], ALL["alpha_atom"], ALL["alpha_html"]]).records
    assert r.anchor == "url:https://docs.example/c/alpha"
    assert r.record_id == "kiro-ide-" + sha256_text(r.anchor)[:12]
    assert D.identity_keys(ALL["crew_notes"]) == ["url:https://docs.example/c/crew-1-0-0", "guid:syn-feed:g-3",
                                                  "ver:syn-feed:crew:1.0.0", "slug:syn-feed:crew:2026-04-07:crew-1.0.0-notes"]
    (s,) = D.resolve([ALL["model_refresh_1"]]).records
    assert s.anchor == "slug:syn-page:ide:2026-04-05:model-refresh"


# ------------------------------------------------------------------------------------------ input order

def test_all_permutations_of_a_small_set_give_identical_results():
    base = corpus("alpha_rss", "alpha_atom", "beta_rss", "gamma_anchor", "model_refresh_1")
    want = snapshot(D.resolve(base))
    for perm in itertools.permutations(base):
        assert snapshot(D.resolve(list(perm))) == want
    ids = [r[0] for r in want[0]]
    assert len(ids) == 4 and len(set(ids)) == 4


@pytest.mark.parametrize("case", CASES, ids=[c["id"] for c in CASES])
def test_shuffles_of_every_dedupe_fixture_case_give_identical_results(case):
    es = [mk(e) for e in case["entries"]]
    want = snapshot(D.resolve(es))
    for seed in range(12):
        s = list(es)
        random.Random(seed).shuffle(s)
        assert snapshot(D.resolve(s)) == want, seed
        assert [r.record_id for r in KI.resolve_and_assign(s, run_id="shuffle", at=AT1)[1]] == [r[0] for r in want[0]]


def test_shuffles_of_the_whole_dedupe_fixture_and_corpus_together():
    es = [mk(e) for c in CASES for e in c["entries"]] + corpus()
    want = snapshot(D.resolve(es))
    assert len(want[0]) == len({r[0] for r in want[0]})  # never a shared id
    for seed in range(6):
        s = list(es)
        random.Random(seed).shuffle(s)
        assert snapshot(D.resolve(s)) == want


def test_before_fix_the_first_observation_decided_the_id_now_it_does_not():
    """Before WP7.1-A the id was sha256(entry_key(members[0])): RSS first gave guid:syn-feed:g-1, Atom first gave
    guid:syn-blog:..., so the same record had two possible ids. Now both orders give the anchor id."""
    a = D.resolve([ALL["alpha_rss"], ALL["alpha_atom"]]).records[0].record_id
    b = D.resolve([ALL["alpha_atom"], ALL["alpha_rss"]]).records[0].record_id
    old_rss_first = "kiro-ide-" + sha256_text(D.entry_key(ALL["alpha_rss"]))[:12]
    old_atom_first = "kiro-ide-" + sha256_text(D.entry_key(ALL["alpha_atom"]))[:12]
    assert old_rss_first != old_atom_first  # the old behaviour was order dependent
    assert a == b == "kiro-ide-" + sha256_text("url:https://docs.example/c/alpha")[:12]


# ------------------------------------------------------------------------------- presence of other records

def test_adding_a_new_record_keeps_every_existing_id():
    before = ids_by_ref(D.resolve(corpus()).records)
    new = mk({"source_id": "syn-feed", "kind": "rss", "title": "Zeta arrives", "url": "https://docs.example/c/zeta",
              "date": "2026-04-09", "guid": "g-9", "product": "ide"})
    after = ids_by_ref(D.resolve(corpus() + [new]).records)
    assert {k: after[k] for k in before} == before and after[new.ref] not in before.values()
    _, _, m1, _ = run(corpus())
    _, recs2, _, rep = run(corpus() + [new], m1, at=AT2, run_id="run-2")
    assert {k: v for k, v in ids_by_ref(recs2).items() if k in before} == before
    assert [r["decision"] for r in rep["records"] if r["record_id"] == after[new.ref]] == ["NEW"]


def test_deleting_an_unrelated_record_keeps_every_other_id():
    before = ids_by_ref(D.resolve(corpus()).records)
    for gone in ("epsilon_web", "beta_rss", "crew_tag", "delta_anchor"):
        rest = [e for e in corpus() if e is not ALL[gone]]
        after = ids_by_ref(D.resolve(rest).records)
        assert after == {k: v for k, v in before.items() if k != ALL[gone].ref}, gone


def test_same_readable_slug_records_differ_and_stay_stable_when_either_is_removed_or_order_flips():
    a, b = ALL["model_refresh_1"], ALL["model_refresh_2"]
    both = D.resolve([a, b])
    assert len(both.records) == 2 and [l[2] for l in both.links] == ["RECURRING_TITLE"]
    ia, ib = ids_by_ref(both.records)[a.ref], ids_by_ref(both.records)[b.ref]
    assert ia != ib and ia.startswith("kiro-ide-") and ib.startswith("kiro-ide-")
    assert D.resolve([b, a]).records[0].record_id in (ia, ib) and ids_by_ref(D.resolve([b, a]).records) == {a.ref: ia, b.ref: ib}
    assert D.resolve([a]).records[0].record_id == ia and D.resolve([b]).records[0].record_id == ib


def test_canonical_key_collision_anchored_entries_have_independent_ids():
    g, d = ALL["gamma_anchor"], ALL["delta_anchor"]
    both = D.resolve([g, d])
    assert D.canonical_key_collisions([g, d]) == {"https://docs.example/c": ["url:https://docs.example/c#b-1", "url:https://docs.example/c#b-2"]}
    ids = ids_by_ref(both.records)
    assert ids[g.ref] != ids[d.ref]
    assert ids_by_ref(D.resolve([d, g]).records) == ids
    assert D.resolve([g]).records[0].record_id == ids[g.ref] and D.resolve([d]).records[0].record_id == ids[d.ref]


def url_reuse_pair():
    a = mk({"source_id": "syn-feed", "kind": "rss", "title": "Item one", "url": "https://docs.example/c/item-1",
            "date": "2026-04-11", "guid": "old-1", "product": "ide", "text": "t"})
    b = mk({"source_id": "syn-feed", "kind": "rss", "title": "Item one", "url": "https://docs.example/c/item-1",
            "date": "2026-04-11", "guid": "new-1", "product": "ide", "text": "t"})
    return a, b


def test_shared_anchor_collision_uses_a_digest_suffix_never_an_ordinal():
    a, b = url_reuse_pair()
    res = D.resolve([a, b])
    base = "kiro-ide-" + sha256_text("url:https://docs.example/c/item-1")[:12]
    want = {a.ref: base + "-" + sha256_text(canonical_json([a.ref]))[:6], b.ref: base + "-" + sha256_text(canonical_json([b.ref]))[:6]}
    assert ids_by_ref(res.records) == want and ids_by_ref(D.resolve([b, a]).records) == want
    assert {i["reason"] for i in res.queue.open_items()} == {"URL_REUSE"}


def test_with_the_map_a_collided_record_keeps_its_id_when_the_partner_disappears():
    a, b = url_reuse_pair()
    res1, recs1, m1, rep1 = run([a, b])
    ids1 = ids_by_ref(recs1)
    assert all(r["status"] == "PROVISIONAL" for r in rep1["records"])  # in an open review
    for keep in (a, b):
        _, recs2, m2, _ = run([keep], m1, at=AT2, run_id="run-2", queue=res1.queue)
        assert ids_by_ref(recs2) == {keep.ref: ids1[keep.ref]}
    stateless_alone = D.resolve([a]).records[0].record_id
    assert stateless_alone != ids1[a.ref]  # documents why the map is needed for this case


# ------------------------------------------------------------------------------------- GUID and URL changes

def test_guid_change_of_a_confirmed_corroborated_record_keeps_the_id():
    rss, html = ALL["alpha_rss"], ALL["alpha_html"]
    _, recs1, m1, _ = run([rss, html])
    (rid,) = [r.record_id for r in recs1]
    rss2 = rss.with_(guid="g-1-regenerated")
    _, recs2, m2, rep2 = run([rss2, html], m1, at=AT2, run_id="run-2")
    assert [r.record_id for r in recs2] == [rid] and rep2["records"][0]["decision"] == "REUSED"
    assert rep2["records"][0]["status"] == "CONFIRMED" and KI.lookup(m2, "guid:syn-feed:g-1-regenerated") == rid
    assert KI.lookup(m2, "guid:syn-feed:g-1") == rid  # the old alias is kept
    hist = m2["records"][rid]["history"]
    assert [h["event"] for h in hist] == ["CREATED", "OBSERVED"] and hist[1]["aliases"] == ["guid:syn-feed:g-1-regenerated"]
    assert hist[1]["refs"] == [rss2.ref] and m2["records"][rid]["aliases"]["guid:syn-feed:g-1-regenerated"] == AT2


def test_uncorroborated_guid_change_is_ambiguous_until_a_human_decides():
    a, b = url_reuse_pair()
    _, recs1, m1, _ = run([a])
    (old_id,) = [r.record_id for r in recs1]
    res2, recs2, m2, rep2 = run([b], m1, at=AT2, run_id="run-2")
    (r2,) = recs2
    assert r2.record_id != old_id and "ID_PROVISIONAL" in r2.flags and not res2.publishable(r2)
    row = rep2["records"][0]
    assert row["status"] == "PROVISIONAL" and row["ambiguous_ids"] == [old_id] and "AMBIGUOUS_MAP_MATCH" in row["reasons"]
    assert m2["records"][r2.record_id]["status"] == "PROVISIONAL" and m2["records"][r2.record_id]["aliases"] == {}
    (item,) = res2.queue.open_items()
    assert item["reason"] == "URL_REUSE" and item["pair_id"] in rep2["review_pairs"]
    # an identical re-run keeps the provisional id and changes nothing
    res3, recs3, m3, _ = run([b], m2, at=AT3, run_id="run-3", queue=res2.queue)
    assert [r.record_id for r in recs3] == [r2.record_id] and KI.dumps(m3) == KI.dumps(m2)
    # a human decides SAME: the known id is reused and the provisional id is retired
    res3.queue.decide(item["pair_id"], D.SAME, "reviewer-1", "guid regenerated", AT3)
    res4, recs4, m4, rep4 = run([b], m3, at=AT3, run_id="run-4", queue=res3.queue)
    assert [r.record_id for r in recs4] == [old_id] and res4.publishable(recs4[0])
    assert m4["records"][r2.record_id]["status"] == "RETIRED" and m4["records"][r2.record_id]["merged_into"] == old_id
    assert b.ref in m4["records"][old_id]["observations"] and KI.check_transition(m3, m4) == []


def test_url_change_of_a_confirmed_record_keeps_the_id():
    old = ALL["beta_rss"]
    new = old.with_(url="https://docs.example/c/beta-renamed")
    assert D.decide(old, new).reason == "GUID_URL_CHANGED"
    assert D.resolve([old]).records[0].record_id != D.resolve([new]).records[0].record_id  # stateless ids differ
    _, recs1, m1, _ = run([old])
    _, recs2, m2, rep2 = run([new], m1, at=AT2, run_id="run-2")
    assert recs2[0].record_id == recs1[0].record_id and rep2["records"][0]["decision"] == "REUSED"
    assert KI.lookup(m2, "url:https://docs.example/c/beta-renamed") == recs1[0].record_id
    assert rep2["id_changes"] == {D.resolve([new]).records[0].record_id: recs1[0].record_id}


def test_record_without_version_keeps_its_id_across_body_edits_and_runs():
    e = ALL["model_refresh_1"]
    assert e.version is None and D.entry_key(e).startswith("slug:")
    _, recs1, m1, _ = run([e])
    edited = mk(dict(next(c for c in CORPUS if c["name"] == "model_refresh_1"), text="Refresh one, corrected"))
    assert edited.ref == e.ref and edited.content_sha256 != e.content_sha256
    _, recs2, m2, _ = run([edited], m1, at=AT2, run_id="run-2")
    assert recs2[0].record_id == recs1[0].record_id and recs2[0].content_sha256 == edited.content_sha256
    assert KI.dumps(m2) == KI.dumps(m1)  # identity material unchanged: nothing new in the map


def test_rss_vs_atom_duplicate_one_record_same_id_in_any_run_order():
    rss, atom = ALL["alpha_rss"], ALL["alpha_atom"]
    (one,) = D.resolve([rss, atom]).records
    assert len(one.source_refs) == 2
    for batches in ([[rss], [atom]], [[atom], [rss]], [[rss, atom]]):
        final, _ = run_batches(batches)
        assert set(final.values()) == {one.record_id}, batches


# --------------------------------------------------------------------------------------- batches and backfill

def test_backfill_oldest_first_and_newest_first_give_the_same_ids_as_one_batch():
    one = ids_by_ref(run(corpus())[1])
    by_date = sorted(corpus(), key=lambda e: (e.date, e.ref))
    old_first = [by_date[i:i + 3] for i in range(0, len(by_date), 3)]
    new_first = [list(reversed(b)) for b in reversed(old_first)]
    assert run_batches(old_first)[0] == one
    assert run_batches(new_first)[0] == one


@pytest.mark.parametrize("seed", range(6))
def test_split_into_batches_gives_the_same_ids_as_one_batch(seed):
    one = ids_by_ref(run(corpus())[1])
    es = corpus()
    random.Random(seed).shuffle(es)
    cut = sorted(random.Random(seed + 100).sample(range(1, len(es)), 2))
    batches = [es[:cut[0]], es[cut[0]:cut[1]], es[cut[1]:]]
    final, m = run_batches(batches)
    assert final == one
    assert KI.validate_map(m) == []


def test_residual_url_change_split_across_batches_keeps_the_first_seen_id():
    """Known limit (reported): two observations of one record that share no anchor key (same GUID, URL changed) give
    the one-batch id only when the batch holding the anchor URL comes first. Otherwise the first seen id is kept and
    stays stable in every later run; it is never reassigned."""
    d4 = next(c for c in CASES if c["id"] == "D4")
    old, new = [mk(e) for e in d4["entries"]]
    (one,) = D.resolve([old, new]).records
    a, _ = run_batches([[old], [new]])
    b, mb = run_batches([[new], [old]])
    assert set(a.values()) == {D.resolve([old]).records[0].record_id}
    assert set(b.values()) == {D.resolve([new]).records[0].record_id}
    assert one.record_id in (set(a.values()) | set(b.values()))
    _, again, _, _ = run([old, new], mb, at=AT2, run_id="again")
    assert set(ids_by_ref(again).values()) == set(b.values())


@pytest.mark.parametrize("old_first", [True, False])
def test_residual_guid_regeneration_split_across_batches_confirms_only_the_first_seen_observation(old_first):
    """Known limit (XR-2 v1 Minor 7, module docstring): GUID regeneration with unchanged URLs (D16). In one batch every
    observation is in an open URL_REUSE review: suffixed PROVISIONAL ids. One observation per batch: the first seen one is
    CONFIRMED under its unsuffixed stateless id, the later one gets a suffixed PROVISIONAL id, an open review pair and is not
    publishable. Nothing ambiguous is confirmed or linked automatically."""
    d16 = next(c for c in CASES if c["id"] == "D16")
    es = [mk(e) for e in d16["entries"]]
    old, new = es[:3], es[3:]
    stateless = {e.ref: D.resolve([e]).records[0].record_id for e in es}
    res1, recs1, m1, rep1 = run(es)
    one = ids_by_ref(recs1)
    assert all(one[e.ref] != stateless[e.ref] and one[e.ref].startswith(stateless[e.ref] + "-") for e in es)
    assert all(r["status"] == "PROVISIONAL" for r in rep1["records"]) and not any(res1.publishable(r) for r in recs1)
    first, later = (old, new) if old_first else (new, old)
    m, final = None, {}
    for n, e in enumerate(first + later):
        res, recs, m, rep = run([e], m, run_id="batch-%d" % n)
        (rec,), (row,) = recs, rep["records"]
        final[e.ref] = rec.record_id
        if e in first:
            assert rec.record_id == stateless[e.ref] and row["status"] == "CONFIRMED" and res.publishable(rec)
        else:
            partner = first[later.index(e)]
            assert rec.record_id == one[e.ref] and rec.record_id != final[partner.ref]
            assert row["status"] == "PROVISIONAL" and "ID_PROVISIONAL" in rec.flags and not res.publishable(rec)
            assert row["ambiguous_ids"] == [final[partner.ref]] and "AMBIGUOUS_MAP_MATCH" in row["reasons"]
            (item,) = res.queue.open_items()
            assert item["reason"] == "URL_REUSE" and item["pair_id"] in rep["review_pairs"]
            assert m["records"][rec.record_id]["status"] == "PROVISIONAL" and m["records"][rec.record_id]["aliases"] == {}
    assert {final[e.ref] for e in first} == {stateless[e.ref] for e in first}  # differs from the one-batch ids (the limit)
    assert all(final[e.ref] != one[e.ref] for e in first) and all(final[e.ref] == one[e.ref] for e in later)
    assert len(set(final.values())) == 6  # never merged
    assert sorted(r for r, x in m["records"].items() if x["status"] == "CONFIRMED") == sorted(final[e.ref] for e in first)
    # a human SAME decision on the pair links the later observation and retires its provisional id
    e = later[0]
    res, recs, m2, _ = run([e], m, at=AT2, run_id="again")
    (item,) = res.queue.open_items()
    res.queue.decide(item["pair_id"], D.SAME, "reviewer-1", "guid regenerated", AT2)
    res3, recs3, m3, _ = run([e], m2, at=AT3, run_id="decided", queue=res.queue)
    assert [r.record_id for r in recs3] == [final[first[0].ref]] and res3.publishable(recs3[0])
    assert m3["records"][final[e.ref]]["status"] == "RETIRED" and KI.check_transition(m2, m3) == []


def test_identical_rerun_is_byte_identical(tmp_path):
    root = tmp_path / "kiro-identity"
    path = str(root / KI.MAP_FILE)
    _, recs1, m1, rep1 = run(corpus())
    KI.save_map(path, m1)
    with open(path, "rb") as f:
        bytes1 = f.read()
    loaded = KI.load_map(path)
    _, recs2, m2, rep2 = run(list(reversed(corpus())), loaded, at=AT2, run_id="run-2")
    assert [r.record_id for r in recs2] == [r.record_id for r in recs1]
    assert KI.dumps(m2) == KI.dumps(m1) == bytes1.decode("utf-8")
    KI.save_map(path, m2)
    with open(path, "rb") as f:
        assert f.read() == bytes1
    assert rep2["counts"]["new"] == 0 and rep2["counts"]["reused"] == rep1["counts"]["records"]
    assert sorted(os.listdir(root)) == [KI.MAP_FILE]  # atomic write leaves no temp file


def test_first_run_ids_equal_stateless_ids():
    res, recs, m, rep = run(corpus())
    assert [r.record_id for r in recs] == [r.record_id for r in res.records] and rep["id_changes"] == {}
    assert KI.validate_map(m) == [] and all(r["status"] == "CONFIRMED" for r in m["records"].values())
    assert rep["links"] == [list(l) for l in res.links]


# ----------------------------------------------------------------------------------------- ambiguous matches

def test_in_run_ambiguous_match_is_never_merged_or_confirmed():
    d14 = next(c for c in CASES if c["id"] == "D14")
    es = [mk(e) for e in d14["entries"]]
    res, recs, m, rep = run(es)
    assert len(recs) == 2 and all("ID_PROVISIONAL" in r.flags and not res.publishable(r) for r in recs)
    assert all(m["records"][r.record_id]["status"] == "PROVISIONAL" and m["records"][r.record_id]["aliases"] == {} for r in recs)
    assert m["aliases"] == {} and {x for r in rep["records"] for x in r["reasons"]} == {"IN_RUN_REVIEW"}
    # a later clean entry that is SAME as one side is not attached to that provisional id while the review is open
    res2, recs2, m2, _ = run(es, m, at=AT2, run_id="run-2", queue=res.queue)
    assert [r.record_id for r in recs2] == [r.record_id for r in recs] and KI.dumps(m2) == KI.dumps(m)


def test_corroborated_map_link_is_dropped_while_the_record_is_in_an_open_in_run_review():
    """XR-2 v1 Minor 6: a record linked to a known id only through a corroborated SAME match (not the same observation) does
    not take that id while it is in an open in-run review pair; it gets a fresh PROVISIONAL id."""
    rss, html = ALL["alpha_rss"], ALL["alpha_html"]
    _, recs1, m1, _ = run([html])
    (known,) = [r.record_id for r in recs1]
    rss2 = rss.with_(guid="g-1-regenerated")
    v = D.decide(rss2, html)
    assert v.outcome == D.SAME and D.FLAG_SLUG_REVIEW not in v.flags and rss2.ref != html.ref  # corroborated SAME, not exact
    _, alone, _, rep_alone = run([rss2], m1, at=AT2, run_id="control")  # control: without a review the link is used
    assert [r.record_id for r in alone] == [known] and rep_alone["records"][0]["decision"] == "REUSED"
    other = mk({"source_id": "syn-blog", "kind": "atom", "title": "Unrelated post", "url": "https://blog.example/other",
                "date": "2026-04-02", "guid": "g-1-regenerated", "product": "cli", "text": "b"})  # same GUID string: in-run review
    res, recs, m2, rep = run([rss2, other], m1, at=AT2, run_id="run-2")
    assert [i["reason"] for i in res.queue.open_items()] == ["GUID_CROSS_SOURCE_COLLISION"]
    rec = next(r for r in recs if rss2.ref in r.refs)
    row = next(r for r in rep["records"] if r["record_id"] == rec.record_id)
    assert rec.record_id != known and rec.record_id.startswith(D.resolve([rss2]).records[0].record_id)
    assert row["decision"] == "NEW" and row["status"] == "PROVISIONAL" and row["linked_ids"] == [known]
    assert row["reasons"] == ["IN_RUN_REVIEW"] and row["ambiguous_ids"] == []  # only the in-run review guard applies
    assert "ID_PROVISIONAL" in rec.flags and not res.publishable(rec)
    assert m2["records"][rec.record_id]["status"] == "PROVISIONAL" and rss2.ref not in m2["records"][known]["observations"]
    assert m2["records"][known] == m1["records"][known]


def test_ambiguous_map_match_with_a_slug_review_is_not_linked():
    a = ALL["model_refresh_1"]
    b = a.with_(text="other body", url="https://docs.example/c2")  # same slug, same date, same source: SLUG_SAME_SOURCE
    assert D.decide(a, b).flags[0] == D.FLAG_SLUG_REVIEW and a.ref != b.ref
    _, recs1, m1, _ = run([a])
    res2, recs2, m2, rep2 = run([b], m1, at=AT2, run_id="run-2")
    assert recs2[0].record_id != recs1[0].record_id and rep2["records"][0]["ambiguous_ids"] == [recs1[0].record_id]
    assert res2.queue.open_items()[0]["proposed"] == "SAME" and not res2.publishable(recs2[0])


# ------------------------------------------------------------------------------------------ conflicting maps

def confirmed_map():
    return run(corpus())[2]


def rehash(m):
    m["map_sha256"] = KI._digest(m)
    return m


def codes(errs):
    return {c for c, _ in errs}


def test_conflicting_map_states_are_refused_with_stable_codes(tmp_path):
    m = confirmed_map()
    ids = sorted(m["records"])
    a, b = ids[0], ids[1]
    alias = sorted(m["records"][a]["aliases"])[0]
    # one alias under two ids
    bad = copy.deepcopy(m)
    bad["records"][b]["aliases"][alias] = AT1
    assert "ALIAS_CONFLICT" in codes(KI.validate_map(rehash(bad)))
    # index points the alias at another id
    bad = copy.deepcopy(m)
    bad["aliases"][alias] = b
    assert codes(KI.validate_map(rehash(bad))) == {"INDEX_MISMATCH"}
    # one observation under two ids
    bad = copy.deepcopy(m)
    ref = sorted(m["records"][a]["observations"])[0]
    bad["records"][b]["observations"][ref] = m["records"][a]["observations"][ref]
    assert "OBSERVATION_CONFLICT" in codes(KI.validate_map(rehash(bad)))
    # tampered observation and hash
    bad = copy.deepcopy(m)
    bad["records"][a]["observations"][ref]["guid"] = "forged"
    assert "OBSERVATION_REF_MISMATCH" in codes(KI.validate_map(rehash(bad)))
    bad = copy.deepcopy(m)
    bad["records"][a]["first_seen"] = AT2
    assert codes(KI.validate_map(bad)) == {"MAP_SHA256"}
    assert codes(KI.validate_map({"schema_version": "x"})) == {"MAP_SCHEMA"}
    bad = copy.deepcopy(m)
    bad["records"]["aidlc-release-v1"] = bad["records"].pop(a)
    assert "RECORD_ID_FORMAT" in codes(KI.validate_map(rehash(bad)))
    # transitions: id removed, alias reassigned, observation reassigned, status downgrade, first_seen changed
    gone = copy.deepcopy(m)
    del gone["records"][a]
    gone["aliases"] = KI._derived_index(gone["records"])
    assert "ID_REMOVED" in codes(KI.check_transition(m, rehash(gone)))
    moved = copy.deepcopy(m)
    moved["records"][b]["observations"][ref] = moved["records"][a]["observations"].pop(ref)
    moved["records"][b]["aliases"][alias] = moved["records"][a]["aliases"].pop(alias)
    moved["aliases"] = KI._derived_index(moved["records"])
    rehash(moved)
    assert KI.validate_map(moved) == []
    assert {"ID_REASSIGNED", "ALIAS_REASSIGNED"} <= codes(KI.check_transition(m, moved))
    down = copy.deepcopy(m)
    down["records"][a]["status"], down["records"][a]["aliases"] = "PROVISIONAL", {}
    down["aliases"] = KI._derived_index(down["records"])
    assert "STATUS_DOWNGRADE" in codes(KI.check_transition(m, rehash(down)))
    fs = copy.deepcopy(m)
    fs["records"][a]["first_seen"] = AT3
    assert "FIRST_SEEN_CHANGED" in codes(KI.check_transition(m, rehash(fs)))
    hist = copy.deepcopy(m)
    hist["records"][a]["history"] = []
    assert "HISTORY_REWRITTEN" in codes(KI.check_transition(m, rehash(hist)))
    # save_map refuses to overwrite with a conflicting map; load_map and assign_ids refuse a conflicting file or input
    path = str(tmp_path / "kiro-map" / KI.MAP_FILE)
    KI.save_map(path, m)
    with pytest.raises(KI.IdentityMapError) as ei:
        KI.save_map(path, moved)
    assert ei.value.code == "ID_REASSIGNED"
    assert KI.dumps(KI.load_map(path)) == KI.dumps(m)  # the file was not touched
    bad = copy.deepcopy(m)
    bad["aliases"][alias] = b
    with open(path, "w", encoding="utf-8") as f:
        f.write(KI.dumps(rehash(bad)))
    with pytest.raises(KI.IdentityMapError) as ei:
        KI.load_map(path)
    assert ei.value.code == "INDEX_MISMATCH"
    with pytest.raises(KI.IdentityMapError) as ei:
        run(corpus(), rehash(bad))
    assert ei.value.code == "INDEX_MISMATCH"
    with open(path, "w", encoding="utf-8") as f:
        f.write("{not json")
    with pytest.raises(KI.IdentityMapError) as ei:
        KI.load_map(path)
    assert ei.value.code == "MAP_CORRUPT"


def test_assign_rejects_bad_run_id_and_time():
    res = D.resolve(corpus("beta_rss"))
    with pytest.raises(KI.IdentityMapError) as ei:
        KI.assign_ids(res, None, run_id="", at=AT1)
    assert ei.value.code == "RUN_ID_INVALID"
    with pytest.raises(KI.IdentityMapError) as ei:
        KI.assign_ids(res, None, run_id="run-1", at="yesterday")
    assert ei.value.code == "AT_INVALID"


def test_input_map_and_resolution_records_are_not_mutated():
    _, _, m1, _ = run(corpus("alpha_rss"))
    frozen = KI.dumps(m1)
    res = D.resolve(corpus("alpha_rss", "beta_rss"))
    before = [r.record_id for r in res.records]
    KI.assign_ids(res, m1, run_id="run-2", at=AT2)
    assert KI.dumps(m1) == frozen and [r.record_id for r in res.records] == before


# --------------------------------------------------------------------------------------------- map roots

def test_forbidden_and_non_kiro_roots_are_refused(tmp_path):
    m = KI.empty_map()
    for rel, code in (("data/kiro-x/" + KI.MAP_FILE, "MAP_ROOT_FORBIDDEN"),
                      ("data/site-data/kiro-x/" + KI.MAP_FILE, "MAP_ROOT_FORBIDDEN"),
                      ("docs/evidence/kiro-x/" + KI.MAP_FILE, "MAP_ROOT_FORBIDDEN"),
                      ("docs/evidence/phase-2/kiro-x/" + KI.MAP_FILE, "MAP_ROOT_FORBIDDEN")):
        target = os.path.join(str(REPO_ROOT), rel)
        with pytest.raises(KI.IdentityMapError) as ei:
            KI.save_map(target, m)
        assert ei.value.code == code, rel
        assert not os.path.exists(os.path.dirname(target))
        with pytest.raises(KI.IdentityMapError):
            KI.load_map(target)
    with pytest.raises(KI.IdentityMapError) as ei:
        KI.save_map(str(tmp_path / "state" / KI.MAP_FILE), m)
    assert ei.value.code == "MAP_ROOT_NOT_KIRO"
    for bad in ("", None, str(tmp_path / "kiro-a" / "map.txt")):
        with pytest.raises(KI.IdentityMapError) as ei:
            KI.check_map_path(bad)
        assert ei.value.code == "MAP_PATH_INVALID"
    foreign = tmp_path / "kiro-foreign"
    foreign.mkdir()
    (foreign / "state.json").write_text("{}")
    with pytest.raises(KI.IdentityMapError) as ei:
        KI.save_map(str(foreign / KI.MAP_FILE), m)
    assert ei.value.code == "MAP_ROOT_FOREIGN"
    # a kiro-* symlink that resolves into a forbidden tree of a (fake) repo is refused
    repo = tmp_path / "repo"
    (repo / "data" / "kiro-real").mkdir(parents=True)
    os.symlink(str(repo / "data" / "kiro-real"), str(tmp_path / "kiro-link"))
    with pytest.raises(KI.IdentityMapError) as ei:
        KI.save_map(str(tmp_path / "kiro-link" / KI.MAP_FILE), m, repo_root=str(repo))
    assert ei.value.code == "MAP_ROOT_FORBIDDEN" and os.listdir(str(repo / "data" / "kiro-real")) == []
    ok = KI.save_map(str(tmp_path / "kiro-ok" / KI.MAP_FILE), m)
    assert KI.load_map(ok) == m
    assert KI.load_map(str(tmp_path / "kiro-missing" / KI.MAP_FILE)) == KI.empty_map()


# ---------------------------------------------------------------------------------- AI-DLC and inventories

def test_aidlc_34_records_unchanged_by_wp71():
    """Re-checks the golden pinned by tests/adp/test_adp_wp3_dedupe.py::test_aidlc_34_ids_urls_and_hashes_unchanged
    (34 AI-DLC ids, URLs, canonical keys and hashes) and that no Kiro id enters the aidlc- namespace."""
    import hashlib
    import test_adp_wp3_dedupe as W3  # same directory, importable under pytest's default prepend import mode
    rows = W3.aidlc_rows()
    assert len(rows) == 34
    from adp_helpers import aidlc_34_contract_problems  # golden = registered revisions; current data = those plus merge-gated content updates
    assert aidlc_34_contract_problems(W3.AIDLC_GOLDEN_SHA256) == []
    W3.test_aidlc_34_ids_urls_and_hashes_unchanged()
    _, recs, m, _ = run(corpus())
    assert not any(r.record_id.startswith("aidlc-") for r in recs) and all(i.startswith("kiro-") for i in m["records"])


def test_inventory_ids_equal_assigned_first_run_ids():
    inv, res = KD.build_inventory("kiro", corpus())
    assert KD.verify_inventory(inv) == []
    _, recs, _, _ = KI.resolve_and_assign([D.prepare(e) for e in KD.stable_order(corpus())], run_id="inv", at=AT1)
    assert [r["record_id"] for r in inv["records"]] == [r.record_id for r in recs]


def test_schema_file_matches_the_module():
    with open(os.path.join(str(REPO_ROOT), "schemas", "kiro-identity-map.schema.json"), encoding="utf-8") as f:
        text = f.read()
    s = json.loads(text)
    assert "\u2014" not in text and s["properties"]["schema_version"]["const"] == KI.SCHEMA
    assert s["required"] == ["schema_version", "package", "records", "aliases", "map_sha256"]
    assert s["definitions"]["record"]["required"] == list(KI.RECORD_FIELDS)
    assert s["definitions"]["observation"]["required"] == list(KI.OBS_FIELDS)
    assert s["definitions"]["history_event"]["properties"]["event"]["enum"] == list(KI.HISTORY_EVENTS)
    m = run(corpus())[2]
    rec = next(iter(m["records"].values()))
    assert set(rec) == set(s["definitions"]["record"]["properties"])
    assert set(next(iter(rec["observations"].values()))) == set(s["definitions"]["observation"]["properties"])
    for path in ("src/adp/kiro_identity.py", "src/adp/kiro_dedupe.py"):
        assert "\u2014" not in open(os.path.join(str(REPO_ROOT), path), encoding="utf-8").read()
