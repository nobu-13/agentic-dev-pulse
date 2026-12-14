"""Trust anchor approval (D-004, TDC WP5.2): a protected human approval bound to what was approved.

Before this module an APPROVED anchor passed when its approval fields were non-empty strings. Now status APPROVED is accepted only with:

  docs/governance/trust-anchor-policy.json    who may approve (method, approvers, accounts an agent can use, which never count)
  docs/governance/trust-anchor-approval.json  the facts of one approval: the GitHub pull request review, its body hash, the reviewed commit
                                              and the hashes it binds (anchor, ledger, evidence tree)
  the review itself                           GitHub REST /repos/<repo>/pulls/<n>/reviews/<id> (live) or the committed copy that the
                                              approval file names (offline)

Binding checked here (every value is recomputed, none is trusted):
  - method GITHUB_PR_REVIEW, purpose evidence-trust-anchor, contract adp-evidence-trust-anchor/v1 (a content approval cannot be reused);
  - the reviewer is in policy.approvers and not in policy.agent_accounts, is a User, the review state is APPROVED, and the association is
    OWNER, MEMBER or COLLABORATOR; GitHub itself refuses an approving review by the pull request author (self-approval);
  - review id, URL, body SHA-256, submitted_at and commit_id equal the approval file; the anchor's approval fields equal it too;
  - the body carries the binding block (ADP-TRUST-ANCHOR-APPROVAL v1) with the same reviewed commit, anchor hash, ledger hash, tree;
  - at the reviewed commit: the anchor is a CANDIDATE whose canonical SHA-256 is the bound anchor hash, the ledger file has the bound
    SHA-256, docs/evidence has the bound tree; the current anchor equals that candidate apart from status and approval;
  - the reviewed commit and the anchor's main_commit are ancestors of HEAD, and the reviewed commit is an ancestor of main_commit.

Limits (stated, not hidden): a GitHub account proves the account, not the person. When a human and an agent use the same account (one
token, one login), an approval by that account cannot show that a human acted; such accounts belong in policy.agent_accounts and never
approve. A separate human account with its own second factor (or a signing key the agent cannot use) is the trust boundary. Someone who
can change this module, the policy, the workflow and the ledger in one merged change can still defeat it: required status checks with
the base-branch validator, CODEOWNERS and required reviews are the other half (docs/ops/phase-1.1-tdc/github-protection-proposal.md).
Offline mode trusts the committed review copy; the live mode re-reads it from GitHub.
"""
import hashlib
import json
import re
import urllib.request

POLICY_PATH = "docs/governance/trust-anchor-policy.json"
APPROVAL_PATH = "docs/governance/trust-anchor-approval.json"
POLICY_SCHEMA = "adp-trust-anchor-policy/v1"
APPROVAL_SCHEMA = "adp-trust-anchor-approval/v1"
METHOD = "GITHUB_PR_REVIEW"
PURPOSE = "evidence-trust-anchor"
CONTRACT = "adp-evidence-trust-anchor/v1"
BLOCK_HEAD = "ADP-TRUST-ANCHOR-APPROVAL v1"
ASSOCIATIONS = ("OWNER", "MEMBER", "COLLABORATOR")
HEX40 = re.compile(r"^[0-9a-f]{40}$")
HEX64 = re.compile(r"^[0-9a-f]{64}$")
APPROVAL_KEYS = {"schema", "method", "purpose", "contract", "repository", "pull_number", "review_id", "approval_ref", "approver_login",
                 "approved_at", "review_body_sha256", "reviewed_commit", "anchor_sha256", "ledger_sha256", "evidence_tree", "review_evidence"}


def sha256_text(s):
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def candidate_form(anchor):
    """The anchor as it was before approval: status CANDIDATE_UNAPPROVED and every approval field null."""
    a = dict(anchor)
    a["status"] = "CANDIDATE_UNAPPROVED"
    a["approval"] = {k: None for k in ("approved_by", "approved_at", "record", "main_commit")}
    return a


def anchor_sha256(anchor, canonical_json):
    return sha256_text(canonical_json(candidate_form(anchor)))


