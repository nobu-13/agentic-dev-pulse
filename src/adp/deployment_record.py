"""Deployment record (publication contract v2): the facts of a real deployment, kept outside every article record.

Human approval lives in the record (`approval`) and its human_review marker. Merge and deployment are separate facts that already
exist in GitHub: the merge commit on main, the `deploy-pages.yml` Actions run and its `github-pages` deployment. This module
turns those facts, read after a real run, into one JSON document that also names the published data set. It never writes into
`data/`, so recording a deployment changes no Review Digest and needs no re-approval.

The document is built only from a workflow run object that the caller fetched from the GitHub REST API
(GET /repos/<o>/<n>/actions/runs/<id>) and from the `data/` tree at the run's head commit. Nothing is guessed: a run that did not
finish successfully is recorded with its real conclusion, and `deployed_at` is set only for a successful run.
Suggested location: docs/ops/deployments/<run_id>.json, added by a reviewed PR after the run. Nothing is recorded by this module
on its own.
"""
import hashlib
import json
import os

from .publish_check import SITE_SUBDIR, approved_review_digest, review_digest
from . import metadata_only as MO
from .util import sha256_text

SCHEMA = "adp-deployment-record/v1"
WORKFLOW_PATH = ".github/workflows/deploy-pages.yml"


def _file_sha256(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def data_set(data_dir):
    """The published data set of a data/ tree: index hash and, per item, the record digests (current and approved form)."""
    site = os.path.join(data_dir, SITE_SUBDIR)
    idx_path = os.path.join(site, "index.json")
    with open(idx_path, encoding="utf-8") as f:
        index = json.load(f)
    items = []
    for it in index.get("items", []):
        with open(os.path.join(site, "updates", it["update_id"] + ".json"), encoding="utf-8") as f:
            d = json.load(f)
        if "metadata_only_record" in d:
            rec, appr = d["metadata_only_record"], MO.approved_review_digest(d["metadata_only_record"])
        else:
            rec, appr = d["record"], approved_review_digest(d["record"])
        items.append({"update_id": it["update_id"], "review_status": rec.get("review_status"), "record_digest": review_digest(rec),
                      "approved_review_digest": appr, "marker_digest": sha256_text(json.dumps(d.get("human_review"), sort_keys=True))})
    return {"index_sha256": _file_sha256(idx_path), "item_count": len(items), "items": sorted(items, key=lambda x: x["update_id"])}


def build(run, data_dir):
    """run: the workflow run object from the GitHub REST API. data_dir: data/ checked out at run['head_sha']."""
    if not str(run.get("path") or "").startswith(WORKFLOW_PATH):
        raise ValueError("not a deploy-pages.yml run: %r" % run.get("path"))
    ok = run.get("status") == "completed" and run.get("conclusion") == "success"
    return {
        "schema": SCHEMA,
        "commit_sha": run["head_sha"],
        "branch": run.get("head_branch"),
        "workflow_run_id": run["id"],
        "workflow_run_url": run["html_url"],
        "run_attempt": run.get("run_attempt"),
        "status": run.get("status"),
        "conclusion": run.get("conclusion"),
        "run_started_at": run.get("run_started_at"),
        "deployed_at": run.get("updated_at") if ok else None,
        "deployed": ok,
        "data_set": data_set(data_dir),
    }
