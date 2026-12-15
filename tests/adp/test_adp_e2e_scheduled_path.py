"""WP-OPS-05.5.3 end to end: the real adp CLI (cli.main) in the order of the scheduled prompt, on synthetic fixtures only.
No network (the repo id fetch and the registry are replaced), host gw.example.invalid, tmp_path only, no remote write.
Assertions are on exit codes and artifacts, not on wording."""
import hashlib
import os

import pytest

from adp import cli
from adp import handoff as H
from adp import trust as T
from adp.util import branch_name, read_json, write_json
from adp_helpers import releases_resp, tags_resp
from test_adp_agentic import CFG, QUALITY, REL, TAGS
from test_adp_handoff import C, trust_rec  # noqa: F401
from test_adp_handoff_refetch import DEFINITION as DEF_PATH, MRun, git, gitenv, repo  # noqa: F401 (fixtures)
from test_adp_run_state import PKG, cand, persist, plan_of, run  # noqa: F401 (run is a fixture)
import test_adp_trust_model as TM

RID = T.TRACKER_REPO_ID


def sha_file(p):
    with open(p, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


@pytest.fixture
def offline(monkeypatch):
    """The repository id fetch is the only network call of trust-check; replace it."""
    monkeypatch.setattr(T, "default_fetch_id", lambda slug, client=None: TM.ok_id)
    monkeypatch.delenv(T.WRITE_ENV, raising=False)


@pytest.fixture
def tenv(tmp_path, monkeypatch):
    cfg = tmp_path / "t-gitconfig"
    cfg.write_text("[user]\n\tname = t\n\temail = t@example.invalid\n[init]\n\tdefaultBranch = main\n")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(cfg))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    return cfg


@pytest.fixture
def tclone(tmp_path, tenv):
    d = tmp_path / "tclone"
    d.mkdir()
    TM._git(d, "init", "-q")
    TM._git(d, "remote", "add", "origin", TM.GH)
    (d / "f.txt").write_text("x\n")
    TM._git(d, "add", "f.txt")
    TM._git(d, "commit", "-q", "-m", "c")
    return d


def trust_args(tmp_path, clone_dir, out, *more):
    os.makedirs(os.path.dirname(str(out)), exist_ok=True)
    return ["trust-check", "--definition", TM._definition_file(tmp_path), "--repo", TM.SLUG, "--repo-dir", str(clone_dir), "--out", str(out), *more]


def pack_args(run_, tmp_path, trust_path, head, out, *more, plan=None, run_dir=None, mdir=None):
    pp = plan or str(tmp_path / "plan.json")
    if plan is None:
        write_json(pp, plan_of(cand(run_.uid, run_.h)))
    return ["handoff-pack", "--run-dir", run_dir or run_.out, "--plan", pp, "--trust-record", str(trust_path), "--package", PKG,
            "--target-commit", head, "--repo-id-pin", str(RID), "--manifest-dir", mdir or run_.mdir, "--out", str(out), *more]


def verify_args(archive, head, *more):
    return ["handoff-verify", "--archive", str(archive), "--expect-repo-id", str(RID), "--expect-commit", head, *more]


# ---------------------------------------------------------------- (1) canonical path, state outside the clone
def test_1_canonical_path_keeps_clean_tree_with_state_in_a_separate_directory(run, tclone, tmp_path, offline):
    head = TM.head(tclone)
    work = tmp_path / "work"
    state = work / "state"
    persist(run, "manifest", "agent_a", "agent_b", "integration", "record", "gate_result")  # run.root is tmp_path/state, outside tclone
    assert not str(run.root).startswith(str(tclone))
    rec = work / "trust.json"
    assert cli.main(trust_args(tmp_path, tclone, rec, "--repo-id-pin", str(RID), "--pinned-commit", head)) == 0
    r = read_json(str(rec))
    assert r["verdict"] == "PASS_CANONICAL" and r["write_gate"] == "BLOCKED" and r["integrity"]["checks"]["CLEAN_TREE"] == "PASS"
    out = tmp_path / "arch" / "h.tar"
    assert cli.main(pack_args(run, tmp_path, rec, head, out, "--repo-dir", str(tclone), "--state-dir", run.root)) == 0
    assert os.path.isfile(str(out)) and not state.exists()
    assert cli.main(verify_args(out, head, "--expect-update-id", run.uid, "--out-dir", str(tmp_path / "v"))) == 0
    assert [u["update_id"] for u in read_json(str(tmp_path / "v" / H.MANIFEST_FILE))["updates"]] == [run.uid]