def binding_block(reviewed_commit, anchor_hash, ledger_hash, evidence_tree, repository):
    """The text a reviewer puts in the review body (exact lines)."""
    return "\n".join([BLOCK_HEAD, "Purpose: %s" % PURPOSE, "Contract: %s" % CONTRACT, "Repository: %s" % repository, "Reviewed-Commit: %s" % reviewed_commit,
                      "Anchor-SHA256: %s" % anchor_hash, "Ledger-SHA256: %s" % ledger_hash, "Evidence-Tree: %s" % evidence_tree])


def live_review_source(token=None):
    def get(url):
        req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": "adp-anchor-approval"})
        if token:
            req.add_header("Authorization", "Bearer " + token)
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read().decode("utf-8"))

    def fetch(doc):
        base = "https://api.github.com/repos/%s/pulls/%d" % (doc["repository"], int(doc["pull_number"]))
        rv = get("%s/reviews/%d" % (base, int(doc["review_id"])))
        pr = get(base)
        rv["pull"] = {"number": pr.get("number"), "merged": pr.get("merged"), "merge_commit_sha": pr.get("merge_commit_sha")}
        return rv
    return fetch


def offline_review_source(read_file):
    """read_file(path) -> text or None. Reads the committed review copy named by the approval file."""
    def fetch(doc):
        t = read_file(doc["review_evidence"])
        return json.loads(t) if t is not None else None
    return fetch


