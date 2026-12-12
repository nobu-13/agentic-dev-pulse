"""The committed synthetic preview data set must equal its generator output and contain nothing real."""
import filecmp
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GEN = ROOT / "site" / "preview-data" / "make_preview_data.py"
COMMITTED = ROOT / "site" / "preview-data" / "synthetic-v1"


def _files(base):
    return sorted(p.relative_to(base).as_posix() for p in base.rglob("*") if p.is_file())


def test_generator_output_equals_committed(tmp_path):
    out = tmp_path / "synthetic-v1"
    subprocess.run([sys.executable, str(GEN), str(out)], check=True)
    assert _files(out) == _files(COMMITTED)
    for rel in _files(out):
        assert filecmp.cmp(out / rel, COMMITTED / rel, shallow=False), rel


def test_dataset_has_no_real_content():
    forbidden = [r"ghp_", r"github_pat_", r"AKIA", r"BEGIN [A-Z ]*PRIVATE KEY", r"xox[bp]-", r"[0-9a-f]{40}"]
    urls = set()
    for rel in _files(COMMITTED):
        text = (COMMITTED / rel).read_text(encoding="utf8")
        for pat in forbidden:
            assert not re.search(pat, text), (rel, pat)
        urls.update(re.findall(r"https?://[^\s\"']+", text))
        assert "human_review" not in text, rel
        assert "sha256" not in text, rel
    assert urls
    assert all(u.startswith("https://example.invalid/") for u in urls), urls


def test_dataset_is_marked_synthetic():
    index = json.loads((COMMITTED / "index.json").read_text(encoding="utf8"))
    assert index["data_origin"] == "SYNTHETIC"
    assert index["preview_not_published"] is True
    assert not index.get("published")
    assert index["unofficial"] is True and index["whole_product_coverage"] is False
    assert index["preview_dataset"] == "synthetic-v1"
    assert len(index["items"]) >= 12
    assert {i["package"] for i in index["items"]} == {"kiro", "aidlc"}
    for item in index["items"]:
        assert item["data_origin"] == "SYNTHETIC" and item["review_status"] == "REVIEW_REQUIRED"
        detail = json.loads((COMMITTED / "updates" / (item["update_id"] + ".json")).read_text(encoding="utf8"))
        assert detail["record"]["synthetic"] is True
        assert detail["labels"]["data_origin"] == "SYNTHETIC"
        assert "REAL" not in json.dumps(detail["labels"].get("data_origin"))