def test_1b_state_inside_the_clone_fails_clean_tree_and_no_archive(run, tclone, tmp_path, offline):
    head = TM.head(tclone)
    inside = tclone / "evidence" / "runs"
    inside.mkdir(parents=True)
    (inside / "state.json").write_text("{}")  # what the old prompt did: seed the state inside the clone
    rec = tmp_path / "work" / "trust.json"
    assert cli.main(trust_args(tmp_path, tclone, rec, "--repo-id-pin", str(RID), "--pinned-commit", head)) == 2
    r = read_json(str(rec))
    assert r["verdict"] == "FAIL_CODE_INTEGRITY_MISMATCH" and r["integrity"]["checks"]["CLEAN_TREE"] == "FAIL"
    out = tmp_path / "arch" / "h.tar"
    assert cli.main(pack_args(run, tmp_path, rec, head, out, "--repo-dir", str(tclone))) == 2
    assert not out.exists()


# ---------------------------------------------------------------- (2) approved gateway with profile sha256
def test_2_approved_gateway_passes_unattested_and_packs_with_profile(run, tclone, tmp_path, tenv, offline):
    prof = TM.gateway(tmp_path, tenv, tclone)
    head, psha = TM.head(tclone), sha_file(prof)
    rec = tmp_path / "work" / "trust.json"
    pins = ["--profile", prof, "--profile-sha256", psha, "--repo-id-pin", str(RID), "--pinned-commit", head]
    assert cli.main(trust_args(tmp_path, tclone, rec, *pins)) == 0
    r = read_json(str(rec))
    assert r["verdict"] == "PASS_UNATTESTED" and r["trust_state"] == "UNATTESTED_GATEWAY_APPROVED" and r["profile_sha256"] == psha
    assert r["write_gate"] == "BLOCKED"
    out = tmp_path / "arch" / "h.tar"
    base = pack_args(run, tmp_path, rec, head, out, "--repo-dir", str(tclone))
    assert cli.main(base) == 2 and not out.exists()  # PROFILE_REQUIRED
    assert cli.main(base + ["--profile", prof, "--profile-sha256", "c" * 64]) == 2 and not out.exists()
    assert cli.main(base + ["--profile", prof, "--profile-sha256", psha]) == 0
    assert cli.main(verify_args(out, head, "--expect-update-id", run.uid, "--expect-profile-sha256", psha)) == 0
    assert cli.main(verify_args(out, head, "--expect-update-id", run.uid, "--expect-profile-sha256", "c" * 64)) == 1


# ---------------------------------------------------------------- (3) unapproved gateway is rejected
def test_3_unapproved_gateway_is_rejected(tclone, tmp_path, tenv, offline):
    prof = TM.gateway(tmp_path, tenv, tclone)
    head, psha = TM.head(tclone), sha_file(prof)
    rec = tmp_path / "rec.json"
    assert cli.main(trust_args(tmp_path, tclone, rec)) == 2  # no profile
    assert read_json(str(rec))["verdict"] == "FAIL_UNKNOWN_GATEWAY"
    for name, more, reason in (("sha", ["--profile", prof, "--profile-sha256", "c" * 64], "PROFILE_SHA256_MISMATCH"),
                               ("commit", ["--profile", prof, "--pinned-commit", "d" * 40], "PINNED_COMMIT_MISMATCH"),
                               ("repoid", ["--profile", prof, "--repo-id-pin", "1"], "REPO_ID_PIN_MISMATCH")):
        p = tmp_path / ("rec-%s.json" % name)
        assert cli.main(trust_args(tmp_path, tclone, p, *more)) == 2, name
        r = read_json(str(p))
        assert r["verdict"] != "PASS_UNATTESTED" and reason in r["reasons"] and r["write_gate"] == "BLOCKED", name
    assert cli.main(trust_args(tmp_path, tclone, tmp_path / "ok.json", "--profile", prof, "--profile-sha256", psha, "--pinned-commit", head)) == 0
    unapproved = TM.gw_profile(tmp_path, tclone, state="DRAFT", human_approved=False)
    p = tmp_path / "rec-unapproved.json"
    assert cli.main(trust_args(tmp_path, tclone, p, "--profile", unapproved, "--profile-sha256", sha_file(unapproved))) == 2
    assert read_json(str(p))["verdict"] != "PASS_UNATTESTED"