def check(anchor, read_file, git, canonical_json, ledger_path, review_source=None, read_base=None):
    """Problems [(code, detail)] of an APPROVED anchor. read_file(path) -> text or None (working tree). read_base(path) -> text or None at the
    base branch (None when there is no base): the policy is read from the BASE, so a change cannot add its own approver (TDC CR-1).
    git: object with show(ref, path) -> text or None, tree(ref, path) -> tree id or None, is_ancestor(a, b) -> bool, head() -> sha."""
    out = []

    def bad(code, detail):
        out.append((code, detail))

    if read_base is None:
        return [("ANCHOR_APPROVAL_NEEDS_BASE", "an approved anchor is verified only against the policy of the base branch (--base-ref)")]
    try:
        pol = json.loads(read_base(POLICY_PATH) or "null")
        doc = json.loads(read_file(APPROVAL_PATH) or "null")
    except ValueError as e:
        return [("ANCHOR_APPROVAL_INVALID", "policy or approval file is not JSON: %s" % e)]
    if not isinstance(pol, dict) or pol.get("schema") != POLICY_SCHEMA or pol.get("method") != METHOD or not pol.get("repository"):
        return [("ANCHOR_APPROVAL_POLICY", "%s at the base branch is missing or not %s with method %s and a repository" % (POLICY_PATH, POLICY_SCHEMA, METHOD))]
    if not isinstance(doc, dict) or set(doc) != APPROVAL_KEYS or doc.get("schema") != APPROVAL_SCHEMA:
        return [("ANCHOR_APPROVAL_MISSING", "status APPROVED needs %s (%s) with exactly its keys" % (APPROVAL_PATH, APPROVAL_SCHEMA))]
    if doc["method"] != METHOD or doc["purpose"] != PURPOSE or doc["contract"] != CONTRACT:
        bad("ANCHOR_APPROVAL_PURPOSE", "method, purpose or contract is not the trust anchor approval (an approval for another use cannot be reused)")
    for k in ("reviewed_commit", "evidence_tree"):
        if not HEX40.match(str(doc[k])):
            bad("ANCHOR_APPROVAL_INVALID", "%s must be 40 hex" % k)
    for k in ("anchor_sha256", "ledger_sha256", "review_body_sha256"):
        if not HEX64.match(str(doc[k])):
            bad("ANCHOR_APPROVAL_INVALID", "%s must be 64 hex" % k)
    if doc["repository"] != pol["repository"]:
        bad("ANCHOR_APPROVAL_REPOSITORY", "the approval names %s, the policy pins %s" % (doc["repository"], pol["repository"]))
    if out:
        return out
    # who: the policy decides; an account that an agent can use never approves
    login = doc["approver_login"]
    if login not in (pol.get("approvers") or []):
        bad("ANCHOR_APPROVER_NOT_ALLOWED", "%s is not in %s approvers" % (login, POLICY_PATH))
    if login in (pol.get("agent_accounts") or []):
        bad("ANCHOR_SELF_APPROVAL", "%s is an account that an agent can use; its approval does not show that a human acted" % login)
    # the anchor's own approval fields
    ap = anchor["approval"]
    if ap["approved_by"] != login or ap["approved_at"] != doc["approved_at"] or ap["record"] != doc["approval_ref"]:
        bad("ANCHOR_APPROVAL_MISMATCH", "anchor approval fields differ from %s" % APPROVAL_PATH)
    # the review
    try:
        rv = review_source(doc) if review_source else None
    except Exception as e:  # network or missing copy: fail closed
        rv, err = None, str(e)[:80]
    else:
        err = "not found"
    if not isinstance(rv, dict):
        bad("ANCHOR_REVIEW_UNAVAILABLE", "review %s could not be read (%s)" % (doc["review_id"], err))
        return out
    user = rv.get("user") or {}
    if str(rv.get("id")) != str(doc["review_id"]) or rv.get("html_url") != doc["approval_ref"]:
        bad("ANCHOR_REVIEW_REF_MISMATCH", "review id or URL differs from the approval file")
    if rv.get("state") != "APPROVED":
        bad("ANCHOR_REVIEW_NOT_APPROVED", "review state is %r" % rv.get("state"))
    if user.get("login") != login or user.get("type") != "User" or rv.get("author_association") not in ASSOCIATIONS:
        bad("ANCHOR_REVIEW_AUTHOR", "review is not by the approver as a User with repository access")
    body = rv.get("body") or ""
    if sha256_text(body) != doc["review_body_sha256"]:
        bad("ANCHOR_REVIEW_BODY_CHANGED", "review body SHA-256 differs from the approval file (edited or replaced)")
    if rv.get("submitted_at") != doc["approved_at"]:
        bad("ANCHOR_REVIEW_TIME", "submitted_at differs from approved_at")
    if rv.get("commit_id") != doc["reviewed_commit"]:
        bad("ANCHOR_REVIEW_COMMIT", "the review was given on %s, not on the reviewed commit" % str(rv.get("commit_id"))[:12])
    if binding_block(doc["reviewed_commit"], doc["anchor_sha256"], doc["ledger_sha256"], doc["evidence_tree"], doc["repository"]) not in body:
        bad("ANCHOR_REVIEW_BINDING", "review body does not carry the binding block with these values")
    # what was approved, recomputed at the reviewed commit
    rc = doc["reviewed_commit"]
    old = git.show(rc, "docs/evidence/ledgers/trust-anchor.json")
    try:
        old_anchor = json.loads(old) if old is not None else None
    except ValueError:
        old_anchor = None
    if not isinstance(old_anchor, dict) or old_anchor.get("status") != "CANDIDATE_UNAPPROVED":
        bad("ANCHOR_REVIEWED_STATE", "the anchor at the reviewed commit is missing or not a candidate")
    else:
        if anchor_sha256(old_anchor, canonical_json) != doc["anchor_sha256"]:
            bad("ANCHOR_HASH_MISMATCH", "anchor at the reviewed commit does not have the bound hash")
        if candidate_form(anchor) != candidate_form(old_anchor):
            bad("ANCHOR_SWAPPED", "the current anchor pins differ from the anchor that was reviewed")
    led = git.show(rc, ledger_path)
    if led is None or sha256_text(led) != doc["ledger_sha256"]:
        bad("ANCHOR_LEDGER_MISMATCH", "ledger at the reviewed commit does not have the bound hash")
    if git.tree(rc, "docs/evidence") != doc["evidence_tree"]:
        bad("ANCHOR_TREE_MISMATCH", "docs/evidence tree at the reviewed commit differs from the bound tree")
    head = git.head()
    if not git.is_ancestor(rc, head):
        bad("ANCHOR_REVIEWED_NOT_IN_HISTORY", "reviewed commit is not an ancestor of HEAD")
    mc = ap.get("main_commit")
    if not (isinstance(mc, str) and HEX40.match(mc)) or not git.is_ancestor(mc, head) or not git.is_ancestor(rc, mc):
        bad("ANCHOR_MAIN_COMMIT", "main_commit must be a 40 hex commit in HEAD's history that contains the reviewed commit")
    pull = rv.get("pull") or {}
    if str(pull.get("number")) != str(doc["pull_number"]) or pull.get("merged") is not True or pull.get("merge_commit_sha") != mc:
        bad("ANCHOR_PULL_NOT_MERGED", "the reviewed pull request is not merged, or its merge commit is not the anchor's main_commit")
    return out
