"""Reviewed withdrawal of every published item (WP6): an empty index is publishable only with positive evidence of a reviewed
withdrawal. All data is SYNTHETIC; nothing is deployed."""
import json
import os

import pytest

from adp import delivery_run as DR
from adp import publish_check as PC
from adp.cli import main as cli_main
from adp.util import read_json, write_json
from adp_helpers import NOW


# ----------------------------------------------------------------------------------------------- withdrawal of every published item

def _withdrawal_tree(tmp_path, with_marker=True, details=False, **over):
    """A data/site-data directory holding a withdrawal index (zero items). Returns (data_dir, index path)."""
    data = tmp_path / "data"
    site = data / "site-data"
    (site / "updates").mkdir(parents=True)
    prev = {"items": [{"update_id": "syn-release-v1-0-0"}, {"update_id": "syn-release-v1-1-0"}]}
    idx = PC.prepare_withdrawal(prev, "Wrong claim withdrawn after review", "2030-01-02T00:00:00Z")
    idx.update(over)
    if with_marker:
        m = {"decision": "APPROVED", "reviewed_by": "test-human", "reviewed_at": "2030-01-02T00:00:00Z"}
        idx["withdrawal"]["human_review"] = m
        m["reviewed_index_sha256"] = PC.withdrawal_digest(idx)
    if details:
        (site / "updates" / "syn-release-v1-0-0.json").write_text("{}")
    write_json(str(site / "index.json"), idx)
    return data, site / "index.json"


def _codes(data, **kw):
    return {c for c, _ in PC.check_published(str(data), allow_any_dir=True, **kw)}


def test_reviewed_withdrawal_of_every_item_is_publishable(tmp_path):
    data, _ = _withdrawal_tree(tmp_path)
    assert PC.check_published(str(data), allow_any_dir=True) == []


def test_three_states_of_no_content_are_kept_apart(tmp_path):
    # (1) nothing was ever published: no index at all
    empty = tmp_path / "nothing"
    (empty / "site-data").mkdir(parents=True)
    assert _codes(empty) == {"NO_PUBLISHED_INDEX"}
    # (2) a plain empty index (fresh or forged) is still rejected
    data, ip = _withdrawal_tree(tmp_path / "x")
    idx = read_json(str(ip))
    for k in ("withdrawn_all", "withdrawal"):
        idx.pop(k)
    write_json(str(ip), idx)
    assert "EMPTY_INDEX" in _codes(data)
    # (3) malformed data is rejected
    ip.write_text("{not json")
    assert _codes(data) == {"INDEX_UNREADABLE"}


@pytest.mark.parametrize("mutate,code", [
    (lambda i: i["withdrawal"].pop("human_review"), "WITHDRAWAL_NO_HUMAN_REVIEW"),
    (lambda i: i["withdrawal"].update(reason="edited after review"), "WITHDRAWAL_STALE_REVIEW"),
    (lambda i: i["withdrawal"].update(previous_published_ids=[]), "WITHDRAWAL_PREVIOUS_IDS"),
    (lambda i: i["withdrawal"].update(withdrawals=i["withdrawal"]["withdrawals"][:1]), "WITHDRAWAL_RECORDS"),
    (lambda i: i["withdrawal"]["human_review"].update(decision="PENDING"), "WITHDRAWAL_NO_HUMAN_REVIEW"),
    (lambda i: i.pop("withdrawal"), "WITHDRAWAL_SHAPE"),
    (lambda i: i.update(published=False), "NOT_MARKED_PUBLISHED"),
    (lambda i: i.update(data_origin="NONE"), "DATA_ORIGIN"),
    (lambda i: i.update(items=[{"update_id": "x"}]), "WITHDRAWAL_WITH_ITEMS"),
])
def test_forged_or_incomplete_withdrawal_is_rejected(tmp_path, mutate, code):
    data, ip = _withdrawal_tree(tmp_path)
    idx = read_json(str(ip))
    mutate(idx)
    write_json(str(ip), idx)
    assert code in _codes(data)


def test_withdrawal_must_match_the_previous_index_and_leave_no_detail_pages(tmp_path):
    data, _ = _withdrawal_tree(tmp_path)
    assert _codes(data, previous_index={"items": [{"update_id": "syn-release-v1-0-0"}, {"update_id": "syn-release-v1-1-0"}]}) == set()
    assert "WITHDRAWAL_PREVIOUS_MISMATCH" in _codes(data, previous_index={"items": [{"update_id": "other"}]})
    data2, _ = _withdrawal_tree(tmp_path / "d", details=True)
    assert "WITHDRAWN_DETAIL_PRESENT" in _codes(data2)


def test_publish_check_cli_accepts_a_withdrawal_with_previous_index(tmp_path, monkeypatch, capsys):
    data, _ = _withdrawal_tree(tmp_path)
    prev = tmp_path / "prev.json"
    prev.write_text(json.dumps({"items": [{"update_id": "syn-release-v1-0-0"}, {"update_id": "syn-release-v1-1-0"}]}))
    monkeypatch.setenv("ADP_TEST_ALLOW_ANY_DIR", "1")
    assert cli_main(["publish-check", "--dir", str(data), "--allow-any-dir-for-tests", "--previous-index", str(prev)]) == 0
    prev.write_text(json.dumps({"items": [{"update_id": "zzz"}]}))
    assert cli_main(["publish-check", "--dir", str(data), "--allow-any-dir-for-tests", "--previous-index", str(prev)]) == 1


def test_a_new_delivery_after_a_withdrawal_drops_the_withdrawal_block(tmp_path):
    from test_adp_delivery_run import _ingested
    reg, out, uid = _ingested(tmp_path, real=True)
    rec = read_json(os.path.join(out, "run", "updates", uid + ".json"))
    main = PC.prepare_withdrawal({"items": [{"update_id": "aaa-old"}]}, "withdrawn", "2030-01-02T00:00:00Z")
    merged = json.loads(DR.build_files(rec, main, NOW)[DR.SITE_INDEX_PATH])
    assert [i["update_id"] for i in merged["items"]] == [uid] and "withdrawn_all" not in merged and "withdrawal" not in merged