# ---------------------------------------------------------------- (4) to (8) run decisions through run-state-decide
def decide(tmp_path, root, plan, name="decision.json"):
    pp, out = str(tmp_path / ("plan-" + name)), str(tmp_path / name)
    write_json(pp, plan)
    return cli.main(["run-state-decide", "--plan", pp, "--state-root", root, "--out", out]), read_json(out)


def test_4_analyze(run, tmp_path):
    code, d = decide(tmp_path, str(tmp_path / "empty-state"), plan_of(cand(run.uid, run.h)))
    assert code == 0 and d["outcome"] == "AI_ANALYSIS_NEEDED" and d["analyze_or_resume"] == [run.uid]
    assert d["items"][0]["action"] == "ANALYZE" and d["items"][0]["needs_ai"] is True


def test_5_resume(run, tmp_path):
    persist(run, "manifest", "agent_a")
    code, d = decide(tmp_path, run.root, plan_of(cand(run.uid, run.h)))
    assert code == 0 and d["analyze_or_resume"] == [run.uid] and d["items"][0]["action"] == "RESUME" and d["items"][0]["next_actions"] == ["AGENT_B"]
    # the stored state is never rewritten by a decision
    before = {p: open(os.path.join(dp, p), "rb").read() for dp, _d, fs in os.walk(run.root) for p in fs}
    decide(tmp_path, run.root, plan_of(cand(run.uid, run.h)), "again.json")
    assert before == {p: open(os.path.join(dp, p), "rb").read() for dp, _d, fs in os.walk(run.root) for p in fs}


def test_6_mixed_analyze_and_resume_needs_partial_for_a_single_run_directory(run, tclone, tmp_path, offline):
    persist(run, "manifest", "agent_a")
    other = "syn-release-v9.9.9"
    plan = plan_of(cand(run.uid, run.h), cand(other, "e" * 64))
    code, d = decide(tmp_path, run.root, plan)
    assert code == 0 and {i["update_id"]: i["action"] for i in d["items"]} == {run.uid: "RESUME", other: "ANALYZE"}
    assert sorted(d["analyze_or_resume"]) == sorted([run.uid, other])
    head = TM.head(tclone)
    rec = tmp_path / "trust.json"
    assert cli.main(trust_args(tmp_path, tclone, rec, "--repo-id-pin", str(RID), "--pinned-commit", head)) == 0
    dp = str(tmp_path / "decision.json")
    # the archive of one run directory holds one id of two: refused without --partial, accepted with it
    base = pack_args(run, tmp_path, rec, head, tmp_path / "a" / "h.tar", "--decision", dp, "--repo-dir", str(tclone))
    assert cli.main(base) == 2 and not (tmp_path / "a" / "h.tar").exists()
    ok = pack_args(run, tmp_path, rec, head, tmp_path / "b" / "h.tar", "--decision", dp, "--partial", "--repo-dir", str(tclone))
    assert cli.main(ok) == 0 and os.path.isfile(str(tmp_path / "b" / "h.tar"))
    assert cli.main(verify_args(tmp_path / "b" / "h.tar", head, "--expect-update-id", run.uid)) == 0


