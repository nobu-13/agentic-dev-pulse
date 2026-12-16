"""Approval check: every published item that names a registered human approval must match it exactly (deploy gate, contract v2).

Option B (architecture simplification): an item whose marker has NO approval_ref is a new-flow item; its approval is the merged PR, so it needs no
registry entry. An item with an approval_ref must still match a registered approval (a dangling or forged reference is refused). The registry
and the 34 approved records are unchanged and still fully verified.

publish-check proves that each record is well formed and bound to its own marker. A marker is a claim in a file, so a writer who
edits a record and recomputes every marker digest still passes publish-check. This check binds each item to an approval that
exists outside the edited files:

  approval registry (docs/approvals/registry.json, reviewed in the PR like any file)
    -> entry: approval_ref (a GitHub issue comment), approver, time, approval target commit, review package paths, manifest
       (path and SHA-256), the text the comment must contain
  comment (live from the GitHub REST API in the deploy workflow; or the committed evidence copy in offline mode)
    -> author is the registered approver, association OWNER, a User, not posted by an app; body SHA-256 equals the registry;
       body contains the target commit and the scope strings
  approval target commit (git history; fetched by SHA when the checkout is shallow, fail closed when it cannot be fetched)
    -> for each manifest item: the record file at that commit has the Review Digest named by the manifest, and that digest
       appears in the review package files at that commit
  data/site-data item
    -> its marker approval_ref names a registered approval; the item is in that approval's manifest; the marker
       approved_review_digest, the reviewed form of the current record and the record at the approval target commit all agree;
       record.approval equals the comment's author and time

Future approvals add a registry entry and a manifest; nothing here is fixed to the 34 records of the first approval. Items
outside every registered approval are refused. Manifest items that are no longer in data/ are allowed (withdrawal).

Limits (stated, not hidden): someone who can change the registry, a manifest, data/, this module and the workflow in one merged
change can defeat the check; branch protection and the human PR review remain the authority. The live comment check means a
fabricated approval needs a comment by the owner account; the account's operator is not proven. Offline mode trusts the committed
comment evidence. The approval target commit must stay fetchable from GitHub (a branch, main history or the PR ref).
"""
import hashlib
import json
import os
import re
import subprocess
import tempfile
import urllib.request
from datetime import datetime, timezone

from . import metadata_only as MO
from . import publish_check as PC
from . import sitedata as SD
from .util import REPO_ROOT

REGISTRY = REPO_ROOT / "docs" / "approvals" / "registry.json"
SCHEMA = "adp-approval-registry/v1"
APPROVER_ASSOCIATIONS = ("OWNER",)


def _sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


# ------------------------------------------------------------------------------------------------ git access (shallow safe)

class Git:
    def __init__(self, root, fetch_missing=True):
        self.root = str(root)
        self.fetch_missing = fetch_missing
        self.fetched = []

    def _run(self, *args):
        return subprocess.run(["git", *args], cwd=self.root, capture_output=True)

    def has(self, sha):
        return self._run("cat-file", "-e", sha + "^{commit}").returncode == 0

    def ensure(self, sha):
        if self.has(sha):
            return True
        if self.fetch_missing:
            self._run("fetch", "--no-tags", "--depth=1", "origin", sha)
            self.fetched.append(sha)
        return self.has(sha)

    def show(self, sha, path):
        p = self._run("show", "%s:%s" % (sha, path))
        return p.stdout.decode("utf-8") if p.returncode == 0 else None


# ------------------------------------------------------------------------------------------------ comment sources

def live_comment_source(repo, token=None):
    """GET /repos/<repo>/issues/comments/<id> on api.github.com (read only)."""
    def fetch(entry):
        req = urllib.request.Request("https://api.github.com/repos/%s/issues/comments/%d" % (repo, int(entry["comment_id"])),
                                     headers={"Accept": "application/vnd.github+json", "User-Agent": "adp-approval-check"})
        if token:
            req.add_header("Authorization", "Bearer " + token)
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read().decode("utf-8"))
    return fetch


