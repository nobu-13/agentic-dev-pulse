"""Merge-gated publication (Option B): an item introduced by a PR carries a PR_MERGE marker. publish-check accepts it only in the
explicit context main. Unmarked or invalid items stay refused and the 34 approved items keep passing without the new mode."""
import json
from pathlib import Path

from adp import cli
from adp import publish_check as PC
from adp_helpers import make_record, registered_approval_only
from adp.util import write_json
from test_adp_publish_check import HUMAN, granted_registry, write_tree

APPROVAL = {"approved_by": PC.MERGE_ACTOR, "approved_at": "2030-01-01T00:00:00Z", "approval_ref": PC.MERGE_REF}


def merge_tree(root, edit=None):
    """A tree whose only item is merge-gated: APPROVED, approval block and marker name github-pr-merge."""
    def make(index, item, detail, rec):
        rec["review_status"] = "APPROVED"
        rec.pop("publication", None)
        rec["approval"] = dict(APPROVAL)
        item["review_status"] = "APPROVED"
        digest = PC.approved_review_digest(rec)
        for m in (item["human_review"], detail["human_review"]):
            m.update(reviewed_by=PC.MERGE_ACTOR, reviewed_at=APPROVAL["approved_at"], approval_ref=PC.MERGE_REF,
                     approval_mode=PC.MERGE_MODE, approved_review_digest=digest)
        if edit:
            edit(index, item, detail, rec)
    return write_tree(root, make)


def codes(root, ctx):
    return {c for c, _ in PC.check_published(root, granted_registry(), allow_any_dir=True, merge_context=ctx)}


def test_new_style_item_passes_only_in_main_context(tmp_path):
    root = merge_tree(tmp_path)
    assert codes(root, "main") == set()
    assert "MERGE_APPROVAL_CONTEXT" in codes(root, None)


def test_pr_context_validates_but_reports_pending(tmp_path, monkeypatch, capsys):
    root = merge_tree(tmp_path)
    assert codes(root, "pr") == set()
    assert PC.pending_merge_ids(root) == ["syn-release-v1-0-0"]
    monkeypatch.setenv("ADP_TEST_ALLOW_ANY_DIR", "1")
    assert PC.merge_context_problem("pr") is None


def test_main_context_on_a_branch_ref_is_refused():
    env = {"GITHUB_ACTIONS": "true", "GITHUB_REF": "refs/pull/19/merge"}
    assert "refs/heads/main" in PC.merge_context_problem("main", env)
    assert PC.merge_context_problem("main", {"GITHUB_ACTIONS": "true", "GITHUB_REF": "refs/heads/main"}) is None
    assert PC.merge_context_problem(None, {}) is not None
    assert PC.merge_context_problem("deploy", {}) is not None


def test_merge_marker_still_binds_the_content(tmp_path):
    def edit(index, item, detail, rec):
        rec["title"] = dict(rec["title"], en="edited after review")
    root = merge_tree(tmp_path, edit)
    assert "APPROVAL_TARGET_MISMATCH" in codes(root, "main")


def test_merge_marker_with_wrong_actor_or_ref_is_refused(tmp_path):
    def edit(index, item, detail, rec):
        item["human_review"]["reviewed_by"] = "someone"
        detail["human_review"]["reviewed_by"] = "someone"
    assert "MERGE_MARKER_SHAPE" in codes(merge_tree(tmp_path, edit), "main")


def test_merge_marker_on_a_not_approved_record_is_refused(tmp_path):
    def edit(index, item, detail, rec):
        rec["review_status"] = "REVIEW_REQUIRED"
        item["review_status"] = "REVIEW_REQUIRED"
    found = codes(merge_tree(tmp_path / "x", edit), "main")
    assert "REVIEW_STATUS" in found or "MERGE_MARKER_SHAPE" in found


