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
# WP9 (2026-12-19): the kiro.dev sources enabled as collection targets on the owner's WP9 instruction (no explicit prohibition found; not permission).
KIRO_DEV_ENABLED = frozenset({"kiro-changelog-feed", "kiro-changelog-md", "kiro-changelog-ide-md", "kiro-changelog-cli-md", "kiro-changelog-web-md",
                              "kiro-blog-feed"})
KIRO_DEV_NEW = ("kiro-changelog-md", "kiro-changelog-ide-md", "kiro-changelog-cli-md", "kiro-changelog-web-md")  # registry entries added in WP9


def all_kiro_disabled_registry(now=NOW):
    """The shipped registry with the owner enablement of the two Crew sources (Pilot 2 configuration) cleared in memory: the earlier state in which
    every Kiro source was disabled. Used by tests of the disabled-source behavior. sources.json is read only."""
    from adp.util import REPO_ROOT, read_json
    doc = read_json(os.path.join(str(REPO_ROOT), "sources.json"))
    for s in doc["sources"]:
        if s["package_id"] == "kiro":
            s.update(enabled=False, enabled_at=None, enabled_by=None, verified_at=None, verified_by=None)
    return Registry(doc, now=now)


def base_source():
    global _BASE
    if _BASE is None:
        _BASE = copy.deepcopy(Registry.load().get("aidlc-tags"))
        _BASE.pop("final_eligibility", None)  # synthetic sources carry no real use scope or approval record
        _BASE.pop("classification", None)  # legacy fixtures stay permission-first; collection-first tests add a classification explicitly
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
                    "evidence_refs": ["e1"], "basis": "Version number pattern only.",
                    "basis_i18n": {"en": "Version number pattern only.", "ja": "バージョン番号の形式のみが根拠です。"}}],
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
# (docs/evidence/phase-1/approved-content-registration/) data/ holds human-approved records. The invariant is kept in its strict
# form: data/site-data either does not exist, or every item is covered by a registered human approval (adp.approval_check, the
# same check the deploy workflow runs; offline here, with the committed comment evidence). Any other content still fails.
# Future approvals extend docs/approvals/registry.json; this helper needs no change.

def registered_approval_only():
    """False when data/site-data is absent; True when every item passes adp.approval_check; AssertionError otherwise."""
    import os
    from adp import approval_check as AC
    from adp.util import REPO_ROOT
    data = os.path.join(str(REPO_ROOT), "data")
    if not os.path.exists(os.path.join(data, "site-data")):
        return False
    errs = AC.check(data)
    assert errs == [], "data/site-data holds items without a registered human approval: %s" % errs[:3]
    return True


# ------------------------------------------------------------------------------------------------ registered revision era
# Since the final publication closure (FEAT-004) the 27 analyzed items in data/ are merge-gated content updates of their registered
# approved revisions (data/updates/<id>/<parent8>/data.json stays). Tests of the registered-approval mechanics (and audits of the
# registered revisions) run on the data/ tree of the last commit before the first content update.

def registered_era_ref():
    """Git ref of the newest commit whose data/ holds only registered approved revisions (HEAD while the update is not committed)."""
    import subprocess
    from adp import publish_check as PC
    from adp.util import REPO_ROOT
    root = str(REPO_ROOT)
    data = os.path.join(root, "data")
    allp = sorted(p for p in __import__("glob").glob(os.path.join(data, "updates", "*", "*", "data.json")))
    upd = sorted(set(allp) - set(PC.registered_revision_paths(data)))
    if not upd:
        return "HEAD"
    rel = os.path.relpath(upd[0], root)
    out = subprocess.run(["git", "log", "--diff-filter=A", "--format=%H", "HEAD", "--", rel], cwd=root, capture_output=True, text=True,
                         check=True).stdout.split()
    return (out[-1] + "^") if out else "HEAD"


def registered_era_data(dest):
    """Writes the registered-era data/ tree to dest/data and returns that path."""
    import io
    import subprocess
    import tarfile
    from adp.util import REPO_ROOT
    blob = subprocess.run(["git", "archive", "--format=tar", registered_era_ref(), "data"], cwd=str(REPO_ROOT), capture_output=True,
                          check=True).stdout
    with tarfile.open(fileobj=io.BytesIO(blob)) as t:
        t.extractall(str(dest), filter="data")
    return os.path.join(str(dest), "data")


