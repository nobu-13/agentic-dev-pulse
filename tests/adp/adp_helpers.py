"""Synthetic fixtures for the adp tests. Everything here is SYNTHETIC test data (example-org, *.invalid)."""
import base64
import copy
import json
import os
from datetime import datetime, timezone

from adp import adapters as A
from adp.registry import Registry
from adp.util import canonical_json, iso, sha256_text, write_json

NOW = datetime(2026, 12, 9, 0, 0, 0, tzinfo=timezone.utc)
H = lambda s: sha256_text(s)  # noqa: E731
_BASE = None


def base_source():
    global _BASE
    if _BASE is None:
        _BASE = copy.deepcopy(Registry.load().get("aidlc-tags"))
        _BASE.pop("final_eligibility", None)  # synthetic sources carry no real use scope or approval record
    return copy.deepcopy(_BASE)


def make_source(sid="syn-tags", package="syn", role="REQUIRED", method="GITHUB_API", endpoints=None, enabled=True, **over):
    s = base_source()
    s.update(source_id=sid, package_id=package, role=role, method=method,
             endpoints=["repos/example-org/example-repo/tags"] if endpoints is None else endpoints, enabled=enabled,
             verified_at="2026-12-09", verified_by="synthetic-human", enabled_at="2026-12-09", enabled_by="synthetic-human",
             reeval_due="2027-06-01")
    s.update(over)
    return s


def make_registry(*sources):
    return Registry({"schema_version": "adp-sources/v1", "sources": list(sources)}, now=NOW)


class FakeClient:
    """routes: {endpoint: Response | AdapterError | callable}"""

    def __init__(self, routes):
        self.routes, self.calls = routes, []

    def get(self, endpoint):
        self.calls.append(endpoint)
        r = self.routes[endpoint.split("?")[0]]
        if isinstance(r, Exception):
            raise r
        return r


def jresp(obj, status=200):
    return A.Response(status, json.dumps(obj).encode())


def tags_resp(*names):
    return jresp([{"name": n, "commit": {"sha": H("c-" + n)[:40]}} for n in names])


def releases_resp(*items):
    return jresp([{"tag_name": t, "name": t, "published_at": "2026-12-01T00:00:00Z", "prerelease": pre, "draft": dr,
                   "html_url": "https://github.com/example-org/example-repo/releases/tag/%s" % t, "body": "SECRET BODY TEXT"}
                  for t, pre, dr in items])


def file_resp(path, text, sha=None):
    """GitHub contents API shape. `sha` defaults to the correct git blob SHA of `text` (the client verifies it)."""
    from adp.pinning import git_blob_sha
    return jresp({"path": path, "html_url": "https://github.com/example-org/example-repo/blob/main/" + path, "encoding": "base64",
                  "sha": sha or git_blob_sha(text.encode()), "content": base64.b64encode(text.encode()).decode()})


def make_record(uid="syn-release-v1-0-0", package="syn", text_hash=None, source_id="syn-tags", **over):
    ch = text_hash or H(uid)
    rec = {
        "schema_version": "adp-update-record/v2", "package": package, "update_id": uid, "product": "Synthetic",
        "canonical_key": "https://example.invalid/releases/" + uid,
        "title": {"ja": "合成の更新", "en": "Synthetic update"},
        "summary": {"ja": "合成データの要約です。", "en": "A summary of synthetic data."},
        "primary_category": None, "related_categories": [], "version": "1.0.0", "release_status": "stable",
        "published_date": {"value": "2026-12-01", "precision": "day", "source": "synthetic"},
        "updated_date": None, "retrieved_at": "2026-12-09T00:00:00Z", "source_url": "https://example.invalid/releases/" + uid,
        "source_type": "github_release", "source_metadata": {}, "content_sha256": ch,
        "claims": [{"claim_id": "c1", "kind": "FACT", "text": {"ja": "バージョンは1.0.0です。", "en": "The version is 1.0.0."},
                    "evidence_refs": ["e1"]},
                   {"claim_id": "c2", "kind": "INFERENCE", "text": {"ja": "互換性は保たれる可能性があります。", "en": "Compatibility is likely kept."},
                    "evidence_refs": ["e1"], "basis": "Version number pattern only."}],
        "flagged_claims": [],
        "evidence_references": [{"ref_id": "e1", "update_id": uid, "locator": "metadata:tag_name", "excerpt": "v1.0.0"}],
        "source_references": [{"source_id": source_id, "role": "REQUIRED", "url": "https://example.invalid/releases/" + uid,
                               "retrieved_at": "2026-12-09T00:00:00Z", "http_status": 200, "raw_sha256": H("raw"),
                               "content_sha256": ch, "origin": "AUTO"}],
        "collection": {"status": "COMPLETE", "failures": [], "auxiliary_failures": [], "disabled_sources": []},
        "analysis_level": 3, "pipeline_stage": "ANALYZED", "review_status": "REVIEW_REQUIRED",
        "discussion": {"key": uid, "discussion_id": None, "url": None}, "synthetic": True,
    }
    rec.update(over)
    return rec


