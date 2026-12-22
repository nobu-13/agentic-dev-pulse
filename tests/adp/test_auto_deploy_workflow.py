"""Automatic Pages deployment: implemented, disabled by default, main only. Text-level checks (no YAML parser is installed)
plus unit tests of the SHA-order guard and the smoke check."""
import re
import subprocess
from pathlib import Path

from adp import deploy_guard as DG

ROOT = Path(__file__).resolve().parents[2]
TEXT = (ROOT / ".github" / "workflows" / "auto-deploy-pages.yml").read_text(encoding="utf-8")
CODE = "\n".join(l for l in TEXT.splitlines() if not l.lstrip().startswith("#"))
ALL = {p.name: p.read_text(encoding="utf-8") for p in (ROOT / ".github" / "workflows").glob("*.yml")}


def job(name):
    m = re.search(rf"^  {name}:\n(.*?)(?=^  \w[\w-]*:\n|\Z)", CODE, re.S | re.M)
    assert m, name
    return m.group(1)


def test_triggers_only_completed_build_runs_no_pull_request():
    on = re.search(r"^on:\n(.*?)(?=^\S)", CODE, re.S | re.M).group(1)
    assert re.findall(r"^  (\w+):", on, re.M) == ["workflow_run"]
    assert "workflows: [build]" in on and "types: [completed]" in on
    for bad in ("pull_request", "push", "schedule", "workflow_dispatch"):
        assert not re.search(rf"^\s+{bad}\s*:", CODE, re.M), bad


def test_build_job_needs_green_main_push_and_both_variables():
    cond = re.search(r"^    if: (.*)$", job("build"), re.M).group(1)
    for part in ("workflow_run.conclusion == 'success'", "workflow_run.event == 'push'", "workflow_run.head_branch == 'main'",
                 "vars.ADP_PAGES_DEPLOY_ENABLED == 'true'", "vars.ADP_AUTO_DEPLOY == 'enabled'"):
        assert part in cond, part
    # the existing switch alone is not enough, and the new one alone is not enough
    assert cond.count("&&") == 4 and "||" not in cond


def test_deploy_job_depends_on_build_and_only_its_verdict():
    d = job("deploy")
    assert re.search(r"^    needs: build$", d, re.M)
    assert "needs.build.outputs.proceed == 'true'" in d


def test_checkout_is_the_tested_commit_never_a_branch_name():
    refs = re.findall(r"^\s+ref: (.*)$", CODE, re.M)
    assert refs and all(r == "${{ github.event.workflow_run.head_sha }}" for r in refs)


def test_permissions_are_read_only_except_the_deploy_job():
    assert re.search(r"^permissions:\n  contents: read\n", CODE, re.M)
    assert "pages: write" not in job("build") and "id-token" not in job("build")
    assert CODE.count("pages: write") == 1 and CODE.count("id-token: write") == 1
    assert not re.search(r"(contents|pull-requests|issues|actions|checks|statuses): write", CODE)


def test_concurrency_group_pages_never_cancels():
    assert re.search(r"concurrency:\n\s+group: pages\n\s+cancel-in-progress: false", job("deploy"))


def test_publication_gate_without_approval_comments_or_registry():
    assert "publish-check --merge-context main" in CODE and 'ADP_REQUIRE_PUBLISHED: "1"' in CODE
    assert CODE.index("publish-check") < CODE.index("npm run build")
    for word in ("approval-check", "--live", "pull-requests", "ledger", "anchor", "receipt"):
        assert word not in CODE, word
    assert "uses: actions/deploy-pages@v4" in CODE and "uses: actions/upload-pages-artifact@v3" in CODE


def test_order_guard_and_smoke_steps_exist():
    assert "adp.deploy_guard guard" in job("build") and "adp.deploy_guard guard" in job("deploy")
    assert job("deploy").index("adp.deploy_guard guard") < job("deploy").index("actions/deploy-pages")
    assert "adp.deploy_guard smoke" in job("deploy")


def test_no_other_workflow_can_deploy_on_push_or_pull_request():
    for name, t in ALL.items():
        if name == "auto-deploy-pages.yml":
            continue
        code = "\n".join(l for l in t.splitlines() if not l.lstrip().startswith("#"))
        if name != "build.yml":
            assert not re.search(r"^\s+(push|pull_request|workflow_run):", code, re.M), name
        else:
            assert "deploy-pages" not in code and "pages: write" not in code


