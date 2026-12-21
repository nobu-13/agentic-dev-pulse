"""Phase 2 integration, Track E (WP8-A contract: connected but disabled).

Old contract: the Kiro code added by PR #18 is synthetic-only and not connected to production at all until WP8.
New contract: it is connected through ONE explicit path (adp.kiro_pipeline, run by hand) to the production Run State, limits and prompt
contract generation, and stays disabled: every Kiro source is enabled:false, the default CLI, Scheduled Task and AI-DLC run do not reach it,
and its EXECUTE mode is refused while a Kiro source is disabled. The negative checks below are unchanged; the connection is pinned by an allow list.

Static and offline. Nothing here starts a run, a scheduled task or an AI analysis. Each test names the contract it protects."""
import ast
import json
import os
import re
from pathlib import Path

import pytest
from adp import agentic as AG
from adp import kiro_analysis as K
from adp import registry as R
from adp.registry import Registry
from adp.util import REPO_ROOT
from adp_helpers import NOW, KIRO_DEV_ENABLED
from kiro_synth_registry import synthetic_registry
from test_adp_agentic import _prepare

ROOT = Path(REPO_ROOT)
SRC = ROOT / "src" / "adp"
AIDLC_ENABLED = {"aidlc-git-files", "aidlc-pinned-files", "aidlc-release-meta", "aidlc-tags"}
CREW_ENABLED = {"kiro-crew-git-files", "kiro-crew-git-tags"} | KIRO_DEV_ENABLED  # enabled by the owner (approval comment PR 18 issuecomment-7860922052)
KIRO_MODULES = sorted(p.stem for p in SRC.glob("kiro_*.py"))


def _imports(path):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    out = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            out |= {a.name.split(".")[-1] for a in n.names}
        elif isinstance(n, ast.ImportFrom):
            out |= {a.name for a in n.names} | ({n.module.split(".")[-1]} if n.module else set())
    return out


def _non_kiro_python():
    return [p for p in sorted(SRC.glob("*.py")) if not p.stem.startswith("kiro_")] + sorted((ROOT / "scripts").glob("*.py"))


# ---- sources: every Kiro source is disabled, the four AI-DLC sources are the ones enabled -------------------------------------------------------

def test_only_the_two_crew_sources_are_enabled_and_every_other_kiro_source_has_no_enablement_record():
    reg = Registry.load()
    kiro = [s for s in reg.sources() if s["package_id"] == "kiro"]
    assert len(kiro) == 14 and all(s["enabled"] is (s["source_id"] in CREW_ENABLED) for s in kiro)
    others = [s for s in kiro if s["source_id"] not in CREW_ENABLED]
    assert all(s["enabled_by"] is None and s["verified_by"] is None and s["enabled_at"] is None for s in others)
    assert all(s["enabled_by"] and s["verified_by"] and s["enabled_at"] and s["verified_at"] for s in kiro if s["source_id"] in CREW_ENABLED)
    raw = json.loads((ROOT / "sources.json").read_text(encoding="utf-8"))["sources"]
    assert [s["source_id"] for s in raw if s["package_id"] == "kiro" and s["enabled"]] == ["kiro-changelog-feed", "kiro-changelog-md", "kiro-changelog-ide-md", "kiro-changelog-cli-md",
                                                                                         "kiro-changelog-web-md", "kiro-blog-feed", "kiro-crew-git-tags", "kiro-crew-git-files"]
    pkg = json.loads((ROOT / "packages" / "kiro" / "package.json").read_text(encoding="utf-8"))
    assert sorted(pkg["source_ids"]) == sorted(s["source_id"] for s in kiro)
    for s in others:
        assert R.check_stage(s, "collect", NOW) == (False, "SOURCE_DISABLED"), s["source_id"]


def test_the_enabled_sources_are_the_four_aidlc_sources_of_the_current_config_and_the_two_crew_sources():
    reg = Registry.load()
    enabled = {s["source_id"] for s in reg.sources() if s["enabled"]}
    assert enabled == AIDLC_ENABLED | CREW_ENABLED
    pkg = json.loads((ROOT / "packages" / "aidlc" / "package.json").read_text(encoding="utf-8"))
    assert AIDLC_ENABLED <= set(pkg["source_ids"]) and all(reg.get(i)["package_id"] == ("kiro" if i in CREW_ENABLED else "aidlc") for i in enabled)
    assert reg.packages() == ["aidlc", "kiro"]


