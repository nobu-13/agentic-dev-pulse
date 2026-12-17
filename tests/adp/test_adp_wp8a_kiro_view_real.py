"""WP8-A: a REAL Kiro view reuses the publication contract of main. No approval field of its own, no registry entry, no ledger.

`kiro_view.build_view(..., synthetic=False, published_data_dir=<data/>, merge_context="main")` shows only records that are already published
(data/site-data index and detail with a valid human_review marker, publish_check.check_published clean in the merge context main) and binds each
item to that record (title, source URL, quotes, statement texts, record_sha256 = the content hash the marker reviewed). Everything is built below
tmp_path from the record of the shipped-config Kiro chain; nothing is written to data/ or docs/approvals."""
import copy
import json
import os

import pytest
from adp import delivery_run as DR
from adp import kiro_view as KV
from adp import kiro_view_adapter as VA
from adp import publish_check as PC
from adp.util import REPO_ROOT
from adp_helpers import NOW
from test_adp_kiro_flow_e2e import record_of
from test_adp_wp8a_kiro_view import chain, declaration, view_registry  # noqa: F401  (chain is a fixture)
from wp8a_nonet import no_real_socket  # noqa: F401  (autouse fixture)

REAL_URL = "https://github.com/kirodotdev/KiroCrew/releases/tag/v1.1.0"


def real_record(d):
    rec = copy.deepcopy(record_of(d))
    rec["source_url"] = REAL_URL
    return rec


def publish(tmp_path, rec):
    """The delivery PR payload of the record (PR_MERGE marker, as adp.delivery_run writes it), laid out as the repository data/ directory."""
    root = tmp_path / "pub"
    for p, b in DR.build_files(rec, None, NOW).items():
        (root / p).parent.mkdir(parents=True, exist_ok=True)
        (root / p).write_bytes(b)
    return str(root / "data")


def build(chain, data, rec, mutate=None, context="main", dir_arg=True):
    w, d, bundle, cand, report = chain
    reg = view_registry()
    entry = VA.build_entry(rec, bundle, w.cfg, cand["source_ids"], reg, NOW, real=True)
    if mutate:
        mutate(entry)
    decl = declaration(report, w)
    return KV.build_view(KV.evaluate_scope(decl, report, reg, NOW), decl, [entry], reg, synthetic=False, now=NOW,
                         published_data_dir=data if dir_arg else None, merge_context=context)


def edit(data, rec, mut):
    p = os.path.join(data, "site-data", "updates", rec["update_id"] + ".json")
    with open(p, encoding="utf-8") as f:
        d = json.load(f)
    mut(d)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(d, f)


def test_a_published_record_gives_a_real_view_bound_to_its_content_hash(chain, tmp_path):
    rec = real_record(chain[1])
    data = publish(tmp_path, rec)
    assert PC.check_published(data, registry=view_registry(), allow_any_dir=True, merge_context="main") == []
    view = build(chain, data, rec)
    assert view["data_origin"] == "REAL" and view["items"][0]["record_sha256"] == rec["content_sha256"]
    marker = json.load(open(os.path.join(data, "site-data", "updates", rec["update_id"] + ".json"), encoding="utf-8"))["human_review"]
    assert marker["reviewed_content_sha256"] == view["items"][0]["record_sha256"]
    assert "human_review" not in view and "approved_kiro_view_digests" not in json.dumps(view)


def test_without_a_published_data_directory_a_real_view_is_still_not_supported(chain, tmp_path):
    rec = real_record(chain[1])
    publish(tmp_path, rec)
    with pytest.raises(KV.ViewError, match="REAL_VIEW_NOT_SUPPORTED"):
        build(chain, None, rec, dir_arg=False)


def test_an_unpublished_record_is_refused(chain, tmp_path):
    rec = real_record(chain[1])
    data = publish(tmp_path, rec)
    other = copy.deepcopy(rec)
    other["update_id"] = "kiro-unpublished-record"
    with pytest.raises(KV.ViewError, match="REAL_RECORD_NOT_PUBLISHED"):
        build(chain, data, other)


def test_the_merge_context_gates_the_approval(chain, tmp_path):
    rec = real_record(chain[1])
    data = publish(tmp_path, rec)
    for ctx in (None, "pr"):  # a PR-branch tree is valid but only pending merge: it is not approved, so nothing may show it
        with pytest.raises(KV.ViewError, match="REAL_VIEW_MERGE_CONTEXT"):
            build(chain, data, rec, context=ctx)
    assert PC.check_published(data, registry=view_registry(), allow_any_dir=True, merge_context="pr") == []
    assert PC.pending_merge_ids(data) == [rec["update_id"]]


def test_a_record_without_a_valid_human_review_marker_is_refused(chain, tmp_path):
    rec = real_record(chain[1])
    data = publish(tmp_path, rec)
    edit(data, rec, lambda d: d.pop("human_review"))
    with pytest.raises(KV.ViewError, match="REAL_VIEW_PUBLICATION_CHECK"):
        build(chain, data, rec)


def test_a_stale_review_or_a_record_changed_after_review_is_refused(chain, tmp_path):
    rec = real_record(chain[1])
    data = publish(tmp_path, rec)
    edit(data, rec, lambda d: d["record"].__setitem__("version", "v9.9.9"))
    with pytest.raises(KV.ViewError, match="REAL_VIEW_PUBLICATION_CHECK"):
        build(chain, data, rec)


