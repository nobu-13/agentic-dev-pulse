"""WP8 integration checks on the COMMITTED real re-analysis evidence (prompt v2).
These check structure and internal consistency only. They do not prove factual accuracy (human fact check NOT_DONE)."""
import glob
import json
import os

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
EVID = os.path.join(ROOT, "docs", "evidence", "phase-1", "quality-integration", "aidlc-reanalysis", "analysis-output")
FILES = sorted(glob.glob(os.path.join(EVID, "*.json")))


def _claims(out):
    for field, items in out["fields"].items():
        for it in items:
            yield field, it


def test_evidence_present():
    assert len(FILES) == 2


@pytest.mark.parametrize("path", FILES)
def test_ja_en_parity_and_nonempty(path):
    out = json.load(open(path, encoding="utf-8"))
    assert out["summary"]["en"].strip() and out["summary"]["ja"].strip()
    for field, it in _claims(out):
        assert it["text"]["en"].strip() and it["text"]["ja"].strip(), field


@pytest.mark.parametrize("path", FILES)
def test_fact_and_inference_have_evidence_and_basis(path):
    out = json.load(open(path, encoding="utf-8"))
    refs = {e["ref_id"] for e in out["evidence"]}
    for field, it in _claims(out):
        if it["kind"] in ("FACT", "INFERENCE"):
            assert it["evidence_refs"], field
            assert set(it["evidence_refs"]) <= refs, field
        if it["kind"] == "INFERENCE":
            assert it["basis"].strip(), field
    for e in out["evidence"]:
        assert len(e["quote"]) <= 200


@pytest.mark.parametrize("path", FILES)
def test_aws_impact_has_classification_and_basis(path):
    out = json.load(open(path, encoding="utf-8"))
    for it in out["fields"]["aws_developer_impact"]:
        if it["kind"] == "UNKNOWN":
            continue
        assert it["classification"] in ("DIRECT_IMPACT", "CONTEXTUAL_IMPACT")
        assert it["kind"] == "INFERENCE" and it["basis"].strip() and it["evidence_refs"]


@pytest.mark.parametrize("path", FILES)
def test_input_coverage_complete_and_model_unknown(path):
    out = json.load(open(path, encoding="utf-8"))
    cov = out["coverage"]
    assert cov["integration"]["performed"] is True
    assert cov["chunks"] and all(c["status"] == "ANALYZED" for c in cov["chunks"])
    assert out["model"]["name"] == "UNKNOWN" and out["model"]["ai_generated"] is True
    assert len(out["input_sha256"]) == 64
