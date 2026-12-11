"""Closure WP6: the revised Human Review Package keeps the 34 versions and all earlier items, uses the revised candidates for the four Tag-only
versions, separates the six kinds of review items, approves nothing, and the committed package equals what the script generates."""
import importlib.util
import json
import os
import re
from adp_helpers import registered_approval_only  # noqa: E402

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
EV = os.path.join(ROOT, "docs", "evidence", "phase-1", "backfill-readiness")
CL = os.path.join(ROOT, "docs", "evidence", "phase-1", "backfill-closure")
PKG = os.path.join(CL, "review-package")
OLD_PKG = os.path.join(EV, "review-package")
REVISED = ("v2.1.4", "v2.1.6", "v2.1.7", "v2.3.0")


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "scripts", path))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


CRP = load("closure_review_package", "closure_review_package.py")
BRP = load("backfill_review_package_for_closure_test", "backfill_review_package.py")
_FILES = None


def files():
    global _FILES
    if _FILES is None:
        _FILES = CRP.build("unused")
    return _FILES


def rj(*p):
    with open(os.path.join(*p), encoding="utf-8") as f:
        return json.load(f)


def test_34_versions_and_the_earlier_list_are_kept():
    idx = rj(EV, "backfill", "index.json")
    versions = set(idx["versions"]) | set(idx["metadata_only"])
    assert len(versions) == 34
    assert set(files()) == {"index.md"} | {v + ".md" for v in versions}
    index = files()["index.md"]
    assert index.count("| REVIEW_REQUIRED |") == 34


def test_committed_closure_package_is_current_and_the_earlier_package_is_untouched():
    a = CRP.build("x")
    assert a == CRP.build("y")
    for name, text in a.items():
        with open(os.path.join(PKG, name), encoding="utf-8", newline="") as f:
            assert f.read() == text, "closure review-package/%s is stale: rerun scripts/closure_review_package.py" % name
    assert sorted(os.listdir(PKG)) == sorted(a)
    old = BRP.build("z")  # the earlier generator, unpatched, still reproduces the earlier committed package
    for name, text in old.items():
        with open(os.path.join(OLD_PKG, name), encoding="utf-8", newline="") as f:
            assert f.read() == text, name


def test_no_earlier_review_item_is_removed():
    """Every earlier per-version entry is a prefix-compatible subset: each earlier checklist line is still present for the unchanged versions,
    and for the revised four only the lines that name the replaced claim text differ."""
    old = BRP.build("z")
    new = files()
    for name, text in old.items():
        if name == "index.md" or name[:-3] in REVISED:
            continue
        assert new[name].replace("../../backfill-readiness/", "../") == text, name  # only the link base differs
    for v in REVISED:
        n_old = len(re.findall(r"^- \[ \] R\d+ ", old[v + ".md"], re.M))
        n_new = len(re.findall(r"^- \[ \] R\d+ ", new[v + ".md"], re.M))
        assert n_new >= n_old - 1, (v, n_old, n_new)  # the status claim line may be relabelled; none disappears otherwise
        assert re.search(r"^- \[ \] C[1-4] ", new[v + ".md"], re.M)


def test_revised_entries_read_the_revised_candidates_and_show_the_two_facts():
    summ = rj(CL, "tag-only-rev2", "index.json")["versions"]
    assert set(summ) == set(REVISED)
    for v in REVISED:
        t = files()[v + ".md"]
        rec = rj(CL, "tag-only-rev2", v, "record.json")
        assert "tag-only-rev2/%s/record.json" % v in t
        assert "No GitHub Release exists for the tag %s" % v in t
        assert "not stated in the sources checked" in t
        assert "SAYS_STATUS_UNKNOWN_ONLY" not in t
        assert rec["content_sha256"] == summ[v]["content_sha256"] == summ[v]["previous_content_sha256"]
        assert summ[v]["record_file_sha256"] in files()["index.md"]


def test_index_hash_table_matches_the_records_and_has_the_review_digest():
    from adp.publish_check import review_digest
    index = files()["index.md"]
    idx = rj(EV, "backfill", "index.json")
    for v in idx["versions"]:
        rec, path = CRP.record_of(v, idx)
        row = [l for l in index.split("\n") if l.startswith("| %s | " % v) and "closure rev2" in l or l.startswith("| %s | " % v) and "earlier candidate" in l]
        assert any(rec["content_sha256"] in l and review_digest(rec) in l and BRP.sha256_file(path) in l for l in row), v
    for v in REVISED:
        old = rj(EV, "backfill", "versions", v, "record.json")
        new = rj(CL, "tag-only-rev2", v, "record.json")
        assert review_digest(old) != review_digest(new)


def test_six_groups_are_separate_sections_with_every_version():
    index = files()["index.md"]
    heads = ["### Group 1. Claims that need a fact check", "### Group 2. ja/en consistency checks", "### Group 3. Mechanical warnings",
             "### Group 4. Contradictions and differences between Agent A and Agent B", "### Group 5. Source terms", "### Group 6. Publication approval"]
    pos = [index.index(h) for h in heads]
    assert pos == sorted(pos)
    for i, h in enumerate(heads[:4]):
        block = index[pos[i]:pos[i + 1]]
        assert len([l for l in block.split("\n") if re.match(r"\| v\d+\.\d+\.\d+ \|", l)]) == 27, h


def test_nothing_is_approved_and_no_em_dash_and_no_site_data():
    for name, text in files().items():
        assert "\u2014" not in text, name
        assert not re.search(r"review[ _]state[^\n]*HUMAN_APPROVED", text, re.I), name
        assert "HUMAN_APPROVED" not in text.replace("`HUMAN_APPROVED` is set nowhere", ""), name
        if name != "index.md":
            assert "**REVIEW_REQUIRED**" in text and "NOT_GRANTED" in text, name
    assert not os.path.exists(os.path.join(ROOT, "data", "site-data")) or registered_approval_only()


def test_links_resolve():
    for name in os.listdir(PKG):
        text = open(os.path.join(PKG, name), encoding="utf-8").read()
        for m in re.finditer(r"\]\(([^)#]+)\)", text):
            if not m.group(1).startswith("http"):
                assert os.path.exists(os.path.normpath(os.path.join(PKG, m.group(1)))), (name, m.group(1))
        for i, line in enumerate(text.split("\n"), 1):
            assert line == line.rstrip(), "%s:%d trailing whitespace" % (name, i)
        assert text.endswith("\n") and not text.endswith("\n\n"), name