# ---- the production CLI and the shared gates do not reach the Kiro modules ------------------------------------------------------------------------

def test_no_production_module_or_script_imports_a_kiro_module_except_the_lazy_cli_entry():
    # WP8-A final: adp.cli may import adp.kiro_cli, and only inside a function (lazy). Nothing else, nowhere else.
    offenders = {p.name: sorted(_imports(p) & set(KIRO_MODULES)) for p in _non_kiro_python()
                 if p.name != "cli.py" and _imports(p) & set(KIRO_MODULES)}
    assert offenders == {}, offenders
    tree = ast.parse((SRC / "cli.py").read_text(encoding="utf-8"))
    top = {a.name for n in tree.body if isinstance(n, (ast.Import, ast.ImportFrom)) for a in n.names} | \
        {n.module for n in tree.body if isinstance(n, ast.ImportFrom) and n.module}
    assert not (top & set(KIRO_MODULES)), top
    assert _imports(SRC / "cli.py") & set(KIRO_MODULES) == {"kiro_cli"}
    # the exceptions are exactly the Phase 2 modules that name each other, and the permission gate they share with the registry
    # WP8-A final Tracks C to E: only kiro_cli, the explicit Kiro entry, runs the shared Agent, Gate and Delivery code (adp.delivery_run, adp.trust, adp.pipeline), because
    # the Kiro Draft PR contract must go through that code and no Kiro copy of it exists. It still imports neither adp.cli, scheduled nor handoff_delivery.
    for p in SRC.glob("kiro_*.py"):
        banned = {"cli", "scheduled", "delivery_run", "trust", "handoff_delivery", "pipeline"}
        if p.stem == "kiro_cli":
            banned = {"cli", "scheduled", "handoff_delivery"}
        assert not (_imports(p) & banned), p.name


# The only production modules a Kiro module may import. Everything here except the two WP8-A entries (marked) was already imported before WP8-A.
ALLOWED_PRODUCTION_IMPORTS = {
    "kiro_analysis": {"permission_gate"}, "kiro_approval": {"permission_gate", "registry", "schema", "util"}, "kiro_backfill": {"adapters", "util"},
    "kiro_collect": {"adapters", "util"}, "kiro_dedupe": {"util"}, "kiro_division": {"util"},
    "kiro_dryrun": {"adapters", "collection", "division", "permission_gate", "plan", "registry", "schema", "util",
                    "generator_contracts"},  # WP8-A: generator_contracts (one prompt generation with main)
    "kiro_feed": {"adapters", "permission_gate", "registry", "util"}, "kiro_html": {"adapters", "util"}, "kiro_identity": {"util"},
    "kiro_pinning": {"schema", "util"}, "kiro_release": {"util"}, "kiro_review": {"permission_gate", "util"}, "kiro_revision_compat": {"util"},
    "kiro_run_state": {"util"}, "kiro_scope": {"adapters", "gate", "permission_gate", "schema", "util"}, "kiro_transport": {"adapters"},
    "kiro_update_detect": {"util"}, "kiro_view": {"permission_gate", "publish_check", "registry", "schema", "util"},  # WP8-A: a REAL view reuses publish_check.check_published (read only), no approval of its own
   
    "kiro_view_adapter": set(),  # WP8-A final: converts a common-path record to the Kiro UI input; imports Kiro modules only
    "kiro_cli": {"adapters", "agentic", "backfill", "backfill_kiro", "delivery", "delivery_run", "github_source", "input_manifest", "kiro_pipeline", "kiro_run_state", "limits", "net_transport", "package", "permission_gate",
                 "pipeline", "registry", "run_state", "trust", "util"},  # WP8-A final: the lazy kiro-run entry, the shared bundle builder and the shared delivery contract
    "kiro_web": {"adapters", "agentic", "util"},  # WP9: the kiro.dev Markdown index and feed adapter (EndpointGuard of adapters, hashing helpers of util); WP10: agentic (chunking and the bundle constants of the per-entry Input Bundle; agentic itself names no Kiro module)
    "kiro_net_state": {"util"},  # WP8-A final: persists the 403/429 stop in the Kiro run state; imports no transport module
    "kiro_pipeline": {"generator_contracts", "limits", "registry", "run_state", "util"},  # WP8-A: the explicit path to the production Run State
}