def make_plan(records, package="syn", state="COMPLETE", decisions=None, extra_candidates=(), max_updates=5, req_status="OK"):
    cands = []
    for r in records:
        d = (decisions or {}).get(r["update_id"], "NEW")
        c = {"update_id": r["update_id"], "content_sha256": r["content_sha256"], "canonical_key": r["canonical_key"],
             "source_ids": ["syn-tags"], "decision": d,
             "dedupe": {"published": d == "CONTENT_UPDATE", "open_pr": None, "orphan_branch": None}}
        if d == "CONTENT_UPDATE":
            c["previous_content_sha256"] = H("old-" + r["update_id"])
        cands.append(c)
    cands += list(extra_candidates)
    counts = {"candidates": len(cands)}
    for k, dec in (("new", "NEW"), ("content_update", "CONTENT_UPDATE"), ("unchanged", "UNCHANGED"),
                   ("pending", "PENDING"), ("excluded", "EXCLUDED")):
        counts[k] = sum(1 for c in cands if c["decision"] == dec)
    counts["to_process"] = counts["new"] + counts["content_update"]
    from adp.plan import derive_outcome
    return {"schema_version": "adp-plan/v1", "package": package, "session_id": "synthetic-session",
            "generated_at": iso(NOW), "synthetic": True, "package_state": state,
            "source_completeness": {"required": [{"source_id": "syn-tags", "status": req_status, "inventory_count": len(cands)}], "auxiliary": []},
            "candidates": cands, "limits": {"max_updates_per_session": max_updates, "deferred": []},
            "outcome": derive_outcome(state, [req_status], counts), "counts": counts}


def write_run(root, plan, records, extra_files=None):
    os.makedirs(os.path.join(root, "updates"), exist_ok=True)
    write_json(os.path.join(root, "plan.json"), plan)
    for r in records:
        write_json(os.path.join(root, "updates", r["update_id"] + ".json"), r)
    for rel, content in (extra_files or {}).items():
        p = os.path.join(root, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            f.write(content)
    return root


# ------------------------------------------------------------------------------------------------ registered approval state
# Earlier tasks asserted "data/site-data does not exist" (nothing approved). Since the approved content registration
# (docs/evidence/phase-1/approved-content-registration/) data/ holds exactly the 34 records approved in the PR #16 comment.
# The invariant is kept in its strict form: data/site-data either does not exist, or every item carries that approval and the
# whole set equals the approval manifest. Any other content of data/ still fails these tests.
# Known coupling: a later registration with another approval must extend this helper (a list of approval manifests).

def registered_approval_only():
    """True when data/site-data is absent; True when it holds exactly the approved registration; AssertionError otherwise."""
    import importlib.util
    import json
    import os
    from adp.util import REPO_ROOT
    site = os.path.join(str(REPO_ROOT), "data", "site-data")
    if not os.path.exists(site):
        return False
    evd = os.path.join(str(REPO_ROOT), "docs/evidence/phase-1/approved-content-registration")
    spec = importlib.util.spec_from_file_location("approved_content_gate_verify", os.path.join(str(REPO_ROOT), "scripts", "approved_content_gate_verify.py"))
    gv = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gv)
    ref = json.load(open(os.path.join(evd, "approval-comment.json"), encoding="utf-8"))["html_url"]
    idx = json.load(open(os.path.join(site, "index.json"), encoding="utf-8"))
    assert all((i.get("human_review") or {}).get("approval_ref") == ref for i in idx["items"]), "data/site-data holds an item without the PR #16 approval"
    assert gv.approval_set_problems() == [], "data/site-data differs from the approval manifest"
    return True