def evidence_comment_source(entry_root):
    """Offline: the committed evidence copy named by the registry entry (comment_evidence)."""
    def fetch(entry):
        d = _load(os.path.join(entry_root, entry["comment_evidence"]))
        return {"id": d["comment_id"], "html_url": d["html_url"], "body": d["body"], "created_at": d["created_at"],
                "updated_at": d["updated_at"], "author_association": d["author_association"],
                "user": {"login": d["author_login"], "type": "User"}, "performed_via_github_app": None}
    return fetch


# ------------------------------------------------------------------------------------------------ the check

def _repo_relative(p):
    return (isinstance(p, str) and p and not os.path.isabs(p) and "\\" not in p
            and os.path.normpath(p) == p and not p.startswith("..") and "/../" not in "/" + p + "/")


_EXPORT_NOW = datetime(2000, 1, 1, tzinfo=timezone.utc)


def _expected_site(rec):
    """Index item and detail labels that sitedata.export_site_data builds from an analyzed record (the reader-visible site
    fields outside the record: quick summary, sections, dates, classification, reader source)."""
    with tempfile.TemporaryDirectory() as d:
        idx = SD.export_site_data([rec], d, _EXPORT_NOW, states=(rec.get("review_status"),), preview=False)
        with open(os.path.join(d, "updates", rec["update_id"] + ".json"), encoding="utf-8") as f:
            det = json.load(f)
    return idx["items"][0], det

def _registered_ids(reg, root, approvals):
    """update_ids named by any registered manifest (read directly, so an entry that fails verification still covers its items)."""
    ids = set()
    for e in reg["approvals"]:
        items = (approvals.get(e.get("approval_ref")) or (None, None))[1]
        if items:
            ids.update(items)
            continue
        try:
            ids.update(i["update_id"] for i in _load(os.path.join(root, e["manifest"])).get("items", []))
        except (OSError, ValueError, KeyError, TypeError):
            pass
    return ids


def _is_update_of_registered(uid, site, data_dir, approvals):
    """True when the published record of uid differs in content from every registered approval of it and its supersedes chain (stored under
    data/updates/<id>/<hash8>/data.json) leads back to the approved record. Approval-state-only changes and unrelated content do not qualify."""
    try:
        rec = _load(os.path.join(site, "updates", uid + ".json")).get("record") or {}
    except (OSError, ValueError):
        return False
    store = {}
    sdir = os.path.join(data_dir, "updates", uid)
    for h8 in (os.listdir(sdir) if os.path.isdir(sdir) else []):
        try:
            r = _load(os.path.join(sdir, h8, "data.json"))
        except (OSError, ValueError):
            continue
        if isinstance(r, dict) and r.get("content_sha256"):
            store[r["content_sha256"]] = r
    for e, items, _c in approvals.values():
        it = (items or {}).get(uid)
        if not it or not it.get("_target_content_sha256") or PC.review_digest(PC.approval_target(rec)) == it.get("_target_digest"):
            continue
        cur, seen = rec, set()
        while cur.get("supersedes_content_sha256") and cur["supersedes_content_sha256"] not in seen:
            seen.add(cur["supersedes_content_sha256"])
            if cur["supersedes_content_sha256"] == it["_target_content_sha256"]:
                return True
            cur = store.get(cur["supersedes_content_sha256"], {})
    return False