class RegisteredGlob:
    """Stand-in for the glob module inside a hash-pinned historical script (monkeypatch.setattr(script, "glob", RegisteredGlob())): data/updates
    matches are limited to the registered approved revisions, as the script saw them when its evidence was written."""

    def glob(self, pattern, *a, **kw):
        import glob as _g
        from adp import publish_check as PC
        got = _g.glob(pattern, *a, **kw)
        merge_gated = {p for p in got if p.endswith("data.json") and os.sep + "updates" + os.sep in p and os.path.isfile(p)
                       and p not in PC.registered_revision_paths(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(p)))),
                                                                 os.path.basename(os.path.dirname(os.path.dirname(p))))}
        return [p for p in got if p not in merge_gated]


def data_changes_beyond_content_updates():
    """Changes of data/ (working tree) against the registered revision era other than merge-gated content updates: an added
    data/updates/<id>/<hash8>/data.json that is a PR_MERGE record superseding the era record of <id>, the site-data detail of such an id
    and the index. Returns a list of 'STATUS path' strings; empty means every registered revision and every other file is unchanged."""
    import json
    import subprocess
    from adp import publish_check as PC
    from adp.util import REPO_ROOT
    root = str(REPO_ROOT)
    era = registered_era_ref()
    out = subprocess.run(["git", "diff", "--name-status", "--no-renames", era, "--", "data/"], cwd=root, capture_output=True, text=True,
                         check=True).stdout.splitlines()
    untracked = subprocess.run(["git", "ls-files", "--others", "--exclude-standard", "--", "data/"], cwd=root, capture_output=True, text=True,
                               check=True).stdout.splitlines()
    rows = [ln.split("\t", 1) for ln in out] + [["A", p] for p in untracked]
    updated, bad = set(), []
    for st, p in rows:
        parts = p.split("/")
        if st == "A" and len(parts) == 5 and parts[:2] == ["data", "updates"] and parts[4] == "data.json":
            with open(os.path.join(root, p), encoding="utf-8") as f:
                rec = json.load(f)
            sup = str(rec.get("supersedes_content_sha256") or "")
            era_parent = subprocess.run(["git", "cat-file", "-e", "%s:data/updates/%s/%s/data.json" % (era, parts[2], sup[:8])], cwd=root).returncode == 0
            if (rec.get("approval") or {}).get("approval_ref") == PC.MERGE_REF and sup and era_parent and parts[3] == rec["content_sha256"][:8]:
                updated.add(parts[2])
                continue
        if st == "M" and p.startswith("data/site-data/updates/") or (st == "M" and p == "data/site-data/index.json"):
            continue
        bad.append("%s %s" % (st, p))
    for st, p in rows:
        if st == "M" and p.startswith("data/site-data/updates/") and p[len("data/site-data/updates/"):-5] not in updated:
            bad.append("%s %s" % (st, p))
    return bad


def registered_era_tree(path="data"):
    import subprocess
    from adp.util import REPO_ROOT
    return subprocess.run(["git", "rev-parse", "%s:%s" % (registered_era_ref(), path)], cwd=str(REPO_ROOT), capture_output=True, text=True,
                          check=True).stdout.strip()


def registered_era_details():
    """[(file name, site-data detail)] of data/site-data/updates at the registered revision era, read from git (sorted by name)."""
    import json
    import subprocess
    from adp.util import REPO_ROOT
    ref, root = registered_era_ref(), str(REPO_ROOT)
    names = subprocess.run(["git", "ls-tree", "--name-only", ref, "data/site-data/updates/"], cwd=root, capture_output=True, text=True,
                           check=True).stdout.split()
    return [(os.path.basename(n), json.loads(subprocess.run(["git", "show", "%s:%s" % (ref, n)], cwd=root, capture_output=True, check=True).stdout))
            for n in sorted(names) if n.endswith(".json")]


def registered_era_record(uid):
    """The record of the site-data detail of uid at the registered revision era (the registered approved revision)."""
    return dict(registered_era_details())[uid + ".json"]["record"]


