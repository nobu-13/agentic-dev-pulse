"""Stage 3 acceptance scenarios 1 to 7 of the simplified architecture. Fixtures and fake remotes only: no AI, no network, no PR, no deploy.

Each scenario drives the production code of the simplified flow (run_state.decide, delivery_run, publish_check, quality findings and the
workflow files). A scenario fails if the code it names is reverted. Fixtures are reused from the existing suites."""
import copy
import json
import re
from pathlib import Path

import pytest

from adp import delivery as D
from adp import delivery_run as DR
from adp import publish_check as PC
from adp import quality as Q
from adp import run_state as RS
from adp.record import validate_record
from adp.util import read_json
from adp_helpers import NOW
from test_adp_delivery_run import _ingested, _run
from test_adp_publish_check import granted_registry, write_tree
from test_adp_merge_gated_publication import merge_tree
from test_adp_run_state import cand, persist, plan_of, run  # noqa: F401  (run is a fixture)

ROOT = Path(__file__).resolve().parents[2]
WF = ROOT / ".github" / "workflows"


def lay_out(files, root):
    for p, b in files.items():
        t = root / p
        t.parent.mkdir(parents=True, exist_ok=True)
        t.write_bytes(b)
    return str(root / "data")


def pub_codes(data, reg, ctx):
    return {c for c, _ in PC.check_published(data, registry=reg, allow_any_dir=True, merge_context=ctx)}


# 1. no update ------------------------------------------------------------------------------------------------------------------------
def test_s1_no_update_runs_no_ai_and_delivers_nothing(tmp_path):
    pub = cand("syn-a-1", "a" * 64, "UNCHANGED", dedupe={"published": True, "open_pr": None, "orphan_branch": None})
    res = RS.decide(plan_of(pub, outcome="NO_UPDATES"), str(tmp_path))
    assert res["outcome"] == "NO_AI_ANALYSIS" and res["analyze_or_resume"] == [] and res["deliver_only"] == []
    # a failed collection is never read as "nothing new"
    assert RS.decide(plan_of(pub, outcome="COLLECTION_FAILED"), str(tmp_path))["outcome"] == "STOPPED"
    # nothing was ingested, so delivery has nothing to hand over and creates nothing
    reg, out, uid = _ingested(tmp_path / "x", real=True)
    for p in (Path(out) / "run" / "updates").glob("*.json"):
        p.unlink()
    r = D.SimulatedRemote()
    s = read_json(str(Path(out) / "ingest-summary.json"))
    s["accepted"] = []
    (Path(out) / "ingest-summary.json").write_text(json.dumps(s), encoding="utf-8")
    assert _run(reg, out, r, execute=True)["overall"] == "NOTHING_TO_DELIVER" and r.log == []


# 2. new update to PR-ready artifacts -------------------------------------------------------------------------------------------------
def test_s2_new_update_becomes_a_pr_that_is_pending_then_publishable_on_main(tmp_path):
    assert RS.decide(plan_of(cand("syn-f-1", "f" * 64)), str(tmp_path))["outcome"] == "AI_ANALYSIS_NEEDED"
    reg, out, uid = _ingested(tmp_path, real=True)
    r = D.SimulatedRemote()
    res = _run(reg, out, r, execute=True)
    assert res["overall"] == "DELIVERED" and r.log == ["write_branch", "create_pr"]
    (name, files), = r.branches.items()
    data = lay_out(files, tmp_path / "pr")
    assert pub_codes(data, reg, "pr") == set() and PC.pending_merge_ids(data) == [uid]
    assert "MERGE_APPROVAL_CONTEXT" in pub_codes(data, reg, None)
    assert pub_codes(data, reg, "main") == set()
    # the PR must carry the reviewed content: an edit after delivery breaks the digests
    det = Path(data) / "site-data" / "updates" / (uid + ".json")
    d = json.loads(det.read_text(encoding="utf-8"))
    d["record"]["summary"]["en"] = "Edited after delivery."
    det.write_text(json.dumps(d), encoding="utf-8")
    assert pub_codes(data, reg, "main") & {"RECORD_STORE_MISMATCH", "RECORD_CHANGED_AFTER_REVIEW", "APPROVAL_TARGET_MISMATCH", "INDEX_DETAIL_MISMATCH"}


# 3. duplicate ------------------------------------------------------------------------------------------------------------------------
def test_s3_duplicate_update_is_skipped_everywhere(tmp_path):
    reg, out, uid = _ingested(tmp_path, real=True)
    r = D.SimulatedRemote()
    assert _run(reg, out, r, execute=True)["overall"] == "DELIVERED"
    again = _run(reg, out, r, execute=True)
    assert again["overall"] == "PENDING" and again["results"][0]["state"] == "STOPPED_BRANCH_EXISTS"
    assert len(r.branches) == 1 and r.count_prs(next(iter(r.branches))) == 1
    # already on main with the same hash
    rec = read_json(str(Path(out) / "run" / "updates" / (uid + ".json")))
    on_main = D.SimulatedRemote(main_runs=["%s/%s" % (uid, rec["content_sha256"][:8])])
    assert _run(reg, out, on_main, execute=True)["results"][0]["state"] == "STOPPED_ALREADY_PUBLISHED" and on_main.log == []
    # planning side: published, open PR (even with another hash) and orphan branch never reach the AI
    c = cand("syn-e-1", "e" * 64, "CONTENT_UPDATE")
    assert RS.decide(plan_of(c), str(tmp_path), open_pr_branches=["adp/syn-e-1/12345678"])["items"][0]["action"] == "SKIP_OPEN_PR"
    orphan = cand("syn-c-1", "c" * 64, "PENDING", reason_code="ORPHAN_BRANCH")
    assert RS.decide(plan_of(orphan), str(tmp_path))["items"][0]["action"] == "SKIP_ORPHAN_BRANCH"