def test_7_no_updates_ends_the_run_without_analysis_or_handoff(run, tclone, tmp_path, offline):
    code, d = decide(tmp_path, str(tmp_path / "empty-state"), plan_of(outcome="NO_UPDATES"))
    assert code == 0 and d["outcome"] == "NO_AI_ANALYSIS" and d["analyze_or_resume"] == [] and d["items"] == []
    code, d = decide(tmp_path, str(tmp_path / "empty-state"), plan_of(cand(run.uid, run.h, decision="SKIP"), outcome="NO_UPDATES"), "skip.json")
    assert code == 0 and d["analyze_or_resume"] == []
    head = TM.head(tclone)
    rec = tmp_path / "trust.json"
    assert cli.main(trust_args(tmp_path, tclone, rec, "--repo-id-pin", str(RID), "--pinned-commit", head)) == 0
    out = tmp_path / "x" / "h.tar"
    # a handoff for a decision without work is refused (UPDATE_SET_MISMATCH): NO_UPDATES never produces an archive
    assert cli.main(pack_args(run, tmp_path, rec, head, out, "--decision", str(tmp_path / "decision.json"), "--repo-dir", str(tclone))) == 2
    assert not out.exists()


def test_7b_complete_state_is_deliver_only_and_needs_no_analysis(run, tmp_path):
    persist(run, "manifest", "agent_a", "agent_b", "integration", "record", "gate_result")
    code, d = decide(tmp_path, run.root, plan_of(cand(run.uid, run.h)))
    assert code == 0 and d["outcome"] == "NO_AI_ANALYSIS" and d["deliver_only"] == [run.uid] and d["analyze_or_resume"] == []


# ---------------------------------------------------------------- (8) several updates in one archive
def test_8_multiple_updates_one_archive_needs_the_whole_set(tmp_path, tclone, offline):
    m = MRun(tmp_path, 2)
    head = TM.head(tclone)
    rec = tmp_path / "trust.json"
    assert cli.main(trust_args(tmp_path, tclone, rec, "--repo-id-pin", str(RID), "--pinned-commit", head)) == 0
    pp, dp = str(tmp_path / "plan.json"), str(tmp_path / "decision.json")
    write_json(pp, plan_of(*[cand(u, m.hashes[u]) for u in m.uids]))
    assert cli.main(["run-state-decide", "--plan", pp, "--state-root", str(tmp_path / "es"), "--out", dp]) == 0
    assert sorted(read_json(dp)["analyze_or_resume"]) == m.uids
    out = tmp_path / "arch" / "multi.tar"
    args = ["handoff-pack", "--run-dir", m.out, "--plan", pp, "--decision", dp, "--trust-record", str(rec), "--package", PKG, "--target-commit", head,
            "--repo-id-pin", str(RID), "--manifest-dir", m.mdir, "--repo-dir", str(tclone), "--out", str(out)]
    assert cli.main(args) == 0
    ids = [x for u in m.uids for x in ("--expect-update-id", u)]
    assert cli.main(verify_args(out, head, *ids, "--out-dir", str(tmp_path / "v1"))) == 0
    assert cli.main(verify_args(out, head, "--expect-update-id", ",".join(m.uids), "--out-dir", str(tmp_path / "v2"))) == 0
    assert cli.main(verify_args(out, head, "--expect-update-id", m.uids[0], "--out-dir", str(tmp_path / "v3"))) == 1
    assert not (tmp_path / "v3").exists()
    man = read_json(str(tmp_path / "v1" / H.MANIFEST_FILE))
    assert sorted({d["update_id"] for d in man["delivery"]}) == m.uids
    # one decision id fewer than the run directory holds is refused unless --partial
    write_json(dp + ".one", {"analyze_or_resume": [m.uids[0]]})
    one = args[:args.index("--decision") + 1] + [dp + ".one"] + args[args.index("--decision") + 2:]
    one[one.index("--out") + 1] = str(tmp_path / "arch" / "one.tar")
    assert cli.main(one) == 2 and not (tmp_path / "arch" / "one.tar").exists()


