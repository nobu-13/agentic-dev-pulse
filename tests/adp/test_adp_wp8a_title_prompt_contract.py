"""WP8-A FEAT-008: the Agent A, Agent B and Integration prompts and the output schema ask for the article title (instructions section T).

Generation choice (documented, no bump): the prompt contract generation stays prompt-contract-v3-u and the wire identifier stays
agentic-analysis-prompt/v3. Since the architecture simplification (Option B, generator_contracts) the instruction text, the run prompt, the scheduled
definitions and the output schema are not hash-pinned on disk; the CURRENT entry is a frozen stamp that existing candidates, the 34 approved records and
the legacy verification registry name. A new generation would make those stamps stale. The title is therefore an optional, additive output field
(old outputs without it stay valid), asked for in the prompts. The version-only gate (TITLE_VERSION_ONLY) is unchanged."""
import copy
import json
import os

import pytest
from adp import agentic as AG
from adp import generator_contracts as GC
from adp import quality as Q
from adp import schema
from adp.util import REPO_ROOT, read_json
from kiro_flow_fx import World, kiro_run, uid_of
from test_adp_wp8a_kiro_shipped_scope import blocks, run_to_gate
from wp8a_nonet import no_real_socket  # noqa: F401  (autouse fixture)

V = "1.1.0"
UID = uid_of(V)
ROOT = str(REPO_ROOT)
SCHED = os.path.join(ROOT, "docs", "ops", "scheduled-tasks")