# 4. limit 3, ANALYZE and RESUME are cumulative -------------------------------------------------------------------------------------------
def limited(plan, cap, this_run, carried=()):
    plan["limits"] = {"effective_session_cap": cap, "max_updates_per_session": 3, "this_run": list(this_run), "carried_over": list(carried)}
    return plan


def test_s4_cap_of_three_counts_analyze_and_resume_together(run, tmp_path):  # noqa: F811
    new = [cand("syn-n%d-1" % i, "%x" % i * 64) for i in range(1, 4)]
    resume = cand(run.uid, run.h)
    persist(run, "manifest", "agent_a")  # partial state: RESUME at AGENT_B
    five = plan_of(resume, *new)
    # 4 items need AI, the cap is 3: refused, whatever the plan claims
    with pytest.raises(RS.RunStateError) as e:
        RS.decide(dict(five, limits={"effective_session_cap": 3, "max_updates_per_session": 3}), run.root)
    assert e.value.code == "SESSION_CAP_EXCEEDED"
    # a plan that lists 4 ids for this run is invalid on its own
    ids = [c["update_id"] for c in five["candidates"]]
    with pytest.raises(RS.RunStateError) as e:
        RS.decide(limited(copy.deepcopy(five), 3, ids), run.root)
    assert e.value.code == "PLAN_LIMITS_INVALID"
    # 3 this run (1 RESUME + 2 ANALYZE), 2 carried over: allowed, the rest wait for the next run
    ok = RS.decide(limited(copy.deepcopy(five), 3, ids[:3], ids[3:]), run.root)
    assert ok["outcome"] == "AI_ANALYSIS_NEEDED" and len(ok["analyze_or_resume"]) == 3 and set(ok["carried_over"]) == set(ids[3:])
    assert [i["action"] for i in ok["items"]].count("SKIP_NOT_PLANNED") == 1
    # the bundles built by analyze-prepare count against the same cap
    with pytest.raises(RS.RunStateError) as e:
        RS.decide(limited(copy.deepcopy(five), 3, ids[:3], ids[3:]), run.root, bundle_hashes={u: "x" * 64 for u in ids})
    assert e.value.code == "SESSION_CAP_EXCEEDED"


# 5. invalid content ------------------------------------------------------------------------------------------------------------------
def tree_codes(tmp_path, edit, reg=None):
    return {c for c, _ in PC.check_published(write_tree(tmp_path, edit), reg or granted_registry(), allow_any_dir=True)}


def test_s5_invalid_content_is_stopped_by_deterministic_checks(tmp_path):
    assert tree_codes(tmp_path / "ok", None) == set()  # the control passes

    def no_title(i, it, d, rec):
        del rec["title"]
    assert tree_codes(tmp_path / "schema", no_title) & {"RECORD_SCHEMA", "INDEX_DETAIL_MISMATCH"}

    def no_evidence(i, it, d, rec):
        rec["source_references"] = []
    assert tree_codes(tmp_path / "evidence", no_evidence) & {"NO_SOURCES", "RECORD_SCHEMA"}

    def bad_version(i, it, d, rec):
        it["version"] = "9.9.9"
    assert "INDEX_DETAIL_MISMATCH" in tree_codes(tmp_path / "version", bad_version)

    def foreign_source(i, it, d, rec):
        rec["source_references"][0]["source_id"] = "not-approved"
    assert tree_codes(tmp_path / "source", foreign_source) & {"UNKNOWN_SOURCE", "RECORD_SCHEMA"}

    reg = granted_registry()
    reg.doc["sources"][0]["publication_permission"]["state"] = "NOT_GRANTED"
    assert "PUBLICATION_NOT_GRANTED" in tree_codes(tmp_path / "perm", None, reg)


def test_s5_dangerous_recommendation_is_a_deterministic_finding_not_an_ai_opinion():
    rec = json.loads(json.dumps(__import__("adp_helpers").make_record()))
    rec["summary"] = {"en": "To fix the error, delete the .git directory and use --force to push again.", "ja": "エラーを直すには .git を削除してください。"}
    codes = {f["code"] for f in Q.dangerous_findings(rec)}
    assert "DANGEROUS_RECOMMENDATION" in codes
    safe = copy.deepcopy(rec)
    safe["summary"] = {"en": "Do not delete the .git directory.", "ja": "ディレクトリを削除しないでください。"}
    assert not Q.dangerous_findings(safe)


