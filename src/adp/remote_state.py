"""Published state read from the remote `main` branch through `gh api` REST (GET only, no clone).

The remote is the canonical source of what is already published. Any failure to read it raises
RemoteStateError. Callers must stop the run: a failed read is never the same as "nothing published",
so it can never lead to NO_UPDATES or to duplicate publication.
"""
import base64
import binascii
import json
import re

from .adapters import AdapterError, get_all_pages, pace_client
from .identity import IdentityError, identity_key, published_entry

BRANCH_PREFIX = "adp/"
MAX_RECORD_BLOBS = 5000
_REPO_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
_PATH_RE = re.compile(r"^data/updates/([a-z0-9][a-z0-9._-]{2,119})/([0-9a-f]{8})/data\.json$")


class RemoteStateError(Exception):
    def __init__(self, code, detail=""):
        super().__init__("%s%s" % (code, ": " + detail if detail else ""))
        self.code = code


def select_heads(versions_by_uid):
    """{uid: [record dict, ...]} -> {uid: head record}. The head is the version no other version supersedes.
    An ambiguous or broken chain raises ValueError (fail closed)."""
    out = {}
    for uid, versions in versions_by_uid.items():
        if not versions:
            continue
        superseded = {v.get("supersedes_content_sha256") for v in versions}
        heads = [v for v in versions if v["content_sha256"] not in superseded]
        if len(heads) != 1:
            raise ValueError("published versions of %s do not form one supersedes chain" % uid)
        out[uid] = heads[0]
    return out


def _get_json(client, endpoint, what):
    try:
        pace_client(client)
        resp = client.get(endpoint)
    except AdapterError as e:
        raise RemoteStateError("REMOTE_STATE_READ_FAILED", "%s: %s" % (what, e))
    if resp.status != 200:
        raise RemoteStateError("REMOTE_STATE_READ_FAILED", "%s: HTTP %d" % (what, resp.status))
    try:
        return resp.json()
    except AdapterError:
        raise RemoteStateError("REMOTE_STATE_PARSE_FAILED", what)


def _paged(client, endpoint, what, max_pages):
    try:
        return get_all_pages(client, endpoint, max_pages)
    except AdapterError as e:
        raise RemoteStateError("REMOTE_STATE_READ_FAILED", "%s: %s" % (what, e))


def load_remote_state(client, repo, ref="main", max_pages=20):
    """Returns {"repo","ref","published","chains","open_prs","orphan_branches","duplicate_candidates","counts"}.

    published: {update_id: {"content_sha256", "canonical_key"}} (same shape as pipeline.load_published).
    chains: {update_id: [content_sha256 oldest first]} supersedes history of every published record.
    duplicate_candidates: [[update_id, ...]] sharing one canonical_key. client: GhApiClient-like (GET only).
    """
    if not _REPO_RE.match(repo or "") or not re.match(r"^[A-Za-z0-9._/-]+$", ref or "") or ".." in ref:
        raise RemoteStateError("BAD_REPO_OR_REF")
    tree = _get_json(client, "repos/%s/git/trees/%s?recursive=1" % (repo, ref), "tree")
    if not isinstance(tree, dict) or not isinstance(tree.get("tree"), list):
        raise RemoteStateError("REMOTE_STATE_PARSE_FAILED", "tree shape")
    if tree.get("truncated"):
        raise RemoteStateError("REMOTE_TREE_TRUNCATED")
    entries = []
    for e in tree["tree"]:
        m = _PATH_RE.match(e.get("path", "")) if isinstance(e, dict) else None
        if not m:
            continue
        if e.get("type") != "blob" or e.get("mode") not in ("100644", "100755") or not e.get("sha"):
            raise RemoteStateError("REMOTE_STATE_PARSE_FAILED", "unexpected entry type at %s" % e.get("path"))
        entries.append((m.group(1), m.group(2), e["sha"]))
    if len(entries) > MAX_RECORD_BLOBS:
        raise RemoteStateError("REMOTE_STATE_TOO_LARGE")
    versions = {}
    for uid, h8, sha in entries:
        if not re.match(r"^[0-9a-f]{40}$", sha):
            raise RemoteStateError("REMOTE_STATE_PARSE_FAILED", "blob sha")
        blob = _get_json(client, "repos/%s/git/blobs/%s" % (repo, sha), "record blob")
        try:
            rec = json.loads(base64.b64decode(blob["content"]).decode("utf-8"))
            ch = rec["content_sha256"]
        except (KeyError, TypeError, ValueError, binascii.Error):
            raise RemoteStateError("REMOTE_STATE_PARSE_FAILED", "record %s" % uid)
        if rec.get("update_id") != uid or not isinstance(ch, str) or ch[:8] != h8:
            raise RemoteStateError("REMOTE_STATE_PARSE_FAILED", "record %s does not match its path" % uid)
        versions.setdefault(uid, []).append(rec)
    try:
        heads = select_heads(versions)
    except ValueError as e:
        raise RemoteStateError("SUPERSEDES_CHAIN_BROKEN", str(e))
    try:
        published = {uid: published_entry(h) for uid, h in heads.items()}
    except IdentityError as e:
        raise RemoteStateError("IDENTITY_AMBIGUOUS", str(e))
    chains = {}
    for uid, vs in versions.items():
        by_hash = {v["content_sha256"]: v for v in vs}
        order, cur = [], heads[uid]["content_sha256"]
        while cur in by_hash and cur not in order:
            order.append(cur)
            cur = by_hash[cur].get("supersedes_content_sha256")
        chains[uid] = list(reversed(order))
    by_key = {}
    for uid, v in published.items():
        if v["canonical_key"]:
            by_key.setdefault(identity_key(v["canonical_key"]), []).append(uid)
    dups = sorted(sorted(u) for u in by_key.values() if len(u) > 1)

    prs = _paged(client, "repos/%s/pulls?state=open" % repo, "open pull requests", max_pages)
    open_prs = set()
    for p in prs:
        try:
            ref_name = p["head"]["ref"]
        except (KeyError, TypeError):
            raise RemoteStateError("REMOTE_STATE_PARSE_FAILED", "pull request shape")
        if ref_name.startswith(BRANCH_PREFIX):
            open_prs.add(ref_name)
    branches = _paged(client, "repos/%s/branches" % repo, "branches", max_pages)
    names = set()
    for b in branches:
        try:
            names.add(b["name"])
        except (KeyError, TypeError):
            raise RemoteStateError("REMOTE_STATE_PARSE_FAILED", "branch shape")
    orphans = {n for n in names if n.startswith(BRANCH_PREFIX)} - open_prs
    return {"repo": repo, "ref": ref, "published": published, "chains": chains, "open_prs": open_prs,
            "orphan_branches": orphans, "duplicate_candidates": dups,
            "counts": {"records": len(published), "versions": len(entries), "open_prs": len(open_prs),
                       "orphan_branches": len(orphans), "duplicate_candidate_groups": len(dups)}}
