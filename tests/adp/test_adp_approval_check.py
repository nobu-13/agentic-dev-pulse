"""Deploy gate approval-check (adp.approval_check): every published item must be covered by a registered human approval.

Repository cases run on copies of data/ and of the registry in temp directories; git history and manifests are read from the
repository. Synthetic cases build their own git repositories (future approvals, shallow clones)."""
import hashlib
import json
import os
import re
import shutil
import subprocess

import pytest

from adp import approval_check as AC
from adp import metadata_only as MO
from adp import publish_check as PC
from adp.util import REPO_ROOT, write_json
from adp_helpers import registered_era_data

ROOT = str(REPO_ROOT)
DATA = os.path.join(ROOT, "data")
REG = os.path.join(ROOT, "docs", "approvals", "registry.json")


def rj(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def codes(errs):
    return {c for c, _ in errs}


@pytest.fixture
def data(tmp_path):
    # the registered-approval mechanics are exercised on the data of the registered revision era (adp_helpers.registered_era_data)
    return registered_era_data(tmp_path)


@pytest.fixture
def reg(tmp_path):
    p = tmp_path / "registry.json"
    shutil.copy(REG, p)
    return str(p)


def _first_analyzed(data):
    idx = rj(os.path.join(data, "site-data", "index.json"))
    return next(i["update_id"] for i in idx["items"] if i.get("record_kind") != "METADATA_ONLY")


def _edit_detail_and_index(data, uid, fn_rec, fn_marker):
    p = os.path.join(data, "site-data", "updates", uid + ".json")
    d = rj(p)
    fn_rec(d["record"])
    fn_marker(d["human_review"], d["record"])
    write_json(p, d)
    ip = os.path.join(data, "site-data", "index.json")
    idx = rj(ip)
    for it in idx["items"]:
        if it["update_id"] == uid:
            it["human_review"] = d["human_review"]
    write_json(ip, idx)


# 1. the 34 approved items pass, offline (committed comment evidence) and against the registry
def test_repository_data_passes(tmp_path):
    assert AC.check(DATA) == []
    assert PC.check_published(DATA, merge_context="main") == []
    era = registered_era_data(tmp_path)
    assert AC.check(era) == [] and PC.check_published(era, allow_any_dir=True) == []


# 2. body and every marker digest changed together: publish-check passes, approval-check refuses
def test_body_and_all_marker_digests_recomputed_is_refused(data):
    uid = _first_analyzed(data)

    def rec(r):
        r["summary"]["en"] += " Edited after approval."

    def mark(m, r):
        m.update(reviewed_record_sha256=PC.review_digest(r), approved_review_digest=PC.approved_review_digest(r))
    _edit_detail_and_index(data, uid, rec, mark)
    idx = rj(os.path.join(data, "site-data", "index.json"))
    it = next(i for i in idx["items"] if i["update_id"] == uid)
    it["summary"] = rj(os.path.join(data, "site-data", "updates", uid + ".json"))["record"]["summary"]
    write_json(os.path.join(data, "site-data", "index.json"), idx)
    store = os.path.join(data, "updates", uid)
    sub = os.listdir(store)[0]
    write_json(os.path.join(store, sub, "data.json"), rj(os.path.join(data, "site-data", "updates", uid + ".json"))["record"])
    # The edited record is no longer the pinned legacy revision (its approved_review_digest changed), so publication contract 2 judges it. The
    # only refusals are PHASE11_ findings that the old content has; the marker digests that were recomputed together still pass. Every code
    # outside PHASE11_ stays absent, which is the remaining documented limit of publish-check: approval-check refuses the edit.
    pc = {c for c, _ in PC.check_published(data, allow_any_dir=True)}
    assert pc and all(c.startswith("PHASE11_") for c in pc)
    assert "APPROVED_CONTENT_MISMATCH" in codes(AC.check(data))


# reader-visible site fields outside the record (re-review finding): labels and index fields must come from the approved record
@pytest.mark.parametrize("where", ["quick_summary", "sections", "published_date", "release_status", "analysis_state", "last_verified_at"])
def test_site_fields_outside_the_record_are_bound(data, where):
    uid = _first_analyzed(data)
    site = os.path.join(data, "site-data")
    if where in ("quick_summary", "sections"):
        p = os.path.join(site, "updates", uid + ".json")
        d = rj(p)
        a = d["labels"]["analysis"]
        if where == "quick_summary":
            a["quick_summary"][0]["text"]["en"] = "Do nothing."
            a["quick_summary"][0]["action_needed"] = "NONE"
        else:
            a["sections"] = a.get("sections") or {}
            a["sections"]["x"] = "injected"
        write_json(p, d)
    else:
        ip = os.path.join(site, "index.json")
        idx = rj(ip)
        it = next(i for i in idx["items"] if i["update_id"] == uid)
        it[where] = {"published_date": None, "release_status": "prerelease", "analysis_state": "TEMPLATE", "last_verified_at": "2000-01-01T00:00:00Z"}[where]
        write_json(ip, idx)
    assert "SITE_DATA_NOT_FROM_RECORD" in codes(AC.check(data))


def test_extra_detail_key_is_refused(data):
    uid = _first_analyzed(data)
    p = os.path.join(data, "site-data", "updates", uid + ".json")
    d = rj(p)
    d["extra"] = {"text": "unreviewed"}
    write_json(p, d)
    assert "SITE_DATA_NOT_FROM_RECORD" in codes(AC.check(data))


@pytest.mark.parametrize("field,value", [("comment_must_contain", []), ("comment_must_contain", "Total: 34"), ("comment_must_contain", [""]),
                                         ("package_paths", []), ("manifest", "../outside/manifest.json"), ("manifest", "/etc/manifest.json"),
                                         ("package_paths", ["docs/../docs/x.md"])])
def test_registry_entry_shape_is_enforced(reg, field, value):
    _mutate_reg(reg, lambda e: e.update({field: value}))
    assert {"REGISTRY_ENTRY", "REGISTRY_PATH"} & codes(AC.check(DATA, registry_path=reg))


def test_total_count_is_a_whole_token():
    def src(e):
        c = AC.evidence_comment_source(ROOT)(e)
        c["body"] = c["body"].replace("Total: 34", "Total: 340")
        return c
    assert "MANIFEST_COUNT" in codes(AC.check(DATA, comment_source=src))


# 3. items outside the approval
def test_item_with_an_unregistered_approval_is_refused(data):
    uid = _first_analyzed(data)
    _edit_detail_and_index(data, uid, lambda r: r["approval"].update(approval_ref="https://example.invalid/x"),
                           lambda m, r: m.update(approval_ref="https://example.invalid/x"))
    assert "APPROVAL_NOT_REGISTERED" in codes(AC.check(data))


def test_new_item_without_a_registry_reference_needs_no_registry_entry(data):
    """Option B: merged to main is the approval. The marker keeps reviewer and time but has no approval_ref."""
    uid = _first_analyzed(data)
    _edit_detail_and_index(data, uid, lambda r: r["approval"].pop("approval_ref", None), lambda m, r: m.pop("approval_ref", None))
    site = os.path.join(data, "site-data")
    idx = rj(os.path.join(site, "index.json"))
    for it in idx["items"]:
        if it["update_id"] == uid:
            it["human_review"].pop("approval_ref", None)
    write_json(os.path.join(site, "index.json"), idx)
    assert "APPROVAL_NOT_REGISTERED" not in codes(AC.check(data))


def test_item_not_in_the_manifest_is_refused(data):
    uid = _first_analyzed(data)
    site = os.path.join(data, "site-data")
    d = rj(os.path.join(site, "updates", uid + ".json"))
    d["record"]["update_id"] = uid + "-extra"
    write_json(os.path.join(site, "updates", uid + "-extra.json"), d)
    idx = rj(os.path.join(site, "index.json"))
    idx["items"].append(dict(next(i for i in idx["items"] if i["update_id"] == uid), update_id=uid + "-extra"))
    write_json(os.path.join(site, "index.json"), idx)
    assert "NOT_IN_APPROVAL_MANIFEST" in codes(AC.check(data))


def test_unmarked_item_is_refused(data):
    site = os.path.join(data, "site-data")
    idx = rj(os.path.join(site, "index.json"))
    del idx["items"][0]["human_review"]
    write_json(os.path.join(site, "index.json"), idx)
    assert "APPROVAL_NOT_REGISTERED" in codes(AC.check(data))


# 4. missing or altered approval evidence
def test_missing_registry_is_refused(tmp_path):
    assert codes(AC.check(DATA, registry_path=str(tmp_path / "none.json"))) == {"APPROVAL_REGISTRY_UNREADABLE"}


def _mutate_reg(reg, fn):
    r = rj(reg)
    fn(r["approvals"][0])
    write_json(reg, r)
    return reg


def test_missing_manifest_is_refused(reg):
    _mutate_reg(reg, lambda e: e.update(manifest="docs/evidence/none/approval-manifest.json"))
    assert {"MANIFEST_MISSING", "APPROVAL_INVALID"} <= codes(AC.check(DATA, registry_path=reg))


def test_missing_comment_evidence_is_refused(reg):
    _mutate_reg(reg, lambda e: e.update(comment_evidence="docs/evidence/none/approval-comment.json"))
    assert {"COMMENT_UNAVAILABLE", "APPROVAL_INVALID"} <= codes(AC.check(DATA, registry_path=reg))


def test_manifest_hash_pinned_by_the_registry(reg, tmp_path):
    e = rj(reg)["approvals"][0]
    man = rj(os.path.join(ROOT, e["manifest"]))
    man["items"][0]["review_digest"] = "0" * 64
    rel = "site/dist-test/tampered-approval-manifest-%d.json" % os.getpid()  # git-ignored, removed below
    p = REPO_ROOT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(man), encoding="utf-8")
    try:
        _mutate_reg(reg, lambda x: x.update(manifest=rel))
        assert "MANIFEST_HASH_MISMATCH" in codes(AC.check(DATA, registry_path=reg))
        # the writer also updates the pinned hash: the record at the approval target commit still disagrees
        _mutate_reg(reg, lambda x: x.update(manifest_sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
        got = codes(AC.check(DATA, registry_path=reg))
        assert "MANIFEST_HASH_MISMATCH" not in got and "MANIFEST_DIGEST_MISMATCH" in got
    finally:
        p.unlink()


def test_replaced_approval_reference_is_refused(reg):
    """The contract approval comment is a real owner comment, but it does not name the commit, the counts or the scope."""
    c = rj(os.path.join(ROOT, "docs/evidence/phase-1/approved-content-registration/closure/contract-approval-comment.json"))
    _mutate_reg(reg, lambda e: e.update(comment_id=c["comment_id"], comment_body_sha256=c["body_sha256"],
                                        comment_evidence="docs/evidence/phase-1/approved-content-registration/closure/contract-approval-comment.json"))
    got = codes(AC.check(DATA, registry_path=reg))
    assert {"COMMENT_REF_MISMATCH", "COMMENT_SCOPE", "COMMENT_TIME", "MANIFEST_COUNT"} <= got


def test_edited_comment_body_is_refused(reg):
    _mutate_reg(reg, lambda e: e.update(comment_body_sha256="0" * 64))
    assert "COMMENT_BODY_CHANGED" in codes(AC.check(DATA, registry_path=reg))


def test_comment_by_another_account_is_refused():
    def src(e):
        c = AC.evidence_comment_source(ROOT)(e)
        c["user"] = {"login": "someone-else", "type": "User"}
        c["author_association"] = "CONTRIBUTOR"
        return c
    assert "COMMENT_AUTHOR" in codes(AC.check(DATA, comment_source=src))


def test_comment_source_failure_fails_closed():
    def src(e):
        raise OSError("network down")
    assert {"COMMENT_UNAVAILABLE", "APPROVAL_INVALID"} <= codes(AC.check(DATA, comment_source=src))


# 5. the deploy workflow cannot reach build or upload when the check fails
def test_deploy_workflow_runs_approval_check_before_build_and_upload():
    t = (REPO_ROOT / ".github" / "workflows" / "deploy-pages.yml").read_text(encoding="utf-8")
    body = "\n".join(ln for ln in t.splitlines() if not ln.strip().startswith("#"))
    steps = re.split(r"\n\s+- ", body.split("steps:", 1)[1].split("\n  deploy:", 1)[0])
    names = [s.strip() for s in steps]
    i_pub = next(i for i, s in enumerate(names) if "adp.cli publish-check" in s)
    i_app = next(i for i, s in enumerate(names) if "adp.cli approval-check --live" in s)
    i_build = next(i for i, s in enumerate(names) if "npm run build" in s)
    i_up = next(i for i, s in enumerate(names) if "upload-pages-artifact" in s)
    i_ci = next(i for i, s in enumerate(names) if "npm ci" in s)
    assert i_pub < i_app < i_ci < i_build < i_up
    assert "continue-on-error" not in body and "|| true" not in body
    assert "if:" not in names[i_app]
    assert re.search(r"deploy:\n(?:.*\n)*?\s+needs: build", body)
    assert "pull-requests: read" in body and "write" not in body.split("  deploy:")[0].split("permissions:", 2)[-1]


def test_cli_exit_code_is_nonzero_on_failure(tmp_path, monkeypatch):
    from adp import cli
    monkeypatch.setattr(AC, "REGISTRY", str(tmp_path / "missing.json"))
    assert cli.main(["approval-check"]) == 1
    monkeypatch.setattr(AC, "REGISTRY", REG)
    assert cli.main(["approval-check"]) == 0


# 6. synthetic fixture: future approvals, unapproved additions, shallow checkout
def _git(cwd, *args):
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


def _rec(uid, text):
    """A minimal Metadata-only-shaped record (approval_check compares digests only; publish-check is not the subject here)."""
    r = {"update_id": uid, "version": uid, "review_status": "REVIEW_REQUIRED", "reason": text}
    r["content_sha256"] = MO.content_hash(r)
    return r


def _approve(rec, ref, who, at):
    r = dict(rec, review_status="APPROVED", approval={"approved_by": who, "approved_at": at, "approval_ref": ref})
    r["content_sha256"] = MO.content_hash(r)
    m = {"decision": "APPROVED", "reviewed_by": who, "reviewed_at": at, "approval_ref": ref, "approved_review_digest": MO.approved_review_digest(r)}
    return r, m


@pytest.fixture
def synth(tmp_path):
    repo = tmp_path / "origin"
    repo.mkdir()
    _git(repo, "init", "-q", "-b", "main")
    _git(repo, "config", "user.email", "t@example.invalid")
    _git(repo, "config", "user.name", "t")
    _git(repo, "config", "uploadpack.allowAnySHA1InWant", "true")
    heads, approvals = [], []
    for n, uids in ((1, ["x-1", "x-2"]), (2, ["y-1"])):
        cand = repo / "cand" / str(n)
        cand.mkdir(parents=True)
        items = []
        for u in uids:
            r = _rec(u, "text of %s" % u)
            (cand / (u + ".json")).write_text(json.dumps(r), encoding="utf-8")
            items.append({"update_id": u, "record_path": "cand/%d/%s.json" % (n, u), "review_digest": PC.review_digest(r)})
        (cand / "package.md").write_text("\n".join(i["review_digest"] for i in items), encoding="utf-8")
        _git(repo, "add", "-A")
        _git(repo, "commit", "-q", "-m", "package %d" % n)
        head = _git(repo, "rev-parse", "HEAD")
        heads.append(head)
        man = {"approval_target_head": head, "items": items}
        approvals.append((n, head, man))
    # registry, manifests, comments and data in a later commit (as a merged PR would hold them)
    comments, entries = {}, []
    site = repo / "data" / "site-data"
    (site / "updates").mkdir(parents=True)
    index_items = []
    for n, head, man in approvals:
        mp = "approvals/manifest-%d.json" % n
        (repo / "approvals").mkdir(exist_ok=True)
        mtext = json.dumps(man)
        (repo / mp).write_text(mtext, encoding="utf-8")
        ref = "https://github.com/o/r/pull/1#issuecomment-%d" % n
        body = "Approve. Approved Review Target Commit: %s\nTotal: %d\n" % (head, len(man["items"]))
        at = "2030-01-0%dT00:00:00Z" % n
        comments[n] = {"id": n, "html_url": ref, "body": body, "created_at": at, "updated_at": at, "author_association": "OWNER",
                       "user": {"login": "owner", "type": "User"}, "performed_via_github_app": None}
        entries.append(AC.registry_entry_for_comment(comments[n], "a%d" % n, head, ["cand/%d/package.md" % n], mp, mtext, None, ["Approve."]))
        for it in man["items"]:
            r, m = _approve(json.loads((repo / it["record_path"]).read_text()), ref, "owner", at)
            (site / "updates" / (it["update_id"] + ".json")).write_text(json.dumps({"metadata_only_record": r, "human_review": m}), encoding="utf-8")
            index_items.append({"update_id": it["update_id"], "human_review": m, "last_verified_at": "2026-01-01T00:00:00Z"})
    (site / "index.json").write_text(json.dumps({"whole_product_coverage": False, "unofficial": True, "items": index_items}), encoding="utf-8")
    (repo / "approvals" / "registry.json").write_text(json.dumps({"schema": AC.SCHEMA, "approvals": entries}), encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "registration")
    by_id = {c["id"]: c for c in comments.values()}
    return {"repo": str(repo), "src": lambda e: by_id[int(e["comment_id"])], "tmp": tmp_path}


def _synth_check(s, root=None, **kw):
    root = root or s["repo"]
    return AC.check(os.path.join(root, "data"), os.path.join(root, "approvals", "registry.json"), comment_source=s["src"], root=root, **kw)


def test_synthetic_two_approvals_pass(synth):
    assert _synth_check(synth) == []


def test_synthetic_unapproved_addition_is_refused(synth):
    site = os.path.join(synth["repo"], "data", "site-data")
    r, m = _approve(_rec("z-1", "never approved"), "https://github.com/o/r/pull/1#issuecomment-1", "owner", "2030-01-01T00:00:00Z")
    write_json(os.path.join(site, "updates", "z-1.json"), {"metadata_only_record": r, "human_review": m})
    idx = rj(os.path.join(site, "index.json"))
    idx["items"].append({"update_id": "z-1", "human_review": m, "last_verified_at": "2026-01-01T00:00:00Z"})
    write_json(os.path.join(site, "index.json"), idx)
    assert "NOT_IN_APPROVAL_MANIFEST" in codes(_synth_check(synth))


def test_synthetic_withdrawn_item_is_allowed(synth):
    site = os.path.join(synth["repo"], "data", "site-data")
    idx = rj(os.path.join(site, "index.json"))
    idx["items"] = [i for i in idx["items"] if i["update_id"] != "x-2"]
    write_json(os.path.join(site, "index.json"), idx)
    assert _synth_check(synth) == []


def test_synthetic_shallow_clone_fetches_the_approval_target(synth):
    clone = os.path.join(synth["tmp"], "shallow")
    _git(synth["tmp"], "clone", "-q", "--depth", "1", "file://" + synth["repo"], clone)
    heads = [e["approval_target_head"] for e in rj(os.path.join(clone, "approvals", "registry.json"))["approvals"]]
    g = AC.Git(clone, fetch_missing=False)
    assert not any(g.has(h) for h in heads)  # really shallow
    assert codes(_synth_check(synth, root=clone, fetch_missing=False)) >= {"APPROVAL_TARGET_UNAVAILABLE"}  # fail closed
    assert _synth_check(synth, root=clone) == []  # fetched by SHA, then verified


def test_synthetic_shallow_clone_without_origin_fails_closed(synth):
    clone = os.path.join(synth["tmp"], "shallow2")
    _git(synth["tmp"], "clone", "-q", "--depth", "1", "file://" + synth["repo"], clone)
    _git(clone, "remote", "remove", "origin")
    assert "APPROVAL_TARGET_UNAVAILABLE" in codes(_synth_check(synth, root=clone))


# second re-review: Metadata-only "last verified", index claims, and a synthetic analyzed future approval
def _first_mo(data):
    idx = rj(os.path.join(data, "site-data", "index.json"))
    return next(i["update_id"] for i in idx["items"] if i.get("record_kind") == "METADATA_ONLY")


@pytest.mark.parametrize("value", ["2099-12-31T00:00:00Z", "yesterday", None])
def test_metadata_only_last_verified_must_be_a_past_timestamp(data, value):
    uid = _first_mo(data)
    site = os.path.join(data, "site-data")
    ip = os.path.join(site, "index.json")
    idx = rj(ip)
    next(i for i in idx["items"] if i["update_id"] == uid)["last_verified_at"] = value
    write_json(ip, idx)
    p = os.path.join(site, "updates", uid + ".json")
    d = rj(p)
    d["record"]["retrieved_at"] = value
    write_json(p, d)
    assert "LAST_VERIFIED_INVALID" in codes(AC.check(data))


@pytest.mark.parametrize("field,value", [("whole_product_coverage", True), ("unofficial", False)])
def test_index_claims_are_pinned(data, field, value):
    ip = os.path.join(data, "site-data", "index.json")
    idx = rj(ip)
    idx[field] = value
    write_json(ip, idx)
    assert "INDEX_CLAIM" in codes(AC.check(data))


def test_synthetic_future_analyzed_approval(tmp_path):
    """A later approval of an analyzed (v2) record passes through the registry, and its site fields are bound too."""
    from adp import sitedata as SD
    repo = tmp_path / "origin"
    repo.mkdir()
    _git(repo, "init", "-q", "-b", "main")
    _git(repo, "config", "user.email", "t@example.invalid")
    _git(repo, "config", "user.name", "t")
    base = rj(os.path.join(ROOT, "docs/evidence/phase-1/integrated-content-improvement/candidates/v2.12.0/record.json"))
    (repo / "cand").mkdir()
    (repo / "cand" / "r.json").write_text(json.dumps(base), encoding="utf-8")
    dig = PC.review_digest(base)
    (repo / "cand" / "package.md").write_text(dig, encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "package")
    head = _git(repo, "rev-parse", "HEAD")
    man = {"approval_target_head": head, "items": [{"update_id": base["update_id"], "record_path": "cand/r.json", "review_digest": dig}]}
    (repo / "approvals").mkdir()
    mtext = json.dumps(man)
    (repo / "approvals" / "m.json").write_text(mtext, encoding="utf-8")
    ref, at = "https://github.com/o/r/pull/9#issuecomment-9", "2030-02-01T00:00:00Z"
    comment = {"id": 9, "html_url": ref, "body": "Approve. %s\nTotal: 1\n" % head, "created_at": at, "updated_at": at,
               "author_association": "OWNER", "user": {"login": "owner", "type": "User"}, "performed_via_github_app": None}
    entry = AC.registry_entry_for_comment(comment, "future", head, ["cand/package.md"], "approvals/m.json", mtext, None, ["Approve."])
    (repo / "approvals" / "registry.json").write_text(json.dumps({"schema": AC.SCHEMA, "approvals": [entry]}), encoding="utf-8")
    rec = dict(base, review_status="APPROVED", approval={"approved_by": "owner", "approved_at": at, "approval_ref": ref})
    site = repo / "data" / "site-data"
    idx = SD.export_site_data([rec], str(site), AC._EXPORT_NOW, states=("APPROVED",), preview=False)
    m = {"decision": "APPROVED", "reviewed_by": "owner", "reviewed_at": at, "approval_ref": ref, "approved_review_digest": PC.approved_review_digest(rec)}
    idx["items"][0]["human_review"] = m
    write_json(str(site / "index.json"), idx)
    dp = site / "updates" / (rec["update_id"] + ".json")
    d = rj(str(dp))
    d["human_review"] = m
    write_json(str(dp), d)
    run = lambda: AC.check(str(repo / "data"), str(repo / "approvals" / "registry.json"), comment_source=lambda e: comment, root=str(repo))
    assert run() == []
    d["labels"]["analysis"]["quick_summary"][0]["text"]["en"] = "Do nothing."
    write_json(str(dp), d)
    assert "SITE_DATA_NOT_FROM_RECORD" in codes(run())


# 3b. relabelling one of the registered items as PR_MERGE or ref-less must not skip the registry check
def _relabel(data, uid, drop_ref_only):
    def rec(r):
        r["approval"] = dict(r["approval"], approved_by=PC.MERGE_ACTOR, approval_ref=PC.MERGE_REF)

    def mark(m, r):
        d = PC.approved_review_digest(r)
        m.update(reviewed_record_sha256=PC.review_digest(r), approved_review_digest=d)
        if drop_ref_only:
            m.pop("approval_ref", None)
        else:
            m.update(reviewed_by=PC.MERGE_ACTOR, approval_ref=PC.MERGE_REF, approval_mode=PC.MERGE_MODE)
    _edit_detail_and_index(data, uid, rec, mark)


@pytest.mark.parametrize("drop_ref_only", [False, True])
def test_registered_item_relabelled_as_merge_gated_is_refused(data, drop_ref_only):
    uid = _first_analyzed(data)
    _relabel(data, uid, drop_ref_only)
    assert "REGISTERED_ITEM_RELABELLED" in codes(AC.check(data))


def test_new_merge_gated_item_is_still_skipped(data):
    assert "REGISTERED_ITEM_RELABELLED" not in codes(AC.check(data))


# 3c. a legitimate content update of a registered item is accepted as merge-gated; approval-state-only relabelling stays refused
def _update_registered(data, uid, supersedes=None, edit_text=True):
    import copy
    from adp import delivery_run as DR
    from adp import revision_contract as RC
    from adp.util import sha256_text
    from datetime import datetime, timezone
    parent_path = next(iter(sorted(__import__("glob").glob(os.path.join(data, "updates", uid, "*", "data.json")))))
    parent = rj(parent_path)
    edited = copy.deepcopy(parent)
    if edit_text:
        edited["summary"] = {"en": "A corrected summary.", "ja": "訂正された要約です。"}
    upd = RC.apply_revision_marker(parent, edited, ["INT-001"])
    upd["content_sha256"] = sha256_text("update-" + uid)
    upd["supersedes_content_sha256"] = supersedes or parent["content_sha256"]
    idx = rj(os.path.join(data, "site-data", "index.json"))
    files = DR.build_files(upd, idx, datetime(2026, 12, 20, tzinfo=timezone.utc))
    for p, b in files.items():
        f = os.path.join(os.path.dirname(data), p)
        os.makedirs(os.path.dirname(f), exist_ok=True)
        with open(f, "wb") as fh:
            fh.write(b)
    return upd


def test_content_update_of_a_registered_item_is_accepted_and_the_registry_is_unchanged(data, reg):
    uid = _first_analyzed(data)
    before = open(reg, "rb").read()
    _update_registered(data, uid)
    assert AC.check(data) == []
    assert open(reg, "rb").read() == before == open(REG, "rb").read()


def test_update_of_a_registered_item_not_chained_to_the_approved_record_is_refused(data):
    uid = _first_analyzed(data)
    _update_registered(data, uid, supersedes="f" * 64)
    assert "REGISTERED_ITEM_RELABELLED" in codes(AC.check(data))