# ---------------------------------------------------------------- (9) pack, verify, refetch, delivery-check in the Mac order
def test_9_handoff_to_delivery_check_in_the_documented_order(run, repo, tmp_path, offline, monkeypatch, capsys):
    head = git(repo, "rev-parse", "HEAD")
    rec = tmp_path / "work" / "trust.json"
    assert cli.main(trust_args(tmp_path, repo, rec, "--repo-id-pin", str(RID), "--pinned-commit", head)) == 0
    out = tmp_path / "arch" / "h.tar"
    assert cli.main(pack_args(run, tmp_path, rec, head, out, "--repo-dir", str(repo))) == 0
    vdir, hrep = tmp_path / "verified", tmp_path / "hrep.json"
    assert cli.main(verify_args(out, head, "--expect-update-id", run.uid, "--expect-package", PKG, "--out-dir", str(vdir), "--report", str(hrep))) == 0
    # refetch offline (files dir instead of the network, as in the existing stub tests)
    monkeypatch.setattr(cli.Registry, "load", classmethod(lambda cls, now=None: run.reg))
    monkeypatch.setattr(cli, "load_package", lambda *a: (CFG, QUALITY))
    fd, commit = tmp_path / "files", run.bundle["changelog_section"]["commit_sha"]
    (fd / commit).mkdir(parents=True)
    (fd / commit / "CHANGELOG.md").write_text(run.text)
    (fd / "api").mkdir()
    (fd / "api" / (TAGS.replace("/", "__") + ".json")).write_bytes(tags_resp("v1.1.0").body)
    (fd / "api" / (REL.replace("/", "__") + ".json")).write_bytes(releases_resp(("v1.1.0", False, False)).body)
    rrep = tmp_path / "rrep.json"
    assert cli.main(["handoff-refetch", "--verified-dir", str(vdir), "--handoff-report", str(hrep), "--package", PKG, "--report", str(rrep),
                     "--files-dir", str(fd), "--environment-label", "mac"]) == 0
    assert read_json(str(rrep))["overall"] == "INDEPENDENTLY_MATCHED"

    def dc(mode, *more):
        return cli.main(["delivery-check", "--verified-dir", str(vdir), "--handoff-report", str(hrep), "--refetch-report", str(rrep), "--repo-dir", str(repo),
                         "--definition", DEF_PATH, "--mode", mode, *more])

    plan_dir = tmp_path / "plan-out"
    assert dc("plan", "--out-dir", str(plan_dir)) == 0  # branch, files and commands before anything is copied
    plan = read_json(str(plan_dir / "delivery-plan.json"))
    branch = branch_name(run.uid, run.h)
    assert plan["branch"] == branch and plan["write_gate"] == "BLOCKED (unchanged)" and git(repo, "status", "--porcelain") == ""
    cmds = plan["commands"]
    idx = [next(i for i, c in enumerate(cmds) if m in c) for m in ("git fetch origin main", "git switch -c", "--mode pre-commit", "git add", "git commit",
                                                                    "--mode post-commit", "git push origin", "gh pr create --draft")]
    assert idx == sorted(idx) and len(set(idx)) == 8
    base = git(repo, "rev-parse", "origin/main")
    git(repo, "switch", "-q", "-c", branch, base)
    man = read_json(str(vdir / H.MANIFEST_FILE))
    # the verified directory holds the delivery bytes; place them exactly as the plan copy command does
    for d in man["delivery"]:
        if d["update_id"] == run.uid:
            dst = repo / d["repo_path"]
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(open(os.path.join(str(vdir), d["archive_path"]), "rb").read())
    capsys.readouterr()
    assert dc("pre-commit", "--base", base) == 0
    text = capsys.readouterr().out
    assert "base_sha=%s" % base in text and "commit=" not in text
    git(repo, "add", *[d["repo_path"] for d in man["delivery"] if d["update_id"] == run.uid])
    git(repo, "commit", "-q", "-m", "synthetic delivery")
    commit_sha = git(repo, "rev-parse", "HEAD")
    assert dc("post-commit", "--base", base) == 0
    assert "commit=%s" % commit_sha in capsys.readouterr().out
    assert git(repo, "remote", "get-url", "origin") == TM.GH  # nothing was pushed, no remote changed
