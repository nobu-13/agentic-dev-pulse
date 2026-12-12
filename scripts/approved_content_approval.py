#!/usr/bin/env python3
"""Approved content registration: read and check the human approval comment on PR #16 (read only, one-off).

Reads the issue comment through the GitHub REST API (`gh api`, GET only) and checks that it was written by the repository owner
account as a user (not via an app), was not edited, names the approval target commit, the counts 17/10/7/34 and the five approval
decisions, and forbids merge and deployment. The approval itself is the comment; this script decides nothing and writes no marker.
Output: docs/evidence/phase-1/approved-content-registration/approval-comment.json
Usage: python3 scripts/approved_content_approval.py             (content approval, approval-comment.json)
       python3 scripts/approved_content_approval.py --contract  (Publication State Contract v2 approval, contract-approval-comment.json)
The contract approval covers the contract only: it is not a content approval and not a merge or deployment approval.
"""
import hashlib
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
OUT = os.path.join(ROOT, "docs/evidence/phase-1/approved-content-registration/approval-comment.json")
REPO = "nobu-13/agentic-dev-pulse"
PR = 16
COMMENT_ID = 7637558439
TARGET = "cbbaa0a01367e494cf1a5603d8486521b2f5565f"

REQUIRED_TEXT = {
    "title": "Human Content Publication Approval",
    "target_commit": "Approved Review Target Commit: " + TARGET,
    "count_release": "Formal releases with analysis: 17",
    "count_tag_only": "Tag-only versions with analysis: 10",
    "count_metadata_only": "Metadata-only versions: 7",
    "count_total": "Total: 34",
    "decision_1_safety_review": "Accept all 13 safety REVIEW findings while retaining their warnings.",
    "decision_2_all_34": "Approve the inclusion of all 34 candidates, including Tag-only and Metadata-only versions.",
    "decision_3_ja_en_content": "Approve the Japanese and English content in the latest Human Review Package at the specified commit.",
    "decision_4_aidlc_first": "Approve the AI-DLC-first publication strategy.",
    "decision_5_ga4_privacy": "Approve the use of Google Analytics 4 and the current Privacy Notice.",
    "auth_register": "Register the 34 approved candidates in the official data store.",
    "restrict_no_merge": "No merge.",
    "restrict_no_deploy": "No deployment.",
    "restrict_no_scheduled": "No scheduled task activation.",
    "restrict_no_modified": "No approval of additional or modified content.",
}


CONTRACT_COMMENT_ID = 7640231883
CONTRACT_OUT = os.path.join(ROOT, "docs/evidence/phase-1/approved-content-registration/closure/contract-approval-comment.json")
CONTRACT_TEXT = {
    "title": "Human Approval",
    "subject": "Publication State Contract v2",
    "option_2": "I approve the revised Publication State Contract based on Option 2.",
    "independent_facts": "The following facts must remain independent:",
    "approved_state": "Approved records may be registered with review_status: APPROVED",
    "deployment_independent": "Deployment evidence must remain independent of the approved article record",
    "limited_changes": "I also approve the limited Schema, Publication Gate, Loader, and Analytics changes required by this contract.",
    "not_weakened": "Existing approval integrity requirements must not be weakened.",
    "scope_limit": "It does not authorize additional content approval, merge, deployment, or Scheduled Task activation.",
}


def gh(path):
    return json.loads(subprocess.run(["gh", "api", path], check=True, capture_output=True, text=True).stdout)


def main():
    contract = "--contract" in sys.argv[1:]
    cid, required, out = (CONTRACT_COMMENT_ID, CONTRACT_TEXT, CONTRACT_OUT) if contract else (COMMENT_ID, REQUIRED_TEXT, OUT)
    c = gh("repos/%s/issues/comments/%d" % (REPO, cid))
    repo = gh("repos/%s" % REPO)
    body = c["body"]
    checks = {k: (t in body) for k, t in required.items()}
    checks.update({
        "on_pr_16": c["issue_url"].endswith("/issues/%d" % PR),
        "author_is_repository_owner": c["user"]["login"] == repo["owner"]["login"] and c["author_association"] == "OWNER",
        "author_is_user_account": c["user"]["type"] == "User",
        "not_via_github_app": c.get("performed_via_github_app") is None,
        "not_edited": c["created_at"] == c["updated_at"],
    })
    doc = {
        "schema": "adp-approval-comment/v1",
        "comment_id": c["id"], "html_url": c["html_url"], "author_login": c["user"]["login"], "author_id": c["user"]["id"],
        "author_association": c["author_association"], "created_at": c["created_at"], "updated_at": c["updated_at"],
        "body_sha256": hashlib.sha256(body.encode("utf-8")).hexdigest(), "body": body,
        "checks": checks, "result": "CONFIRMED" if all(checks.values()) else "MISMATCH",
        "scope": ("Publication State Contract v2 only; not a content approval, not a merge, deployment or Scheduled Task approval"
                  if contract else "the 34 candidates at the approval target commit"),
        "derived_fields": None if contract else {"reviewed_by": c["user"]["login"], "approved_by": c["user"]["login"],
                           "reviewed_at": c["created_at"], "approved_at": c["created_at"], "approval_ref": c["html_url"]},
        "limits": ("The GitHub API proves which account posted the comment and when. It cannot prove which person used the account. "
                   "The sandbox credential is the same account; the agent made no POST, PATCH or DELETE request to issue comments."),
    }
    if not contract:
        doc.pop("scope")  # keep the earlier content-approval file byte-identical
    with open(out, "w", encoding="utf-8") as f:
        f.write(json.dumps(doc, indent=2, ensure_ascii=False) + "\n")
    print(doc["result"], json.dumps(doc["derived_fields"]))
    print([k for k, v in checks.items() if not v])
    return 0 if doc["result"] == "CONFIRMED" else 1


if __name__ == "__main__":
    sys.exit(main())
