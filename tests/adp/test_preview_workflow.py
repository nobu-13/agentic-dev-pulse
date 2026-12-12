"""Text-level checks of the manual preview workflow and of the unchanged official workflows (no YAML parser needed)."""
import re
from pathlib import Path

WF = Path(__file__).resolve().parents[2] / ".github" / "workflows"
TEXT = (WF / "deploy-preview-pages.yml").read_text()
CODE = "\n".join(l for l in TEXT.splitlines() if not l.lstrip().startswith("#"))


def job_block(name):
    m = re.search(rf"^  {name}:\n(.*?)(?=^  \w[\w-]*:\n|\Z)", CODE, re.S | re.M)
    assert m, name
    return m.group(1)


def test_dispatch_only():
    on = re.search(r"^on:\n(.*?)(?=^\S)", CODE, re.S | re.M).group(1)
    assert re.findall(r"^  (\w+):", on, re.M) == ["workflow_dispatch"]
    for bad in ("push", "pull_request", "schedule", "workflow_run", "repository_dispatch"):
        assert not re.search(rf"^\s+{bad}\s*:", CODE, re.M), bad


def test_confirm_input_required_and_gated():
    assert re.search(r"confirm:\n(?:\s+.*\n)*?\s+required: true", CODE)
    for job in ("build", "deploy"):
        cond = re.search(r"^    if: (.*)$", job_block(job), re.M).group(1)
        assert "inputs.confirm == 'DEPLOY-PREVIEW-SYNTHETIC'" in cond
        assert "vars.ADP_PREVIEW_DEPLOY_ENABLED == 'true'" in cond
        assert "github.ref == 'refs/heads/feat/phase1-autonomous-mvp'" in cond
        assert "github.ref != " not in cond and "startsWith" not in cond
    assert CODE.count("github.ref == 'refs/heads/feat/phase1-autonomous-mvp'") == 2


def test_permissions_least_privilege():
    top = re.search(r"^permissions:\n((?:  .*\n)+)", CODE, re.M).group(1)
    assert top.split() == ["contents:", "read"]
    assert "pages:" not in job_block("build") and "id-token" not in job_block("build")
    assert "permissions" not in job_block("build")
    d = job_block("deploy")
    assert "pages: write" in d and "id-token: write" in d
    assert len(re.findall(r"pages: write", CODE)) == 1 and len(re.findall(r"id-token: write", CODE)) == 1


def test_no_secrets_or_env_dump():
    assert "secrets." not in CODE
    for bad in (r"printenv", r"(^|[\s;&|])env(\s|$)(?!:)", r"set -x", r"export -p", r"declare -p"):
        for line in CODE.splitlines():
            if line.strip().startswith(("env:",)):
                continue
            assert not re.search(bad, line), (bad, line)


def test_concurrency_and_environment():
    assert re.search(r"concurrency:\n  group: pages\n  cancel-in-progress: false", CODE)
    assert re.search(r"environment:\n      name: github-pages\n      url: \$\{\{ steps\.deployment\.outputs\.page_url \}\}", CODE)


def test_pinned_actions():
    uses = sorted(set(re.findall(r"uses: (\S+)", CODE)))
    assert uses == ["actions/checkout@v4", "actions/deploy-pages@v4", "actions/setup-node@v4",
                    "actions/setup-python@v5", "actions/upload-pages-artifact@v3"]
    assert 'node-version: "22"' in CODE
    assert "persist-credentials: false" in CODE


def test_env_and_publication_gate_untouched():
    for kv in ('ADP_PREVIEW_DEPLOY: "1"', "ADP_BASE: /agentic-dev-pulse/preview/", "ADP_SITE_URL: https://nobu-13.github.io",
               "ADP_SITE_DATA: preview-data/synthetic-v1", "ADP_OUT_DIR: ../preview-build/preview"):
        assert kv in CODE, kv
    assert "ADP_REQUIRE_PUBLISHED" not in CODE
    assert "publish-check" not in CODE and "HUMAN_APPROVED" not in CODE


def test_steps_present():
    for s in ("npm ci", "git diff --exit-code site/preview-data", "npm run build", "preview_artifact.py assemble",
              "preview_artifact.py inspect", "refusing to overwrite", "data-adp-preview-root",
              "curl -sS -m 20"):
        assert s in CODE, s
    assert "path: preview-build" in CODE
    assert CODE.index("preview_artifact.py inspect") < CODE.index("upload-pages-artifact")


def test_official_deploy_workflow_unchanged_guards():
    t = (WF / "deploy-pages.yml").read_text()
    assert "github.ref == 'refs/heads/main'" in t
    assert 'ADP_REQUIRE_PUBLISHED: "1"' in t
    assert "publish-check" in t
    assert "ADP_PAGES_DEPLOY_ENABLED" in t


def test_official_site_guard_fails_closed_in_both_jobs():
    for job in ("build", "deploy"):
        b = job_block(job)
        assert "Pre-flight official site guard" in b, job
        assert '[ "$code" = "404" ]' in b
        assert '[ "$code" = "200" ] && grep -q \'data-adp-preview-root\' "$body"' in b
        # anything else falls into the final else branch that exits 1
        assert re.search(r"else\n\s+echo \"[^\n]*refusing to overwrite[^\n]*\"\n\s+exit 1\n\s+fi", b)
        assert 'if [ "$code" = "200" ] && !' not in b
    build = job_block("build")
    assert build.index("Pre-flight official site guard") < build.index("upload-pages-artifact")
    deploy = job_block("deploy")
    assert deploy.index("Pre-flight official site guard") < deploy.index("actions/deploy-pages")
