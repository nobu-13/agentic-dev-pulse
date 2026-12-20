"""manifest-build --allow-input-budget-tail (WP10 final): a CHANGELOG section longer than the input budget gets a manifest for its analyzed head
only when asked for explicitly, with an explicit --max-input-chars, and the rebuild still reproduces the bundle. Fakes only, no network."""
import os

import pytest

from adp import adapters as A
from adp import agentic as AG
from adp import cli
from adp import input_manifest as IM
from adp import pinning as PIN
from adp.util import read_json
from adp_helpers import NOW, FakeClient, file_resp, releases_resp, tags_resp
from test_adp_agentic import CFG, FILE, QUALITY, REL, TAGS, _reg
from test_adp_input_manifest import CommitClient

BUDGET = 7000


def _changelog():
    """A 1.1.0 section of about 13,000 characters: feature headings first, then a long list of fixes (the shape of Crew v0.15.0)."""
    feats = "".join("### Feature %d\n\n" % i + "".join("- Adds option %d.%d to the synthetic tool for testing the input budget of a long section.\n" % (i, j) for j in range(10)) + "\n" for i in range(8))
    fixes = "".join("- Fixes synthetic problem %02d that happened when the budget test ran the long list.\n" % i for i in range(60))
    return "# Changelog\n\n## [1.1.0] - 2026-12-01\n\n" + feats + "### Notable fixes\n\n" + fixes + "\n## [1.0.0] - 2026-11-01\n\nold\n"


class TailFlow:
    def __init__(self, tmp_path, max_input_chars):
        self.reg, self.text = _reg(), _changelog()
        client = FakeClient({TAGS: tags_resp("v1.1.0"), REL: releases_resp(("v1.1.0", False, False)), FILE: file_resp("CHANGELOG.md", self.text)})
        ad = {s: A.GitHubAdapter(client) for s in ("syn-tags", "syn-rel", "syn-files")}
        self.out = str(tmp_path / "out")
        s = AG.prepare(self.reg, CFG, QUALITY, ad, NOW, self.out, synthetic=False, max_input_chars=max_input_chars)
        self.uid = s["selected"][0]
        self.bundle = read_json(os.path.join(self.out, "analysis-input", self.uid + ".json"))

    def pinned(self):
        sec = self.bundle["changelog_section"]
        return PIN.fetch_pinned_file(CommitClient({sec["commit_sha"]: self.text}), self.reg.get("syn-files"), sec["repo"], sec["path"], sec["commit_sha"])

    def build(self, max_input_chars, allow):
        return IM.build_manifest(self.bundle, self.pinned(), self.reg, CFG, QUALITY, max_input_chars, allow)


@pytest.fixture
def flow(tmp_path):
    f = TailFlow(tmp_path, BUDGET)
    sec = f.bundle["changelog_section"]
    assert sec["truncated"] and sec["unanalyzed_ranges"][0]["reason"] == "INPUT_BUDGET"
    return f


def test_a_truncated_bundle_is_still_refused_by_default(flow):
    with pytest.raises(IM.ManifestError) as ei:
        flow.build(BUDGET, False)
    assert ei.value.code == "UNPINNED_BUNDLE"


def test_the_option_needs_an_explicit_max_input_chars(flow):
    with pytest.raises(IM.ManifestError) as ei:
        flow.build(None, True)
    assert ei.value.code == "UNPINNED_BUNDLE" and "--max-input-chars" in str(ei.value)


def test_with_the_option_the_manifest_records_head_and_section_and_rebuilds_exactly(flow):
    m = flow.build(BUDGET, True)
    ex = m["analysis_target"]["changelog"]["extraction"]
    sec = flow.bundle["changelog_section"]
    assert ex["section_range"] == {"first_line": sec["section_range"]["first_line"], "last_line": sec["section_range"]["last_line"]}
    assert ex["analyzed_range"]["last_line"] < sec["unanalyzed_ranges"][0]["first_line"] <= ex["section_range"]["last_line"]
    assert ex["analyzed_range_sha256"] != ex["section_sha256"]
    assert m["bundle_inputs"]["max_input_chars"] == BUDGET and IM.verify_manifest(m) == []
    bundle, rep = IM.rebuild_bundle(m, CommitClient({sec["commit_sha"]: flow.text}), flow.reg, CFG, QUALITY, NOW)
    assert rep["result"] == "MATCH" and bundle == flow.bundle


def test_the_option_does_not_accept_an_edited_tail(flow):
    flow.bundle["changelog_section"]["unanalyzed_ranges"][0]["reason"] = "OTHER"
    with pytest.raises(IM.ManifestError) as ei:
        flow.build(BUDGET, True)
    assert ei.value.code == "UNPINNED_BUNDLE"


def test_the_option_does_not_relax_the_rebuild_check(flow):
    flow.bundle["changelog_section"]["chunks"][0]["lines"][1]["text"] = "edited line that the official file does not hold"
    with pytest.raises(IM.ManifestError) as ei:
        flow.build(BUDGET, True)
    assert ei.value.code == "NOT_REPRODUCIBLE"


def test_a_complete_section_is_unchanged_by_the_option(tmp_path):
    f = TailFlow(tmp_path, 60000)
    assert not f.bundle["changelog_section"]["truncated"]
    assert f.build(60000, True) == f.build(60000, False)


def test_the_cli_accepts_the_option(tmp_path, capsys):
    """The parser knows the flag (argparse would exit 2 with 'unrecognized arguments'); a missing bundle is the ordinary failure."""
    rc = cli.main(["manifest-build", "--bundle", str(tmp_path / "missing.json"), "--out", str(tmp_path / "m.json"),
                   "--max-input-chars", "60000", "--allow-input-budget-tail"])
    err = capsys.readouterr().err
    assert "unrecognized arguments" not in err and rc != 0 and not os.path.exists(tmp_path / "m.json")