def test_kiro_modules_reach_production_modules_only_through_the_wp8a_allow_list():
    prod = {p.stem for p in SRC.glob("*.py") if not p.stem.startswith("kiro_") and p.stem != "__init__"}
    for p in SRC.glob("kiro_*.py"):
        extra = (_imports(p) & prod) - ALLOWED_PRODUCTION_IMPORTS[p.stem]
        assert not extra, (p.name, sorted(extra))
    assert "kiro_pipeline" in KIRO_MODULES and "adp.kiro_pipeline" in (SRC / "kiro_pipeline.py").read_text(encoding="utf-8")


def test_kiro_pipeline_is_explicit_only_and_defaults_to_dry_run():
    src = (SRC / "kiro_pipeline.py").read_text(encoding="utf-8")
    assert 'default=MODE_DRY_RUN' in src and "execute_refusal" in src and "evidence_guard" not in src
    assert "import socket" not in src and "http.client" not in src and "urllib" not in src and "subprocess" not in src
    for name in ("cli.py", "scheduled.py", "delivery_run.py", "agentic.py"):
        assert "kiro_pipeline" not in (SRC / name).read_text(encoding="utf-8"), name


def test_the_production_cli_has_one_explicit_kiro_command_and_no_other_kiro_name():
    # Old contract: cli.py names no kiro module and has no kiro command. New contract (property, see test_adp_kiro_cli_isolation.py): the only
    # Kiro command is `kiro-run`, the only Kiro module it names is kiro_cli, and it is imported lazily inside the command branches.
    text = (SRC / "cli.py").read_text(encoding="utf-8")
    assert not re.search(r"stub_agent|kiro_analysis|kiro_run_state|kiro_pipeline|kiro_dryrun", text)
    assert set(re.findall(r"kiro_\w+", text)) <= {"kiro_cli", "kiro_args"}
    cmds = set(re.findall(r'add_parser\("([\w-]+)"', text))
    assert {c for c in cmds if "kiro" in c} == {"kiro-run"}, cmds


def test_runtime_gate_and_delivery_gate_modules_do_not_know_the_kiro_modules():
    for name in ("trust.py", "delivery_run.py", "delivery.py", "handoff_delivery.py", "scheduled.py", "remote_state.py", "run_state.py",
                 "publish_check.py", "approval_check.py", "deploy_guard.py", "generator_contracts.py"):
        src = (SRC / name).read_text(encoding="utf-8")
        assert not re.search(r"\b(%s)\b" % "|".join(KIRO_MODULES), src), name
        assert "evidence_guard" not in src, name  # the guard is a test and CI check, not a Runtime Gate or Delivery Gate step


def test_kiro_run_state_is_not_the_production_run_state():
    # the production run state (adp.run_state, schema adp-run-state/v1) and the Kiro one (adp-kiro-run-state/v1) share no code and no root
    kiro_src = (SRC / "kiro_run_state.py").read_text(encoding="utf-8")
    prod_src = (SRC / "run_state.py").read_text(encoding="utf-8")
    assert "adp-kiro-run-state/v1" in kiro_src and "adp-kiro-run-state/v1" not in prod_src
    assert "run_state" not in _imports(SRC / "kiro_run_state.py") and "kiro_run_state" not in prod_src
    # evidence/runs/kiro holds committed per-update run state (run-state-persist, adp.run_state layout <update_id>/<content8>/), never the Kiro Run State
    committed = ROOT / "evidence" / "runs" / "kiro"
    assert all("adp-kiro-run-state/v1" not in p.read_text(encoding="utf-8") for p in committed.rglob("*.json"))
    assert all(len(p.relative_to(committed).parts) == 3 for p in committed.rglob("*") if p.is_file())


# ---- the deterministic stub is not a real agent analysis ---------------------------------------------------------------------------------------

def _stub_docs():
    b = K.build_input("syn-iso-1", [{"source_id": "syn-src-1", "locator": "synthetic#1",
                                     "text": "Kiro introduces a new spec feature for teams. The release is in preview."}], synthetic_registry(["syn-src-1"]))
    a, bb = K.stub_agent("A", b), K.stub_agent("B", b)
    final, _ = K.integrate(a, bb, b)
    return b, (a, bb, final)


