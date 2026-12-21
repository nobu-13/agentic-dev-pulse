"""WP4: a new package needs only data (packages/<id>/, sources.json entries), no change in the common modules.

SYNTHETIC package "demo" under a temp directory. The allow-lists pin the known package-named strings in src/adp, so a new
hard-coded package name in a common module fails here and must be justified.
"""
import json
import re
from pathlib import Path

from adp import collection as C
from adp import adapters as A
from adp import plan as P
from adp.package import load_package
from adp_helpers import NOW, FakeClient, make_registry, make_source, tags_resp

SRC = Path(__file__).resolve().parents[2] / "src" / "adp"
# Files that may mention a package or product name, and why (reviewed in WP4).
ALLOWED_KIRO = {
    "adapters.py": "docstring: the Kiro official feeds stay disabled",
    "agentic.py": "'kiro-agent' is the analysing agent identity; the 'kiro.dev' marker is an official-site host",
    "cli.py": "help text and module docstring",
    "division.py": "KNOWN_DIVISIONS vocabulary is Kiro product divisions (a new package with divisions needs it extended)",
    "gate.py": "'kiro-agent' agent identity",
    "identity.py": "the kiro.dev host rule of the identity comparison form (.md page and article URL are one article); an official-site host, not a package id",
    "backfill_kiro.py": "WP10: the Historical Backfill (adp.backfill) for the Kiro package: inventory of a Kiro plan, batch, completion from the committed run state",
    "delivery_run.py": "WP11 hotfix: batch_title derives the category label from the Kiro update id prefixes (kiro-changelog-<category>-, kiro-blog-, kiro-tag-); batch delivery is Kiro-only",
    "kiro_web.py": "WP9: the kiro.dev Markdown index and feed adapter of the Kiro package",
    "input_manifest.py": "WP10: the text-free manifest of a web entry page bundle names its generator (adp.kiro_web.build_entry_input, source read with ast, no import); dispatch is by pin_status WEB_PAGE, never by package id",
    "package.py": "OFFICIAL_SITE_HOSTS = ('kiro.dev',)",
    # Phase 2 WP3 (additive): Kiro specific pipeline modules; synthetic fixtures only, new ids use the kiro- namespace
    "kiro_dedupe.py": "WP3: kiro- record id namespace and Kiro product division tokens",
    "kiro_feed.py": "WP3: module docstring (real Kiro sources denied by the gate)",
    "kiro_html.py": "WP3: module docstring (synthetic page convention)",
    # Phase 2 WP4 (additive): Kiro specific pinning, taxonomy v2 and scope declaration; synthetic fixtures only
    "scheduled_params.py": "WP8-B Track C: the command name kiro-run in the list of commands that a product parameter file may name",
    "kiro_cli.py": "WP8-A final: module name; the lazy kiro-run entry of the common CLI",
    "kiro_net_state.py": "WP8-A final: module name; 403/429 stop and request count in the Kiro run state",
    "kiro_pinning.py": "WP4: module docstring (non-Git pin and Kiro input manifest)",
    "kiro_division.py": "WP4: Kiro product item vocabulary and kiro- record ids",
    "kiro_scope.py": "WP4: module docstring and public statement sentence about Kiro changes",
    # Phase 2 WP5 (additive): Kiro common analysis foundation; synthetic fixtures only
    "kiro_analysis.py": "WP5: module docstring, stub agent labels and Kiro audit marker table",
    # Phase 2 WP6 (additive): Kiro run state and Backfill machinery; simulated transport only
    "kiro_run_state.py": "WP6: Kiro specific run state (package id, kiro- root prefix); separate from the AI-DLC run state",
    "kiro_view_adapter.py": "WP8-A final: module name; converts a common-path Kiro record to the Kiro UI input (kiro_* imports, schema ids)",
    "kiro_view.py": "WP7: Kiro display view builder (adp-kiro-view/v1); separate from the AI-DLC site data",
    "kiro_backfill.py": "WP6: Kiro Backfill execution mechanism (module docstring, kiro_* imports)",
    # Phase 2 WP7.1 (additive): Kiro specific hardening modules; synthetic fixtures only
    "kiro_identity.py": "WP7.1-A: persistent Kiro record identity mapping (kiro- id namespace)",
    "kiro_transport.py": "WP7.1-B: Kiro transport boundary (synthetic transports only until H-1)",
    "kiro_approval.py": "WP7.1-D: gate-verifiable Kiro backfill budget approval records",
    "kiro_dryrun.py": "WP7.1-E: synthetic-only Kiro dry-run runner (kiro_* imports, kiro- prefixes)",
    # Phase 2 WP7.2 (additive): Kiro GitHub metadata collection, conditional GET and update detection; synthetic only
    "kiro_collect.py": "WP7.2-A/B: Kiro collection, conditional GET, update detection and trace (kiro_* imports, module docstring)",
    "kiro_review.py": "WP7.2-D: Kiro preview eligibility, gate artifact binding and Human Review Package (kiro_* imports, schema ids)",
    "kiro_release.py": "WP7.2 completion Track E: evidence bound release_status for Kiro records (kiro_* imports, module docstring)",
    "kiro_revision_compat.py": "WP7.2-C: Kiro analysis revision compatibility and JA/EN parity stub (kiro_* imports, schema ids)",
    "kiro_pipeline.py": "WP8-A3/A4: explicit Kiro path to the Run State decision, connected but disabled (kiro_* imports, kiro- id prefix, module docstring)",
    "kiro_update_detect.py": "WP7.2 completion Track C: per source update detection for Kiro records (kiro_* imports, schema id)",
}


