"""WP7 Human Review Package: the generator is deterministic, covers every in-scope version, approves nothing, and the committed
package equals what the script generates from the committed evidence."""
import importlib.util
import json
import os
import re

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
EV = os.path.join(ROOT, "docs", "evidence", "phase-1", "backfill-readiness")
PKG = os.path.join(EV, "review-package")

_spec = importlib.util.spec_from_file_location("backfill_review_package", os.path.join(ROOT, "scripts", "backfill_review_package.py"))
BRP = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(BRP)

_FILES = None


def files():
    global _FILES
    if _FILES is None:
        _FILES = BRP.build("unused")
    return _FILES


def rj(*p):
    with open(os.path.join(*p), encoding="utf-8") as f:
        return json.load(f)


def test_every_in_scope_version_has_an_entry_and_an_index_row():
    idx = rj(EV, "backfill", "index.json")
    versions = set(idx["versions"]) | set(idx["metadata_only"])
    assert len(versions) == 34
    assert set(files()) == {"index.md"} | {v + ".md" for v in versions}
    index = files()["index.md"]
    for v in versions:
        assert "[%s.md](%s.md)" % (v, v) in index
        assert "| %s |" % v in index


def test_generation_is_deterministic_and_committed_package_is_current(tmp_path):
    a = BRP.build("x")
    b = BRP.build("y")
    assert a == b
    BRP.write(str(tmp_path), a)
    for name, text in a.items():
        with open(os.path.join(PKG, name), encoding="utf-8", newline="") as f:
            assert f.read() == text, "review-package/%s is stale: rerun scripts/backfill_review_package.py" % name
    assert sorted(os.listdir(PKG)) == sorted(a)


def test_nothing_is_approved_and_no_em_dash():
    for name, text in files().items():
        assert "\u2014" not in text, name
        assert not re.search(r"review[ _]state[^\n]*HUMAN_APPROVED", text, re.I), name
        assert "HUMAN_APPROVED" not in text.replace("not HUMAN_APPROVED", ""), name
        if name != "index.md":
            assert "**REVIEW_REQUIRED**" in text and "NOT_GRANTED" in text, name
    index = files()["index.md"]
    assert index.count("| REVIEW_REQUIRED |") == 34


def test_analyzed_entry_has_all_required_sections_and_hash():
    idx = rj(EV, "backfill", "index.json")
    for v, e in idx["versions"].items():
        t = files()[v + ".md"]
        for h in ("Quality Gate result", "Quick Summary", "Important changes", "Breaking Changes", "Applicability conditions and constraints",
                  "FACT to Evidence mapping", "INFERENCE claims", "UNKNOWN claims", "Review items", "publication candidate hash"):
            assert h in t, (v, h)
        assert e["record_content_sha256"] in t, v
        assert "  - ja: " in t and "  - en: " in t
        assert "@ " in t and "https://github.com/" in t  # commit-pinned references


def test_metadata_only_entries_are_facts_only():
    idx = rj(EV, "backfill", "index.json")
    assert len(idx["metadata_only"]) == 7
    for v, e in idx["metadata_only"].items():
        t = files()[v + ".md"]
        assert "no analysis" in t and "NOT_ANALYZED" in t and "Reason not analyzable" in t
        assert e["content_sha256"] in t
        assert "ja:" not in t and "FACT to Evidence mapping" not in t.split("## 3.")[0]


def test_tag_only_entries_state_no_release_and_list_release_status_claims():
    rows = rj(EV, "backfill", "tag-only-release-status.json")["versions"]
    assert len(rows) == 10
    for r in rows:
        t = files()[r["version"] + ".md"]
        assert "no GitHub Release exists" in t and "github_release_exists: false" in t
        for c in r["claims_mentioning_release_status"]:
            assert "Release-status claim `%s`" % c["claim_id"] in t and c["label"] in t


def test_residual_issues_and_deviations_are_check_points():
    index = files()["index.md"]
    for needle in ("SC10", "NOT_GUARANTEED", "SEMANTIC_PARITY", "HIGH-priority unit marked MINOR", "v2.8.1", "Contradictions", "Unsupported"):
        assert needle in index
    assert "Agent self-reported deviation" in files()["v2.11.1.md"] and "access_token" in files()["v2.11.1.md"]
    m = rj(EV, "backfill", "metrics.json")["totals"]
    assert "; %d total)" % m["contradictions"] in index
    assert "; %d total)" % m["unsupported"] in index


def test_script_does_not_write_site_data():
    src = open(os.path.join(ROOT, "scripts", "backfill_review_package.py"), encoding="utf-8").read()
    assert 'open(' in src and "data/site-data" not in src.replace("`data/site-data/` is not touched", "")


def test_generated_files_have_no_trailing_whitespace_or_extra_eof_blank_line():
    """git diff --check must stay clean: no trailing whitespace, exactly one newline at EOF."""
    for name, text in files().items():
        assert text == BRP.normalize(text), name
    for name in sorted(os.listdir(PKG)):
        with open(os.path.join(PKG, name), encoding="utf-8", newline="") as f:
            text = f.read()
        assert text.endswith("\n") and not text.endswith("\n\n"), name
        for i, line in enumerate(text.split("\n"), 1):
            assert line == line.rstrip(), "%s:%d trailing whitespace" % (name, i)