def test_stub_output_is_marked_synthetic_and_not_ai_generated():
    b, docs = _stub_docs()
    assert b["synthetic"] is True
    for d in docs:
        assert d["synthetic"] is True and d["model"]["ai_generated"] is False and d["model"]["name"].startswith("stub-")


def test_a_stub_document_that_claims_to_be_real_is_refused():
    b, (a, _, final) = _stub_docs()
    assert K.validate_analysis(final, b) == []
    real_claim = json.loads(json.dumps(final))
    real_claim["synthetic"] = False
    assert ("NOT_SYNTHETIC", "") in K.validate_analysis(real_claim, b)


def test_the_production_analysis_path_refuses_a_stub_document(tmp_path):
    _, _, _, bundle = _prepare(tmp_path)
    _, (a, bb, final) = _stub_docs()
    for doc in (a, bb, final):
        assert AG.validate_analysis_output(doc, bundle), "a Kiro stub document passed the production output validation"


def test_only_kiro_modules_and_tests_use_the_stub_agents():
    users = [p.name for p in list(SRC.glob("*.py")) + list((ROOT / "scripts").glob("*.py")) if re.search(r"\bstub_agent\b", p.read_text(encoding="utf-8"))]
    assert users and all(u.startswith("kiro_") for u in users) and "kiro_analysis.py" in users, users


# ---- Kiro synthetic data stays out of the default production build -------------------------------------------------------------------------------

def test_default_production_data_holds_only_aidlc_and_no_synthetic_or_kiro_record():
    # The AI-DLC records are exactly the 34 registered ones. Any other record in data/ must belong to a registered package (packages/<id>/),
    # be REAL and approved, and no synthetic or preview artefact may reach data/ (the original "no Kiro id" rule became "no unregistered
    # or synthetic record" when Kiro records were published as a registered package).
    from adp import publish_check as PC
    from adp_helpers import aidlc_ids, non_aidlc_records
    idx = json.loads((ROOT / "data" / "site-data" / "index.json").read_text(encoding="utf-8"))
    aidlc = [i for i in idx["items"] if i.get("package") == "aidlc"]
    assert len(aidlc) == 34 and all(i["update_id"].startswith("aidlc-") for i in aidlc)
    assert sorted(i["update_id"] for i in aidlc) == sorted(aidlc_ids())
    assert idx["data_origin"] == "REAL" and all(i["data_origin"] == "REAL" for i in idx["items"])
    packages = {p.parent.name for p in (ROOT / "packages").glob("*/package.json")}
    others = non_aidlc_records()
    assert {i["update_id"] for i in idx["items"]} == set(aidlc_ids()) | {r["update_id"] for r in others}
    for r in others:
        assert r["package"] in packages and not r.get("synthetic") and r["review_status"] == "APPROVED", r["update_id"]
        assert not r["update_id"].startswith("aidlc-"), r["update_id"]
    registered_ids = set(aidlc_ids()) | {r["update_id"] for r in others}
    for p in sorted((ROOT / "data").rglob("*.json")):
        text = p.read_text(encoding="utf-8")
        assert not re.search(r'"synthetic":\s*true|kiro-run-state|adp-kiro-', text), p.relative_to(ROOT)
        assert "kiro_synthetic" not in p.as_posix() and "preview" not in p.relative_to(ROOT / "data").parts, p
        if "/kiro-" in p.as_posix():  # only the files of registered package records carry a kiro- name
            rel = p.relative_to(ROOT / "data").parts
            uid = rel[1] if rel[0] == "updates" else rel[2][:-5]
            assert rel[0] in ("updates", "site-data") and uid in registered_ids, p
    assert PC.check_published(str(ROOT / "data"), merge_context="main") == []


def test_kiro_fixtures_and_synthetic_registries_live_under_tests_only():
    fixtures = [p for p in ROOT.rglob("*") if p.is_dir() and p.name == "kiro_synthetic"]
    assert fixtures and all(ROOT / "tests" in p.parents for p in fixtures), fixtures
    for d in ("data", "docs/evidence/phase-1", "schemas", "packages", "sources.json"):
        t = ROOT / d
        files = [t] if t.is_file() else [f for f in t.rglob("*") if f.is_file() and f.suffix in (".json",)]
        for f in files:
            assert "kiro_synthetic" not in f.read_text(encoding="utf-8", errors="replace"), f