# ---- Phase 2 evidence beside the protected Phase 0/1/1.1 evidence (integration of PR #18, test-contract-mapping.md) ----
PHASE2_EVIDENCE_PR18_HEAD = "2fcc4ecfb9ea5934f19be6f6883b05f77e2d0001"  # PR #18 head: the 59 files under docs/evidence/phase-2 it carried


def evidence_entries_without_phase2(ref_or_tree):
    """`git ls-tree` entries of docs/evidence at a ref (a tree hash of docs/evidence itself is also accepted), without the phase-2 directory (which main did not have before PR #18)."""
    import subprocess
    from adp.util import REPO_ROOT
    import re
    # a tree hash of docs/evidence is a bare hex object name that git can resolve to a tree; anything else is a ref
    is_tree = bool(re.fullmatch(r"[0-9a-f]{40}", ref_or_tree)) and subprocess.run(
        ["git", "cat-file", "-t", ref_or_tree], cwd=str(REPO_ROOT), capture_output=True, text=True).stdout.strip() == "tree"
    spec = ref_or_tree if is_tree else ref_or_tree + ":docs/evidence"
    out = subprocess.run(["git", "ls-tree", spec], cwd=str(REPO_ROOT), capture_output=True, text=True, check=True).stdout.splitlines()
    return [l for l in out if l.split("\t", 1)[1] != "phase-2"]


def phase2_evidence_changes_since_pr18():
    """Rows `<status> <path>` for every change of docs/evidence/phase-2 since the PR #18 head that is not a pure addition. Later Phase 2
    work may add files (the guard checks their path, content and ledger entry); a file PR #18 carried may not be modified, deleted or renamed."""
    import subprocess
    from adp.util import REPO_ROOT
    out = subprocess.run(["git", "diff", "--name-status", "--no-renames", PHASE2_EVIDENCE_PR18_HEAD, "--", "docs/evidence/phase-2"],
                         cwd=str(REPO_ROOT), capture_output=True, text=True, check=True).stdout.splitlines()
    return [l.replace("\t", " ") for l in out if not l.startswith("A\t")]


def aidlc_row(detail):
    r = detail["record"]
    return [r["update_id"], r["source_url"], r.get("canonical_key"), r.get("content_sha256"), detail["human_review"].get("reviewed_content_sha256")]


def aidlc_34_contract_problems(golden_sha256):
    """The AI-DLC 34 contract on current main, as properties (replaces a hash of the current data/site-data, which changed legitimately when
    the 27 analyzed items received merge-gated content updates). Returns a list of problems; empty means:
    - the 34 registered revisions (id, URL, canonical key, content hash, reviewed hash) still hash to the golden pinned before the updates;
    - the current data has the same 34 ids, URLs and canonical keys, in the same order, and nothing else is added;
    - each item either keeps its registered content hash or is a merge-gated update that supersedes exactly that hash;
    - data/ differs from the registered era only by such content updates (data_changes_beyond_content_updates)."""
    import glob
    import hashlib
    import json
    from adp import publish_check as PC
    from adp.util import REPO_ROOT
    out = []
    era = [aidlc_row(d) for _, d in registered_era_details()]
    if len(era) != 34 or len({r[0] for r in era}) != 34:
        out.append("registered era does not hold 34 distinct items: %d" % len(era))
    if hashlib.sha256(json.dumps(era, separators=(",", ":")).encode()).hexdigest() != golden_sha256:
        out.append("registered revisions differ from the golden")
    cur_details = []
    for f in sorted(glob.glob(os.path.join(str(REPO_ROOT), "data", "site-data", "updates", "*.json"))):
        with open(f, encoding="utf-8") as fh:
            cur_details.append(json.load(fh))
    cur = [aidlc_row(d) for d in cur_details]
    if [r[:3] for r in cur] != [r[:3] for r in era]:
        out.append("ids, URLs or canonical keys changed")
    for c, e, d in zip(cur, era, cur_details):
        if c[3] != e[3] and (d["record"].get("supersedes_content_sha256") != e[3] or (d["record"].get("approval") or {}).get("approval_ref") != PC.MERGE_REF):
            out.append("%s: content hash changed without a superseding merge-gated update" % c[0])
    out.extend(data_changes_beyond_content_updates())
    return out