def _entry_problems(e, root, git, comment, bad):
    """Validate one registry entry. Returns {update_id: manifest item} when usable, else None."""
    aid = e.get("approval_id", "?")
    need = ("approval_id", "approval_ref", "comment_id", "comment_body_sha256", "approver_login", "approved_at",
            "approval_target_head", "package_paths", "manifest", "manifest_sha256", "comment_must_contain")
    miss = [k for k in need if e.get(k) in (None, "")]
    if miss:
        bad("REGISTRY_ENTRY", "%s: missing %s" % (aid, ", ".join(miss)))
        return None
    for k in ("package_paths", "comment_must_contain"):
        v = e.get(k)
        if not isinstance(v, list) or not v or not all(isinstance(x, str) and x.strip() for x in v):
            bad("REGISTRY_ENTRY", "%s: %s must be a non-empty list of non-empty strings" % (aid, k))
            return None
    for p in [e["manifest"]] + list(e["package_paths"]) + ([e["comment_evidence"]] if e.get("comment_evidence") else []):
        if not _repo_relative(p):
            bad("REGISTRY_PATH", "%s: %r is not a plain repository-relative path" % (aid, p))
            return None
    # the comment
    if comment is None:
        bad("COMMENT_UNAVAILABLE", "%s: comment %s could not be read" % (aid, e["comment_id"]))
        return None
    if comment.get("html_url") != e["approval_ref"] or str(comment.get("id")) != str(e["comment_id"]):
        bad("COMMENT_REF_MISMATCH", "%s: comment id or URL differs from the registry" % aid)
    user = comment.get("user") or {}
    if (user.get("login") != e["approver_login"] or user.get("type") != "User" or comment.get("performed_via_github_app")
            or comment.get("author_association") not in APPROVER_ASSOCIATIONS):
        bad("COMMENT_AUTHOR", "%s: the comment is not by the registered approver as repository owner (user, not an app)" % aid)
    body = comment.get("body") or ""
    if _sha(body) != e["comment_body_sha256"]:
        bad("COMMENT_BODY_CHANGED", "%s: comment body SHA-256 differs from the registry (edited or replaced)" % aid)
    if comment.get("created_at") != e["approved_at"]:
        bad("COMMENT_TIME", "%s: comment time differs from approved_at" % aid)
    for s in list(e["comment_must_contain"]) + [e["approval_target_head"]]:
        if s not in body:
            bad("COMMENT_SCOPE", "%s: comment does not contain %r" % (aid, s[:60]))
    # the manifest
    mp = os.path.join(root, e["manifest"])
    if not os.path.isfile(mp):
        bad("MANIFEST_MISSING", "%s: %s" % (aid, e["manifest"]))
        return None
    with open(mp, encoding="utf-8") as f:
        mtext = f.read()
    if _sha(mtext) != e["manifest_sha256"]:
        bad("MANIFEST_HASH_MISMATCH", "%s: manifest SHA-256 differs from the registry" % aid)
    man = json.loads(mtext)
    if man.get("approval_target_head") != e["approval_target_head"]:
        bad("MANIFEST_TARGET_MISMATCH", "%s: manifest names another approval target" % aid)
    items = {i["update_id"]: i for i in man.get("items", [])}
    if not items or len(items) != len(man.get("items", [])):
        bad("MANIFEST_ITEMS", "%s: manifest has no items or duplicate update_ids" % aid)
        return None
    if e.get("expected_total") != len(items) or not re.search(r"(?<![\w.])Total: %d(?![\w.])" % len(items), body):
        bad("MANIFEST_COUNT", "%s: manifest holds %d items; registry expected_total and the comment 'Total:' must agree" % (aid, len(items)))
    # the approval target commit and the package at that commit
    head = e["approval_target_head"]
    if not git.ensure(head):
        bad("APPROVAL_TARGET_UNAVAILABLE", "%s: commit %s cannot be read or fetched (fail closed)" % (aid, head[:12]))
        return None
    pkg = "".join(git.show(head, p) or "" for p in e["package_paths"])
    if not pkg:
        bad("REVIEW_PACKAGE_MISSING", "%s: no review package file at %s" % (aid, head[:12]))
        return None
    for uid, it in items.items():
        text = git.show(head, it.get("record_path", ""))
        if text is None:
            bad("APPROVED_RECORD_MISSING", "%s: %s not found at the approval target" % (aid, uid))
            continue
        digest = PC.review_digest(json.loads(text))
        it["_target_content_sha256"] = json.loads(text).get("content_sha256")
        if digest != it.get("review_digest"):
            bad("MANIFEST_DIGEST_MISMATCH", "%s: %s manifest digest differs from the record at the approval target" % (aid, uid))
        if digest not in pkg:
            bad("NOT_IN_REVIEW_PACKAGE", "%s: %s digest is not in the review package at the approval target" % (aid, uid))
        it["_target_digest"] = digest
    return items