def test_a_synthetic_record_or_a_synthetic_host_is_refused(chain, tmp_path):
    rec = real_record(chain[1])
    data = publish(tmp_path, rec)
    with pytest.raises(KV.ViewError, match="REAL_VIEW_SYNTHETIC_HOST"):
        build(chain, data, rec, mutate=lambda e: e["source"].__setitem__("url", "https://" + VA.SYNTHETIC_HOST + "/kiro/x"))
    syn = copy.deepcopy(record_of(chain[1]))  # example.invalid source URL: the adapter refuses it as a real entry
    with pytest.raises(VA.ViewAdapterError, match="SOURCE_HOST_SYNTHETIC"):
        VA.build_entry(syn, chain[2], chain[0].cfg, chain[3]["source_ids"], view_registry(), NOW, real=True)
    flagged = copy.deepcopy(rec)
    flagged["synthetic"] = True
    with pytest.raises(KV.ViewError, match="REAL_VIEW_PUBLICATION_CHECK"):
        build(chain, publish(tmp_path / "s", flagged), flagged)


def test_an_entry_that_is_not_the_published_record_is_refused(chain, tmp_path):
    rec = real_record(chain[1])
    data = publish(tmp_path, rec)
    def title(e): e["title"]["en"] = "Another title"
    def quote(e): e["analysis"]["anchors"][0]["quote"] = "A quote the published record does not carry."
    def text(e): e["analysis"]["statements"][0]["text"]["en"] = "An invented statement."
    def url(e): e["source"]["url"] = "https://github.com/kirodotdev/KiroCrew/releases/tag/v9"
    for mut in (title, url):
        with pytest.raises(KV.ViewError, match="REAL_VIEW_NOT_THE_PUBLISHED_RECORD"):
            build(chain, data, rec, mutate=mut)
    for mut in (quote, text):  # an edited analysis is refused earlier by the analysis check or here; either way it is not shown
        with pytest.raises(Exception, match="REAL_VIEW_NOT_THE_PUBLISHED_RECORD|ANALYSIS_INVALID"):
            build(chain, data, rec, mutate=mut)


def test_the_published_package_must_be_kiro(chain, tmp_path):
    rec = real_record(chain[1])
    data = publish(tmp_path, rec)
    edit(data, rec, lambda d: d.update(record=dict(d["record"], package="aidlc")))
    with pytest.raises(KV.ViewError, match="REAL_VIEW_PUBLICATION_CHECK|REAL_RECORD_NOT_KIRO_REAL"):
        build(chain, data, rec)


def test_the_repository_publishes_no_kiro_record_so_no_real_view_exists(chain):
    rec = real_record(chain[1])
    with pytest.raises(KV.ViewError, match="REAL_RECORD_NOT_PUBLISHED|REAL_VIEW_PUBLICATION_CHECK"):
        build(chain, str(REPO_ROOT / "data"), rec)
    with open(os.path.join(str(REPO_ROOT), "docs", "approvals", "registry.json"), encoding="utf-8") as f:
        assert "approved_kiro_view_digests" not in f.read()


def test_the_item_binding_refuses_on_its_own_even_when_the_publication_check_is_not_run(chain, tmp_path):
    """Defence in depth: `_bind_published` judges the published detail itself (these cases are also caught by check_published; here it is bypassed)."""
    rec = real_record(chain[1])
    data = publish(tmp_path, rec)
    item = build(chain, data, rec)["items"][0]
    KV._bind_published(copy.deepcopy(item), data)  # the untouched tree binds

    def broken(mut, code, fresh):
        d2 = publish(tmp_path / fresh, rec)
        edit(d2, rec, mut)
        with pytest.raises(KV.ViewError, match=code):
            KV._bind_published(copy.deepcopy(item), d2)

    broken(lambda d: d.pop("human_review"), "REAL_RECORD_NOT_APPROVED", "a")
    broken(lambda d: d["human_review"].__setitem__("reviewed_by", "someone-else"), "REAL_RECORD_NOT_APPROVED", "b")  # differs from the index marker
    broken(lambda d: d.update(metadata_only_record={}), "REAL_RECORD_NOT_ANALYZED", "c")
    broken(lambda d: d["record"].__setitem__("package", "aidlc"), "REAL_RECORD_NOT_KIRO_REAL", "d")
    broken(lambda d: d["record"].__setitem__("synthetic", True), "REAL_RECORD_NOT_KIRO_REAL", "e")
    def stale(d):
        d["human_review"]["reviewed_content_sha256"] = "0" * 64
        idx = os.path.join(tmp_path, "f", "pub", "data", "site-data", "index.json")
        with open(idx, encoding="utf-8") as f:
            j = json.load(f)
        j["items"][0]["human_review"] = d["human_review"]
        with open(idx, "w", encoding="utf-8") as f:
            json.dump(j, f)
    broken(stale, "REAL_RECORD_STALE_REVIEW", "f")
    wrong = copy.deepcopy(item)
    wrong["anchors"][0]["quote"] = "A quote the published record does not carry."
    with pytest.raises(KV.ViewError, match="REAL_VIEW_NOT_THE_PUBLISHED_RECORD"):
        KV._bind_published(wrong, data)
    with pytest.raises(KV.ViewError, match="REAL_RECORD_NOT_PUBLISHED"):
        KV._bind_published(dict(copy.deepcopy(item), update_id="nothing"), data)