def test_unmarked_item_is_still_refused_in_every_context(tmp_path):
    def edit(index, item, detail, rec):
        item.pop("human_review")
        detail.pop("human_review")
    root = write_tree(tmp_path, edit)
    for ctx in (None, "pr", "main"):
        assert "NO_HUMAN_REVIEW" in codes(root, ctx)


def test_marker_claiming_merge_mode_without_review_fields_is_refused(tmp_path):
    def edit(index, item, detail, rec):
        item["human_review"] = {"approval_mode": PC.MERGE_MODE}
        detail["human_review"] = {"approval_mode": PC.MERGE_MODE}
    assert "NO_HUMAN_REVIEW" in codes(write_tree(tmp_path, edit), "main")


def test_ordinary_marker_does_not_need_a_context(tmp_path):
    assert codes(write_tree(tmp_path), None) == set()


def test_existing_approved_items_pass_unchanged():
    # Since the final publication closure (FEAT-004) the 27 analyzed items are merge-gated content updates of their registered approvals;
    # the 7 metadata-only items keep their registered approval. The default context refuses the merge mode, main accepts it.
    registered_approval_only()
    idx = json.loads((Path(__file__).resolve().parents[2] / "data" / "site-data" / "index.json").read_text(encoding="utf-8"))
    # scoped to the AI-DLC items: data/ may also hold records of other packages (their approval is checked generically)
    aidlc = [i for i in idx["items"] if i.get("package") == "aidlc"]
    merge = [i for i in aidlc if PC.is_merge_marker(i.get("human_review"))]
    assert len(aidlc) == 34 and len(merge) == 27 and all(i.get("record_kind") != "METADATA_ONLY" for i in merge)
    assert cli.main(["publish-check"]) == 1
    assert cli.main(["publish-check", "--merge-context", "main"]) == 0


def test_cli_default_refuses_merge_items_and_main_accepts(tmp_path, monkeypatch, capsys):
    root = merge_tree(tmp_path)
    monkeypatch.setenv("ADP_TEST_ALLOW_ANY_DIR", "1")
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)
    # the fixture source is not in the real registry, so only the context code is compared
    cli.main(["publish-check", "--dir", root, "--allow-any-dir-for-tests"])
    assert "MERGE_APPROVAL_CONTEXT" in capsys.readouterr().err
    cli.main(["publish-check", "--dir", root, "--allow-any-dir-for-tests", "--merge-context", "main"])
    assert "MERGE_APPROVAL_CONTEXT" not in capsys.readouterr().err


def test_production_like_env_through_check_published_and_cli(tmp_path, monkeypatch, capsys):
    """The conftest fixture clears GITHUB_*. Here the runner env is set explicitly: a PR or feature-branch run that asks for
    --merge-context main is refused end to end, and only a push to refs/heads/main accepts a merge-gated item."""
    root = merge_tree(tmp_path)
    monkeypatch.setenv("ADP_TEST_ALLOW_ANY_DIR", "1")
    for ref, event in (("refs/pull/19/merge", "pull_request"), ("refs/heads/feat/phase1.1-content-quality-hardening", "push")):
        monkeypatch.setenv("GITHUB_ACTIONS", "true")
        monkeypatch.setenv("GITHUB_REF", ref)
        monkeypatch.setenv("GITHUB_EVENT_NAME", event)
        assert "MERGE_APPROVAL_CONTEXT" in codes(root, "main"), ref
        cli.main(["publish-check", "--dir", root, "--allow-any-dir-for-tests", "--merge-context", "main"])
        assert "MERGE_APPROVAL_CONTEXT" in capsys.readouterr().err, ref
    monkeypatch.setenv("GITHUB_REF", "refs/heads/main")
    monkeypatch.setenv("GITHUB_EVENT_NAME", "push")
    assert "MERGE_APPROVAL_CONTEXT" not in codes(root, "main")
    cli.main(["publish-check", "--dir", root, "--allow-any-dir-for-tests", "--merge-context", "main"])
    assert "MERGE_APPROVAL_CONTEXT" not in capsys.readouterr().err