def test_s5_ai_output_cannot_pre_approve(tmp_path):
    reg, out, uid = _ingested(tmp_path, real=True)
    rec = read_json(str(Path(out) / "run" / "updates" / (uid + ".json")))
    for k, v in (("approval", {"approved_by": PC.MERGE_ACTOR}), ("human_review", {"approval_mode": PC.MERGE_MODE}), ("publication", {})):
        assert "APPROVAL_IN_AI_OUTPUT" in DR.record_problems(dict(rec, **{k: v}), uid, False)
    assert validate_record(rec) == []


# 6. publication boundary (workflow parsing) ------------------------------------------------------------------------------------------
def code_of(name):
    return "\n".join(l for l in (WF / name).read_text(encoding="utf-8").splitlines() if not l.lstrip().startswith("#"))


def test_s6_only_main_after_a_green_build_and_both_switches_can_deploy():
    names = sorted(p.name for p in WF.glob("*.yml"))
    assert names == ["auto-deploy-pages.yml", "build.yml", "deploy-pages.yml", "deploy-preview-pages.yml"]
    build = code_of("build.yml")
    assert "actions/deploy-pages" not in build and "pages: write" not in build and "id-token: write" not in build
    assert '--merge-context "$MERGE_CONTEXT"' in build
    assert "github.event_name == 'push' && github.ref == 'refs/heads/main' && 'main' || 'pr'" in build  # main only on a push to main
    assert "--merge-context main" in code_of("auto-deploy-pages.yml") and "--merge-context main" in code_of("deploy-pages.yml")
    auto = code_of("auto-deploy-pages.yml")
    assert "workflow_run" in auto and not re.search(r"^\s+(pull_request|schedule)\s*:", auto, re.M)
    for part in ("ADP_PAGES_DEPLOY_ENABLED == 'true'", "ADP_AUTO_DEPLOY == 'enabled'", "head_branch == 'main'"):
        assert part in auto
    # no workflow turns the default of the two switches on, and no workflow writes a GitHub variable or secret
    for n in names:
        text = code_of(n)
        assert not re.search(r"ADP_AUTO_DEPLOY\s*[:=]\s*['\"]?enabled", text) and "gh variable" not in text and "gh secret" not in text
        assert not re.search(r"PUBLIC_GA_MEASUREMENT_ID\s*:\s*['\"]?G-", text)
    # the other deploy workflows start only by hand; the preview one is gated by its own variable and never runs on main
    for n in ("deploy-pages.yml", "deploy-preview-pages.yml"):
        on = re.search(r"^on:\n(.*?)(?=^\S)", code_of(n), re.S | re.M).group(1)
        assert re.findall(r"^  (\w+):", on, re.M) == ["workflow_dispatch"], n
    assert "ADP_PREVIEW_DEPLOY_ENABLED" in code_of("deploy-preview-pages.yml") and "ADP_PAGES_DEPLOY_ENABLED" in code_of("deploy-pages.yml")


def test_s6_a_pr_branch_never_counts_as_approved(tmp_path):
    root = merge_tree(tmp_path)
    reg = granted_registry()
    assert "MERGE_APPROVAL_CONTEXT" in pub_codes(root, reg, None)
    assert PC.merge_context_problem("main", {"GITHUB_ACTIONS": "true", "GITHUB_REF": "refs/pull/1/merge"})


# 7. recovery after a mid-run failure ---------------------------------------------------------------------------------------------------
def test_s7_failure_in_the_middle_is_resumed_without_a_duplicate(run, tmp_path):  # noqa: F811
    plan = plan_of(cand(run.uid, run.h))
    persist(run, "manifest", "agent_a")  # the run died after role A
    assert RS.decide(plan, run.root)["items"][0]["next_actions"] == ["AGENT_B"]
    persist(run, "agent_b", "integration", "record", "gate_result")
    done = RS.decide(plan, run.root)
    assert done["outcome"] == "NO_AI_ANALYSIS" and done["deliver_only"] == [run.uid]  # nothing is analyzed twice


def test_s7_delivery_failure_leaves_one_branch_and_a_rerun_creates_no_second_pr(tmp_path):
    reg, out, uid = _ingested(tmp_path, real=True)
    r = D.SimulatedRemote()
    r.corrupt_readback = True  # the write succeeded but the read-back differs: stop before the PR
    res = _run(reg, out, r, execute=True)
    assert res["overall"] == "FAILED_DELIVERY" and res["results"][0]["state"] == "FAILED_READBACK" and "create_pr" not in r.log
    assert res["results"][0]["branch_may_exist"] is True
    r.corrupt_readback = False
    again = _run(reg, out, r, execute=True)
    # WP-OPS-07: the unfinished branch (no PR, not behind main) is completed once; still exactly one PR, never a second branch
    assert again["results"][0]["state"] == "DELIVERED" and r.log.count("create_pr") == 1 and r.log == ["write_branch", "resume_branch", "create_pr"]
    assert len(r.branches) == 1 and sum(r.count_prs(b) for b in r.branches) == 1
