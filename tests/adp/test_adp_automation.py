"""Static checks on the inert automation (T6.1 to T6.4). Nothing is executed or registered.

No YAML library is installed, so the workflow files are read with a small indentation-based parser that is enough for
top-level keys and the children of `on:` and `permissions:`.
"""
import json
import re
from pathlib import Path

import pytest
from adp_helpers import KIRO_DEV_ENABLED

ROOT = Path(__file__).resolve().parents[2]
WF = ROOT / ".github" / "workflows"
OPS = ROOT / "docs" / "ops"
TEXT_FILES = [p for d in (WF, ROOT / ".github" / "ISSUE_TEMPLATE", OPS, ROOT / "docs" / "community") for p in sorted(d.rglob("*"))
              if p.is_file()]


def section(text, key, indent=0):
    """Lines (stripped of comments) nested under `key:` at the given indent."""
    out, inside = [], False
    for ln in text.splitlines():
        if not ln.strip() or ln.lstrip().startswith("#"):
            continue
        cur = len(ln) - len(ln.lstrip())
        if inside:
            if cur <= indent:
                break
            out.append(ln)
        elif cur == indent and re.match(r"^%s:(\s|$)" % re.escape(key), ln.strip()):
            inside = True
            if ln.strip() != key + ":":
                out.append(" " * (indent + 2) + ln.strip()[len(key) + 1:].strip())
    return out


def triggers(text):
    ls = section(text, "on")
    inline = [x.strip() for x in ls if x.strip() and not re.match(r"^[\w-]+:", x.strip())]
    return {m.group(1) for x in ls if (m := re.match(r"^\s{2}([\w-]+):", x))} | set(
        re.findall(r"[\w-]+", " ".join(inline)))


@pytest.fixture(scope="module")
def wf():
    return {p.name: p.read_text(encoding="utf-8") for p in WF.glob("*.yml")}


def test_only_expected_workflows(wf):
    assert sorted(wf) == ["auto-deploy-pages.yml", "build.yml", "deploy-pages.yml", "deploy-preview-pages.yml"]


def test_no_schedule_trigger_anywhere(wf):
    for name, t in wf.items():
        assert "schedule" not in triggers(t), name
        assert not re.search(r"^\s*-?\s*cron\s*:", t, re.M), name


def test_build_workflow_cannot_deploy(wf):
    t = wf["build.yml"]
    assert triggers(t) <= {"pull_request", "push"}
    perms = [x.strip() for x in section(t, "permissions")]
    assert perms == ["contents: read"]
    assert not re.search(r"deploy-pages|upload-pages-artifact|pages:\s*write|id-token", t)


def test_merge_to_main_alone_cannot_deploy(wf):
    t = wf["deploy-pages.yml"]
    assert triggers(t) == {"workflow_dispatch"}  # no push, no pull_request, no schedule, no workflow_run
    assert "branches" not in "\n".join(section(t, "on"))
    jobs = section(t, "jobs")
    # every job is gated by the explicit human-set repository variable
    job_names = [m.group(1) for ln in jobs if (m := re.match(r"^\s{2}([\w-]+):\s*$", ln))]
    assert job_names == ["build", "deploy"]
    gate = "vars.ADP_PAGES_DEPLOY_ENABLED == 'true'"
    for name in job_names:
        body = section("\n".join(jobs), name, indent=2)
        assert any(gate in ln and ln.strip().startswith("if:") for ln in body if len(ln) - len(ln.lstrip()) == 4), name
    # the workflow level token is read-only; write scopes exist only on the deploy job
    assert [x.strip() for x in section(t, "permissions")] == ["contents: read"]
    top_level_perm = [ln for ln in t.splitlines() if re.match(r"^permissions:", ln)]
    assert len(top_level_perm) == 1
    assert t.count("pages: write") == 1 and t.count("id-token: write") == 1


def test_no_env_dumps_or_secret_echo():
    bad = re.compile(r"\bprintenv\b|(^|[\s;&|`(])env\s*($|[|;&>)])|\bset\s+-x\b|os\.environ|process\.env|\bexport\s+-p\b|\bdeclare\s+-x\b|toJSON\(\s*(secrets|env|vars)|echo\s+.*secrets\.",
                     re.M)
    for p in TEXT_FILES:
        if p.suffix in (".yml", ".yaml"):
            for ln in p.read_text(encoding="utf-8").splitlines():
                if ln.strip().startswith("#"):
                    continue
                assert not bad.search(ln), "%s: %s" % (p.name, ln)


def test_no_secrets_referenced(wf):
    for name, t in wf.items():
        assert "secrets." not in t.replace("secrets.GITHUB_TOKEN", ""), name


def test_no_em_dashes_in_new_content():
    for p in TEXT_FILES:
        if p.suffix == ".gz":  # the committed WP10 analysis archives (docs/ops/wp10-results/*/analysis-archive.tar.gz) are binary
            continue
        assert "\u2014" not in p.read_text(encoding="utf-8"), p


@pytest.mark.parametrize("pkg", ["aidlc", "kiro"])
def test_scheduled_task_definition_is_inert_and_complete(pkg):
    d = json.loads((OPS / "scheduled-tasks" / (pkg + ".json")).read_text(encoding="utf-8"))
    assert d["package"] == pkg and d["enabled"] is False and d["status"] == "NOT_REGISTERED"
    assert d["repository"]["fresh_clone_each_run"] is True and d["repository"]["clone"].startswith("git clone https://")
    ids = [s["id"] for s in d["steps"]]
    assert ids[:2] == ["clone", "sha_check"]
    assert "rev-parse HEAD" in d["steps"][1]["action"]
    assert "never NO_UPDATES" in d["outcome_rules"]["COLLECTION_FAILED"]
    assert "COMPLETE" in d["outcome_rules"]["NO_UPDATES"]
    assert d["credit_logging"]["required"] is True and "NOT_MEASURED" in d["credit_logging"]["credits_source_values"]
    assert "schedule" in d and d["failure_logging"]["renderer"] == "adp.oplog.render_failure_issue"


def test_sources_remain_disabled():
    srcs = json.loads((ROOT / "sources.json").read_text(encoding="utf-8"))["sources"]
    assert {s["source_id"] for s in srcs if s["enabled"]} == {"aidlc-git-files", "aidlc-pinned-files", "aidlc-release-meta", "aidlc-tags", "kiro-crew-git-files", "kiro-crew-git-tags"} | KIRO_DEV_ENABLED  # formally enabled 2026-12-11; nothing else


def test_issue_templates_include_correction_and_deletion():
    t = (ROOT / ".github" / "ISSUE_TEMPLATE" / "correction-request.yml").read_text(encoding="utf-8")
    assert "Deletion request" in t and "Correction" in t
    assert (ROOT / ".github" / "ISSUE_TEMPLATE" / "config.yml").exists()


def test_runbook_docs_exist_and_state_read_only():
    rr = (OPS / "ruleset-recheck.md").read_text(encoding="utf-8")
    assert "read-only" in rr.lower() and "NOT_EXECUTED" in rr
    assert (OPS / "discussions-giscus-setup.md").exists()
    assert (ROOT / "docs" / "community" / "policy.md").exists()