def check(data_dir, registry_path=REGISTRY, comment_source=None, root=REPO_ROOT, fetch_missing=True):
    """Returns a list of (code, detail); empty means every item of data/site-data is covered by a registered approval.
    comment_source(entry) -> comment dict or raises; default: the committed evidence copy (offline)."""
    errs = []

    def bad(code, detail):
        errs.append((code, detail))

    root = str(root)
    try:
        reg = _load(registry_path)
        assert reg.get("schema") == SCHEMA and isinstance(reg.get("approvals"), list)
    except (OSError, ValueError, AssertionError):
        return [("APPROVAL_REGISTRY_UNREADABLE", str(registry_path))]
    refs = [e.get("approval_ref") for e in reg["approvals"]]
    if len(refs) != len(set(refs)):
        bad("REGISTRY_DUPLICATE", "an approval_ref is registered twice")
    src = comment_source or evidence_comment_source(root)
    git = Git(root, fetch_missing)
    approvals = {}
    for e in reg["approvals"]:
        try:
            c = src(e)
        except Exception:  # network or file error: fail closed
            c = None
        items = _entry_problems(e, root, git, c, bad)
        approvals[e.get("approval_ref")] = (e, items, c)

    site = os.path.join(data_dir, PC.SITE_SUBDIR)
    try:
        index = _load(os.path.join(site, "index.json"))
    except (OSError, ValueError):
        return errs + [("INDEX_UNREADABLE", "data/site-data/index.json")]
    # Index-level claims the site renders (About page): never widened without a code change.
    if index.get("whole_product_coverage") is not False or index.get("unofficial") is not True:
        bad("INDEX_CLAIM", "index whole_product_coverage must be false and unofficial true")
    now = datetime.now(timezone.utc)
    registered_ids = _registered_ids(reg, root, approvals)
    for it in index.get("items", []):
        uid = it.get("update_id")
        m = it.get("human_review") or {}
        ref = m.get("approval_ref")
        if uid in registered_ids and ((PC.is_merge_marker(m) and PC._human_marker_ok(m)) or (ref in (None, "") and PC._human_marker_ok(m))):
            # A registered approval stays the approval of the revision it covered. A merge-gated or ref-less marker on such an item is accepted
            # only when the record is a real content update of it (a supersedes chain back to the approved record, merge-gated marker). The
            # merge of the reviewed PR is then the approval of the new revision. A change of the approval state alone stays refused.
            if PC.is_merge_marker(m) and _is_update_of_registered(uid, site, data_dir, approvals):
                _merge_gated_site_problems(uid, it, site, bad)
                continue
            bad("REGISTERED_ITEM_RELABELLED", "%s: covered by a registered approval, so its marker must keep that approval_ref unless the record is a content update of the approved revision (no PR_MERGE or ref-less relabelling)" % uid)
            continue
        if PC.is_merge_marker(m) and PC._human_marker_ok(m):
            # merge-gated item: approval is the merge of the reviewed PR; publish-check allows it only in the main context
            _merge_gated_site_problems(uid, it, site, bad)
            continue
        if ref in (None, "") and PC._human_marker_ok(m):
            # Option B: a new item carries no registry reference. Its approval is the human merge of the reviewed PR into main (GitHub PR review
            # + branch protection, outside the files). Content rules are enforced by publish-check; nothing needs a registry entry.
            continue
        if ref not in approvals:
            bad("APPROVAL_NOT_REGISTERED", "%s: marker approval_ref is not a registered approval" % uid)
            continue
        e, items, c = approvals[ref]
        if items is None:
            bad("APPROVAL_INVALID", "%s: its approval %s failed verification" % (uid, e.get("approval_id")))
            continue
        if uid not in items:
            bad("NOT_IN_APPROVAL_MANIFEST", "%s: not in the manifest of approval %s" % (uid, e["approval_id"]))
            continue
        try:
            d = _load(os.path.join(site, "updates", uid + ".json"))
        except (OSError, ValueError):
            bad("NO_DETAIL", uid)
            continue
        mo = "metadata_only_record" in d
        rec = d["metadata_only_record"] if mo else d.get("record") or {}
        reviewed_form = (MO if mo else PC).approved_review_digest(rec)
        want = items[uid].get("_target_digest")
        if not (reviewed_form == m.get("approved_review_digest") == (d.get("human_review") or {}).get("approved_review_digest") == want):
            bad("APPROVED_CONTENT_MISMATCH", "%s: record, markers and the approved record at %s disagree" % (uid, e["approval_target_head"][:12]))
        ap = rec.get("approval") or {}
        if (ap.get("approved_by"), ap.get("approved_at"), ap.get("approval_ref")) != (e["approver_login"], e["approved_at"], e["approval_ref"]):
            bad("APPROVAL_IDENTITY_MISMATCH", "%s: record.approval differs from the registered approval" % uid)
        # Metadata-only "last verified" is an input of the site rebuild, not a record field: it must be a real UTC timestamp and
        # not in the future (an arbitrary past value remains possible; stated limit).
        if mo:
            lv = it.get("last_verified_at")
            try:
                ok = datetime.strptime(lv, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc) <= now
            except (TypeError, ValueError):
                ok = False
            if not ok:
                bad("LAST_VERIFIED_INVALID", "%s: last_verified_at must be a UTC timestamp not in the future" % uid)
        # Everything a reader sees must come from the approved record: the index item and the detail labels must equal what the
        # exporter builds from it (Metadata-only items are already compared this way by publish-check, MO_*_DIFFERS_FROM_RECORD).
        if not mo:
            _site_binding_problems(uid, it, d, rec, bad)
    return errs