def test_site_build_default_reads_published_data_only():
    load = (ROOT / "site" / "src" / "lib" / "load.ts").read_text(encoding="utf-8")
    assert 'PUBLISHED_SITE_DATA = "../data/site-data"' in load
    assert "kiro_synthetic" not in load and "synthetic" not in load.split("PUBLISHED_SITE_DATA", 1)[0]


# ---- Scheduled Task contract is preserved ------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("name", ["aidlc", "kiro"])
def test_scheduled_task_contract_is_preserved_in_both_definitions(name):
    d = json.loads((ROOT / "docs" / "ops" / "scheduled-tasks" / (name + ".json")).read_text(encoding="utf-8"))
    flat = json.dumps(d)
    assert d["session"]["session_cap"] == 3 and "NO_UPDATES" in d["session"]["no_updates_rule"]
    assert d["analysis_path"]["required_method"] == "DUAL_AGENT_INTEGRATED" and d["analysis_path"]["forbidden_command"] == "python3 -m adp.cli run"
    assert "limits.carried_over" in d["session"]["cap_rule"] and "SKIP_NOT_PLANNED" in d["session"]["cap_rule"]
    for word in ("Runtime Gate", "Delivery Gate", "run-targets-verify", "independent", "one Draft PR", "FAILED_SUBAGENT_UNAVAILABLE"):
        assert word in flat, word
    assert d["dual_agent"]["flow"][:3] == ["collect", "detect", "analyze_prepare"]
    assert {"analyze_prepare", "agent_a", "agent_b", "integration", "delivery"} <= set(d["dual_agent"]["skipped_on_no_updates"])
    if name == "kiro":
        assert d["enabled"] is False and d["status"] == "NOT_REGISTERED"


def test_run_prompt_keeps_the_gates_and_the_order():
    p = (ROOT / "docs" / "ops" / "scheduled-tasks" / "run-prompt.md").read_text(encoding="utf-8")
    assert p.index("Runtime Gate") < p.index("run-targets-verify --decision") < p.index("Delegation check:") < p.index("8. Agent A:") < p.rindex("Delivery Gate")
    assert "NO_UPDATES" in p and re.search(r"at most (1|one)|one Draft PR", p)
    assert "kiro_run_state" not in p and "kiro_analysis" not in p


def test_the_phase2_readme_states_that_the_kiro_pieces_are_synthetic_only():
    t = (ROOT / "docs" / "design" / "phase-2" / "README.md").read_text(encoding="utf-8")
    assert "kiro_run_state" in t and "kiro_analysis" in t and "WP8" in t and "synthetic" in t.lower()
    assert "\u2014" not in t
    assert os.path.isdir(ROOT / "docs" / "design" / "phase-2")


# ---- request budget hook: only the Kiro collector owns a budget, every AI-DLC production client leaves the adapter hook a no-op ------------------

_BUDGET_HOOKS = ("budget_remaining", "check_budget")


def _budget_defining_modules():
    out = []
    for p in sorted(SRC.glob("*.py")):
        tree = ast.parse(p.read_text(encoding="utf-8"))
        if any(isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name in _BUDGET_HOOKS for n in ast.walk(tree)):
            out.append(p.name)
    return out


def test_only_kiro_collect_defines_the_request_budget_hooks():
    # WP8-A final: kiro_cli.TransportClient (the transport-backed client of kiro-run) owns the cumulative budget too. No other module may define a hook.
    # WP8-B: github_source.GitHubSourceClient (the product-neutral gh client, same hook surface as TransportClient) owns the shared Budget hooks as well.
    assert _budget_defining_modules() == ["github_source.py", "kiro_cli.py", "kiro_collect.py"]


def test_the_adapter_budget_hook_is_a_no_op_for_the_production_ai_dlc_client():
    from adp import adapters as AD
    for hook in _BUDGET_HOOKS:
        assert not hasattr(AD.GhApiClient, hook), hook
    client = AD.GhApiClient(runner=lambda args: (0, b"[]", b""))
    source = {"endpoints": ["repos/o/r/tags"], "rate_limit": {"self_imposed": {"max_requests_per_run": 3}}}
    guard = AD.EndpointGuard(client, source)
    assert guard.budget_exhausted() is False
    assert getattr(client, "check_budget", None) is None and getattr(client, "budget_remaining", None) is None
    guard.get("repos/o/r/tags")
    assert guard.requests == ["repos/o/r/tags"]