def _hits(word):
    out = {}
    for p in sorted(SRC.glob("*.py")):
        n = len(re.findall(word, p.read_text(encoding="utf-8"), re.I))
        if n:
            out[p.name] = n
    return out


def test_no_aidlc_name_in_common_modules_except_the_cli_docstring():
    assert set(_hits("aidlc")) <= {"cli.py"}
    first = (SRC / "cli.py").read_text(encoding="utf-8").splitlines()[0]
    assert "aidlc" in first.lower() or not _hits("aidlc")


def test_kiro_name_appears_only_in_the_reviewed_files():
    assert set(_hits("kiro")) <= set(ALLOWED_KIRO)


def test_no_package_id_branching_in_common_modules():
    pat = re.compile(r"""(package(_id)?|pid)\s*(==|!=|in)\s*[(\[]?\s*["'](aidlc|kiro)["']""")
    bad = [p.name for p in SRC.glob("*.py") if pat.search(p.read_text(encoding="utf-8"))]
    assert bad == []


def test_new_synthetic_package_loads_collects_and_plans_without_code_changes(tmp_path):
    src = make_source("demo-tags", package="demo", endpoints=["repos/example-org/demo/tags"])
    reg = make_registry(src)
    d = tmp_path / "demo"
    d.mkdir()
    (d / "package.json").write_text(json.dumps({
        "schema_version": "adp-package/v1", "id": "demo", "product": "Demo (synthetic)", "repository_note": "synthetic",
        "repository": "example-org/demo", "display_name": "demo", "languages": ["en", "ja"], "source_ids": ["demo-tags"],
        "prerelease_policy": "EXCLUDE_MVP", "max_updates_per_session": 5, "whole_product_coverage": False,
        "changelog_file": "CHANGELOG.md", "categories": []}), encoding="utf-8")
    (d / "quality.json").write_text((SRC.parents[1] / "packages" / "aidlc" / "quality.json").read_text(encoding="utf-8"), encoding="utf-8")
    cfg, gate_cfg = load_package("demo", reg, packages_dir=tmp_path)
    assert cfg["id"] == "demo" and gate_cfg["prerelease_policy"] == "EXCLUDE_MVP"
    client = FakeClient({"repos/example-org/demo/tags": tags_resp("v1.0.0")})
    col = C.collect_package(reg, "demo", {"demo-tags": A.GitHubAdapter(client)}, NOW)
    plan = P.build_plan(col, "s", NOW)
    assert plan["outcome"] == "UPDATES" and plan["candidates"][0]["update_id"].startswith("demo-")