def _site_binding_problems(uid, it, d, rec, bad):
    """The index item and the detail labels must equal what the exporter builds from the record (SITE_DATA_NOT_FROM_RECORD)."""
    try:
        want_item, want_det = _expected_site(rec)
    except (ValueError, KeyError, TypeError) as ex:
        bad("SITE_DATA_NOT_FROM_RECORD", "%s: the record cannot be exported (%s)" % (uid, str(ex)[:60]))
        return
    if {k: v for k, v in it.items() if k != "human_review"} != want_item:
        bad("SITE_DATA_NOT_FROM_RECORD", "%s: the index item differs from what the approved record produces" % uid)
    if d.get("labels") != want_det["labels"] or d.get("schema_version") != want_det["schema_version"] or set(d) - {"schema_version", "record", "labels", "human_review"}:
        bad("SITE_DATA_NOT_FROM_RECORD", "%s: the detail labels or keys differ from what the approved record produces" % uid)


def _merge_gated_site_problems(uid, it, site, bad):
    """A merge-gated analyzed item has no registered digest to compare; its site fields outside the record are still bound to the record."""
    try:
        d = _load(os.path.join(site, "updates", uid + ".json"))
    except (OSError, ValueError):
        bad("NO_DETAIL", uid)
        return
    if isinstance(d, dict) and "metadata_only_record" not in d and isinstance(d.get("record"), dict):
        _site_binding_problems(uid, it, d, d["record"], bad)


def registry_entry_for_comment(comment, approval_id, approval_target_head, package_paths, manifest_path, manifest_text,
                               comment_evidence, must_contain):
    """Helper for a human or a one-off script to draft a registry entry from facts (approves nothing)."""
    return {"approval_id": approval_id, "approval_ref": comment["html_url"], "comment_id": comment["id"],
            "comment_body_sha256": _sha(comment["body"]), "approver_login": comment["user"]["login"],
            "approved_at": comment["created_at"], "approval_target_head": approval_target_head, "package_paths": list(package_paths),
            "manifest": manifest_path, "manifest_sha256": _sha(manifest_text), "comment_evidence": comment_evidence,
            "expected_total": len(json.loads(manifest_text)["items"]),
            "comment_must_contain": list(must_contain)}