def test_ga4_stays_off():
    for t in ALL.values():
        assert not re.search(r"PUBLIC_GA_MEASUREMENT_ID:[ \t]*\S", re.sub(r"\$\{\{\s*vars\.PUBLIC_GA_MEASUREMENT_ID\s*\}\}", "", t))


def test_guard_decides_by_order():
    anc = {"old"}
    assert DG.decide("tip", "tip", lambda s: False) == DG.DEPLOY
    assert DG.decide("old", "tip", lambda s: s in anc) == DG.SKIP_SUPERSEDED
    assert DG.decide("branch", "tip", lambda s: s in anc) == DG.REFUSE
    assert DG.decide("", "tip", lambda s: True) == DG.REFUSE
    assert DG.decide("tip", "", lambda s: True) == DG.REFUSE


def _git(cwd, *a):
    return subprocess.run(("git",) + a, cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


def test_guard_on_a_real_repository(tmp_path, monkeypatch):
    _git(tmp_path, "init", "-q", "-b", "main")
    for k, v in (("user.email", "t@example.invalid"), ("user.name", "t")):
        _git(tmp_path, "config", k, v)
    shas = []
    for n in range(2):
        (tmp_path / "f").write_text(str(n))
        _git(tmp_path, "add", "f")
        _git(tmp_path, "commit", "-q", "-m", str(n))
        shas.append(_git(tmp_path, "rev-parse", "HEAD"))
    _git(tmp_path, "checkout", "-q", "-b", "side", shas[0])
    (tmp_path / "g").write_text("x")
    _git(tmp_path, "add", "g")
    _git(tmp_path, "commit", "-q", "-m", "side")
    side = _git(tmp_path, "rev-parse", "HEAD")
    _git(tmp_path, "checkout", "-q", "main")
    monkeypatch.chdir(tmp_path)
    assert DG.git_decide(shas[1], "main") == DG.DEPLOY
    assert DG.git_decide(shas[0], "main") == DG.SKIP_SUPERSEDED
    assert DG.git_decide(side, "main") == DG.REFUSE
    assert DG.git_decide(shas[1], "no-such-ref") == DG.REFUSE


def test_smoke_check_retries_then_passes_or_fails():
    calls = []

    def flaky(url):
        calls.append(url)
        return (404, "") if len(calls) < 3 else (200, "<title>Agentic Dev Pulse</title>")
    waits = []
    assert DG.smoke_check(flaky, "https://x.example/", attempts=5, wait=1, sleep=waits.append)[0] is True
    assert len(calls) == 3 and waits == [1, 1]
    assert DG.smoke_check(lambda u: (200, "other site"), "https://x", attempts=2, wait=0, sleep=lambda s: None)[0] is False
    def boom(u):
        raise OSError("down")
    ok, detail = DG.smoke_check(boom, "https://x", attempts=2, wait=0, sleep=lambda s: None)
    assert ok is False and "down" in detail


def test_smoke_cli_refuses_non_https():
    assert DG.main(["smoke", "--url", "http://example.invalid/"]) == 1


def test_build_diff_protects_approved_records_and_auto_deploy_relies_on_build():
    b = ALL["build.yml"]
    assert "--diff-filter=MDRT" in b and "data/site-data/updates" in b and "data/updates" in b
    a = ALL["auto-deploy-pages.yml"]
    assert "approval-check" not in a and "workflows: [build]" in a.replace('"', "").replace("'", "")


def test_ga4_id_only_on_official_build_steps():
    marker = "PUBLIC_GA_MEASUREMENT_ID: ${{ vars.PUBLIC_GA_MEASUREMENT_ID }}"
    assert re.search(r"- if: [^\n]*\n\s+run: npm run build\n\s+env:\n\s+" + re.escape(marker), job("build"))
    assert CODE.count(marker) == 1 and CODE.count("PUBLIC_GA_MEASUREMENT_ID") == 2
    # the test step keeps its own env and does not get the ID
    assert re.search(r"run: npm test\n\s+env:\n\s+ADP_REQUIRE_PUBLISHED: \"\"\n\s+ADP_SITE_DATA: \"\"", job("build"))
    for n in ("build.yml", "deploy-preview-pages.yml"):
        assert "PUBLIC_GA_MEASUREMENT_ID" not in ALL[n], n