def _text(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


def _prompts():
    out = {}
    for pkg in ("aidlc", "kiro"):
        rp = json.loads(_text("docs/ops/scheduled-tasks/%s.json" % pkg))["dual_agent"]["role_prompts"]
        out[pkg + ".agent"], out[pkg + ".integration"] = rp["agent"], rp["integration"]
    md = _text("docs/ops/scheduled-tasks/run-prompt.md")
    out["run-prompt.agent"] = md.split("AGENT PROMPT (step 8 and 9", 1)[1].split("INTEGRATION PROMPT", 1)[0]
    out["run-prompt.integration"] = md.split("INTEGRATION PROMPT (step 11", 1)[1].split("OUTPUT: finish", 1)[0]
    return out


@pytest.mark.parametrize("key", sorted(_prompts()))
def test_every_role_prompt_asks_for_the_title_and_for_no_article_when_sources_are_insufficient(key):
    p = _prompts()[key]
    assert "section T" in p and "`title`" in p and "never only a version or a product name" in p
    assert "INSUFFICIENT_SOURCES" in p
    assert "(and section T for the title)" in p  # section T is on the reading list
    if key.endswith(".agent"):
        assert "never invented" in p and "do not write an article" in p
        assert "title `AI-DLC vX.Y.Z: Main technical changes`." in p  # the existing AI-DLC wording is kept


def test_section_t_is_appended_after_the_old_sections_and_states_the_rules():
    s = _text("docs/ops/agentic-analysis-instructions.md")
    head, t = s.split("\n## T. ", 1)
    assert "## S. Phase 1.1 content quality additions" in head and head.index("## R. ") < head.index("## S. ")
    for frag in ("TITLE_VERSION_ONLY", "Never invent", "INSUFFICIENT_SOURCES", "only a version, only a product name", "140 characters"):
        assert frag in t, frag


def test_the_output_schema_has_an_optional_bilingual_title():
    props = read_json(os.path.join(ROOT, "schemas", "agentic-analysis.schema.json"))
    assert "title" in props["properties"] and "title" not in props["required"]
    assert props["properties"]["title"]["required"] == ["en", "ja"]


def test_schema_validation_of_the_title_and_old_outputs_without_it(tmp_path):
    w = World(tmp_path, versions=(V,))
    rc, rep, a = kiro_run(tmp_path, w, w.plan(), mode="EXECUTE")
    bundle = read_json(os.path.join(a.out, "analyze", "analysis-input", UID + ".json"))
    from test_adp_agentic import _out_c2
    out = _out_c2(bundle)
    assert "title" not in out and schema.validate(out, "agentic-analysis.schema.json") == []  # old output shape stays valid
    for bad in ({"en": "x"}, {"en": "", "ja": "x"}, {"en": "a" * 141, "ja": "b"}, "Kiro v1.1.0: change"):
        o = copy.deepcopy(out)
        o["title"] = bad
        assert schema.validate(o, "agentic-analysis.schema.json") != [], bad
    o = copy.deepcopy(out)
    o["title"] = {"en": "Kiro v1.1.0: Amazon Bedrock runtime now used, scripts may break", "ja": "Kiro v1.1.0: Amazon Bedrock ランタイムを使用"}
    assert schema.validate(o, "agentic-analysis.schema.json") == []


def test_no_generation_was_bumped_and_the_legacy_registry_and_stamps_are_intact():
    cur = GC.current_prompt_contract()
    assert cur["generation"] == "prompt-contract-v3-u" and cur["prompt_version"] == AG.PROMPT_VERSION == "agentic-analysis-prompt/v3"
    assert [g["generation"] for g in GC.PROMPT_CONTRACTS] == ["prompt-contract-v3", "prompt-contract-v3-s", "prompt-contract-v3-t", "prompt-contract-v3-u"]
    assert cur["output_schema_sha256"] == "58f730e21e54bc1b02f6e96ad423cd5e07b16ae44232e7e241e7c5835f187c87"
    assert GC.current_integration()["generation"] == "integration-gen-2"  # dual.REQUIREMENTS (and its fingerprint) were not touched
    assert GC.stamp_problem(GC.prompt_contract_stamp(cur)) is None
    # a legacy record stamped with the previous generation is still accepted by the candidate checks
    assert GC.stamp_problem(GC.prompt_contract_stamp(GC.PROMPT_CONTRACTS[2]), accept_legacy=True) is None


def test_aidlc_scheduled_contract_keeps_its_title_rule_and_flow():
    d = json.loads(_text("docs/ops/scheduled-tasks/aidlc.json"))
    assert d["package"] == "aidlc" and d["dual_agent"]["role_prompts"]["agent"].count("title `AI-DLC vX.Y.Z: Main technical changes`.") == 1
    assert "Forbidden" in d["analysis_path"]["single_agent_fallback"] and d["analysis_path"]["required_method"] == "DUAL_AGENT_INTEGRATED"
    assert "title" not in read_json(os.path.join(ROOT, "schemas", "agentic-analysis.schema.json"))["required"]


# ----------------------------------------------------------------------------------------------- shipped Kiro config path

def test_a_descriptive_title_passes_the_gate_in_the_shipped_kiro_config_path(tmp_path):
    w = World(tmp_path, versions=(V,))
    plan, a, d, s = run_to_gate(tmp_path, w, titled=True)
    rec = read_json(os.path.join(d, "run", "updates", UID + ".json"))
    for lang in ("en", "ja"):
        t = rec["title"][lang]
        assert not Q.title_version_only(t, "v" + V, "kiro") and t.startswith("Kiro v1.1.0: ") and len(t) > len("Kiro v1.1.0: ") + 5
    assert "content.title_version_only" not in blocks(d) and s["gate_verdict"] in ("PASS", "REVIEW"), s


def test_a_version_only_title_still_blocks_in_the_shipped_kiro_config_path(tmp_path):
    w = World(tmp_path, versions=(V,))
    plan, a, d, s = run_to_gate(tmp_path, w, titled=False)
    assert s["gate_verdict"] == "BLOCK" and "content.title_version_only" in blocks(d)


@pytest.mark.parametrize("title", [
    {"en": "Kiro v1.1.0", "ja": "Kiro v1.1.0"},
    {"en": "Kiro: Kiro v1.1.0 (stable)", "ja": "Kiro: Kiro v1.1.0(安定版)"},
    {"en": "Kiro IDE Kiro v1.1.0 release", "ja": "Kiro v1.1.0 リリース"},
    {"en": "Kiro v1.1.0: update", "ja": "Kiro v1.1.0: 更新"},
])
def test_a_version_only_or_product_prefixed_only_agent_title_is_refused(tmp_path, title):
    w = World(tmp_path, versions=(V,))
    rc, rep, a = kiro_run(tmp_path, w, w.plan(), mode="EXECUTE")
    bundle = read_json(os.path.join(a.out, "analyze", "analysis-input", UID + ".json"))
    from test_adp_agentic import _out_c2
    o = _out_c2(bundle)
    o["title"] = title
    assert any(e.startswith("title") and "names only" in e for e in AG.validate_analysis_output(o, bundle))


def test_insufficient_sources_never_carries_a_title(tmp_path):
    w = World(tmp_path, versions=(V,))
    rc, rep, a = kiro_run(tmp_path, w, w.plan(), mode="EXECUTE")
    bundle = read_json(os.path.join(a.out, "analyze", "analysis-input", UID + ".json"))
    from test_adp_agentic import _out_c2
    o = _out_c2(bundle)
    o["status"] = "INSUFFICIENT_SOURCES"
    o["title"] = {"en": "Kiro v1.1.0: Amazon Bedrock runtime now used, scripts may break", "ja": "Kiro v1.1.0: Amazon Bedrock ランタイムを使用"}
    assert any("INSUFFICIENT_SOURCES" in e for e in AG.validate_analysis_output(o, bundle) if e.startswith("title"))
