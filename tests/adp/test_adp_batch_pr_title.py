"""Batch PR title is short and independent of update ids; the body lists every id; single-record titles stay; a failed gh call carries a sanitized detail.
SYNTHETIC records and fake runners only. No real GitHub call."""
import json
import os

import pytest

from adp import delivery as D
from adp import delivery_run as DR

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
with open(os.path.join(ROOT, "docs", "ops", "wp10-results", "delivery-groups.json"), encoding="utf-8") as _f:
    GROUPS = json.load(_f)["groups"]

EXPECTED = {
    "canary": "Add 9 Kiro updates (AI draft, human review required)",  # mobile and extensions: several categories
    "blog": "Add 15 Kiro Blog updates (AI draft, human review required)",
    "web": "Add 27 Kiro Web updates (AI draft, human review required)",
    "general": "Add 29 Kiro General updates (AI draft, human review required)",
    "crew": "Add 26 Kiro Crew updates (AI draft, human review required)",
    "models-1": "Add 22 Kiro Models updates (AI draft, human review required)",
    "models-2": "Add 20 Kiro Models updates (AI draft, human review required)",
    "ide-1": "Add 28 Kiro IDE updates (AI draft, human review required)",
    "ide-2": "Add 27 Kiro IDE updates (AI draft, human review required)",
    "cli-1": "Add 39 Kiro CLI updates (AI draft, human review required)",
    "cli-2": "Add 33 Kiro CLI updates (AI draft, human review required)",
}


def _recs(ids):
    return [{"update_id": u, "version": "1", "content_sha256": "a" * 64} for u in ids]


@pytest.mark.parametrize("group", GROUPS, ids=[g["name"] for g in GROUPS])
def test_batch_title_of_every_group_is_short_and_has_no_ids(group):
    recs = _recs(group["update_ids"])
    t = DR.batch_title(recs, "kiro")
    assert t == EXPECTED[group["name"]]
    assert len(t) <= 120 and not any(u in t for u in group["update_ids"])
    body = DR.batch_body(recs, {"verdict": "REVIEW"}, {"data/x.json": b"{}"})
    assert all("`%s`" % u in body for u in group["update_ids"])


def test_group_names_are_all_covered():
    assert {g["name"] for g in GROUPS} == set(EXPECTED)


def test_title_length_does_not_depend_on_id_length_or_count():
    long_ids = ["kiro-changelog-web-" + "x" * 300 + str(i) for i in range(200)]
    assert DR.batch_title(_recs(long_ids), "kiro") == "Add 200 Kiro Web updates (AI draft, human review required)"
    assert DR.batch_title(_recs(["unknown-a", "unknown-b"]), "kiro") == "Add 2 Kiro updates (AI draft, human review required)"


def test_single_record_title_unchanged():
    assert DR.pr_title({"update_id": "kiro-changelog-web-x"}) == "Add kiro-changelog-web-x (AI draft, human review required)"


def test_gh_failure_carries_sanitized_status_detail():
    calls = []

    def run(args, input=None):
        calls.append(args)
        return 1, b"", b"gh: Validation Failed (HTTP 422)\nAuthorization: Bearer ghp_abcdefghijklmnopqrstuvwxyz0123456789\n"

    g = D.GhApiRemote("o/r", run, enabled=True, env={"ADP_ENABLE_REMOTE_WRITES": "1"}, write_authorization="WRITE_CONDITIONS_MET")
    with pytest.raises(D.DeliveryError) as e:
        g.create_pr("adp/batch-2/12345678", "t", "b")
    assert e.value.code == "REMOTE_WRITE_FAILED"
    assert e.value.detail == "create_pr HTTP 422 Validation Failed"
    assert len(e.value.detail) <= 200 and "ghp_" not in e.value.detail


def test_detail_is_cut_and_redacted():
    d = D._failure_detail("POST", "pulls", b"gh: token=abc123 " + b"x" * 500 + b" (HTTP 500)")
    assert d.startswith("create_pr HTTP 500") and len(d) <= 200 and "abc123" not in d


def test_failed_pr_creation_detail_reaches_the_result_item(tmp_path):
    from test_adp_batch_delivery import _run, _two

    class Failing(D.SimulatedRemote):
        def create_pr(self, name, title, body):
            raise D.DeliveryError("REMOTE_WRITE_FAILED", "create_pr HTTP 422 Validation Failed")

    reg, out, uids = _two(tmp_path)
    res = _run(reg, out, Failing(), execute=True, batch=True)
    item = res["results"][0]
    assert item["state"] == "FAILED_REMOTE" and item["reason_code"] == "REMOTE_WRITE_FAILED" and item["detail"] == "create_pr HTTP 422 Validation Failed"
