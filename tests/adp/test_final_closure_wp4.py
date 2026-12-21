"""FEAT-004: the 34 canonical candidates are in data/ (27 content updates, 7 untouched metadata-only records)."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))
import apply_candidates_to_data as AP  # noqa: E402
from adp import publish_check as PC  # noqa: E402

DATA = ROOT / "data"
HASHY = ("content_sha256", "supersedes_content_sha256", "approval", "review_status", "publication")


def _rows():
    return AP.canonical_rows(ROOT)


def _site(uid):
    return json.loads((DATA / "site-data" / "updates" / (uid + ".json")).read_text(encoding="utf-8"))


def test_registry_has_34_unique_ids_split_27_and_7():
    rows = _rows()
    ids = [uid for uid, _, _ in rows]
    assert len(ids) == len(set(ids)) == 34
    assert sum(1 for _, k, _ in rows if k == "TECHNICAL") == 27
    assert sum(1 for _, k, _ in rows if k == "METADATA_ONLY") == 7


def test_index_lists_exactly_the_34_ids_once_with_stable_urls():
    index = json.loads((DATA / "site-data" / "index.json").read_text(encoding="utf-8"))
    from adp_helpers import aidlc_ids
    ids = [i["update_id"] for i in index["items"] if i.get("package") == "aidlc"]  # other packages' items are validated generically
    assert sorted(ids) == sorted(aidlc_ids())
    assert sorted(ids) == sorted(uid for uid, _, _ in _rows()) and len(ids) == len(set(ids))
    for it in index["items"]:
        assert it["update_id"] in ids or it.get("package") != "aidlc"
        d = _site(it["update_id"])
        rec = d["record"]
        assert it["source_url"] == rec["source_url"] and rec["update_id"] == it["update_id"]
        assert (DATA / "site-data" / "updates" / (it["update_id"] + ".json")).is_file()


def test_every_technical_item_is_the_canonical_candidate_as_a_merge_gated_update():
    for uid, kind, c in _rows():
        if kind != "TECHNICAL":
            continue
        d = _site(uid)
        rec, cand = d["record"], json.loads((ROOT / c["path"]).read_text(encoding="utf-8"))
        parent_hash = c["parent_content_sha256"]
        assert rec["supersedes_content_sha256"] == parent_hash, uid
        parent = json.loads((DATA / "updates" / uid / parent_hash[:8] / "data.json").read_text(encoding="utf-8"))
        assert parent["content_sha256"] == parent_hash and parent["update_id"] == uid
        # canonical content, nothing else: every field except hashes, approval and status equals the candidate
        keys = (set(rec) | set(cand)) - set(HASHY)
        assert {k: rec.get(k) for k in keys} == {k: cand.get(k) for k in keys}, uid
        # URL and JA/EN pairing kept
        assert rec["source_url"] == parent["source_url"] and rec["version"] == parent["version"]
        assert rec["title"].keys() == {"en", "ja"} and rec["summary"].keys() == {"en", "ja"}
        # new-flow marker only, no human approval claim
        assert rec["content_sha256"] == AP.revision_hash(cand, parent_hash) != parent_hash
        assert PC.is_merge_marker(d["human_review"]) and d["human_review"]["approval_ref"] == PC.MERGE_REF
        assert rec["approval"]["approved_by"] == PC.MERGE_ACTOR and rec["approval"]["approval_ref"] == PC.MERGE_REF
        assert (DATA / "updates" / uid / rec["content_sha256"][:8] / "data.json").is_file()
        assert json.loads((DATA / "updates" / uid / rec["content_sha256"][:8] / "data.json").read_text(encoding="utf-8")) == rec


def test_metadata_only_records_are_untouched():
    reg = json.loads((ROOT / AP.REGISTRY).read_text(encoding="utf-8"))
    for u in reg["updates"]:
        if u["kind"] != "METADATA_ONLY":
            continue
        d = _site(u["update_id"])
        assert d["metadata_only_record"]["content_sha256"] == u["approved_parent"]["content_sha256"]
        assert d["human_review"]["approval_ref"].startswith("https://github.com/")  # the registered approval, not rewritten


def test_apply_script_has_nothing_left_to_do():
    res = AP.run(ROOT, check=True)
    assert res["UPDATED"] == [] and len(res["UNCHANGED"]) == 27 and len(res["METADATA_ONLY"]) == 7


def test_site_fields_of_a_merge_gated_update_stay_bound_to_its_record(tmp_path):
    import shutil
    from adp import approval_check as AC
    from adp.util import write_json
    data = tmp_path / "data"
    shutil.copytree(DATA, data)
    assert AC.check(str(data)) == []
    p = data / "site-data" / "updates" / "aidlc-release-v0.1.8.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    d["labels"]["analysis"]["quick_summary"][0]["text"]["ja"] = "何もしなくてよい。"
    write_json(str(p), d)
    assert "SITE_DATA_NOT_FROM_RECORD" in {c for c, _ in AC.check(str(data))}
