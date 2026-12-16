"""WP7.2 completion, Track B: the GitHub source through run_dry (synthetic input only, no network, no AI-DLC GhApiClient).

Every scenario starts at kiro_dryrun.run_dry with the formal fixture directory tests/adp/fixtures/kiro_synthetic/github (or the
combined Feed + HTML + GitHub copy of it). Nothing here calls kiro_collect alone: the collection, normalization, identity, manifest,
Quality Gate, analysis stubs, Human Review Package and preview are all reached (or refused) inside run_dry.
"""
import ast
import json
import os
import shutil
import socket
import tempfile
from datetime import timedelta
from pathlib import Path

import pytest

from adp import kiro_backfill as B
from adp import kiro_dryrun as DR
from adp import kiro_review as KR
from adp import kiro_run_state as RS
from adp import kiro_transport as KT
from adp import permission_gate as PG
from adp.util import sha256_bytes
from kiro_github_fx import API, ENDPOINTS, FILE, FIXTURE, REL, SID, TAGS, build, documents, file_body, link, merge_into, releases_body, tags_body
from test_adp_wp71_e2e import FX, NOW, REPO, assert_digests, edit, load, rel, revoke, run, save, source, state, step

DAY = timedelta(days=1)
JSON_CT = {"Content-Type": "application/json; charset=utf-8"}
CALLS = [TAGS, TAGS + "?page=2", REL, REL + "?page=2", FILE]


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def boom(*a, **k):
        raise AssertionError("network access attempted")
    for n in ("socket", "create_connection", "getaddrinfo"):
        monkeypatch.setattr(socket, n, boom)
    monkeypatch.delenv("ADP_KIRO_VIEW", raising=False)


@pytest.fixture
def tmp_path():
    with tempfile.TemporaryDirectory(prefix="wp72-gh-") as d:
        p = Path(d).resolve()
        assert not str(p).startswith(str(REPO.resolve()) + os.sep)
        yield p


@pytest.fixture
def spy(monkeypatch):
    """Every synthetic transport run_dry builds (to read the request headers of a run)."""
    made = []
    orig = KT.synthetic_transport

    def wrapper(*a, **k):
        t = orig(*a, **k)
        made.append(t)
        return t
    monkeypatch.setattr(DR.KT, "synthetic_transport", wrapper)
    return made


# ------------------------------------------------------------------------------------------------------------- helpers

def gfx(tmp_path, name="fx"):
    d = tmp_path / name
    shutil.copytree(FIXTURE, d)
    return d


def ok(tmp_path, d=None, out=None, run_id="run-001", now=NOW):
    d = d or gfx(tmp_path)
    out = out or tmp_path / "out"
    res = run(d, out, run_id, now)
    assert res["outcome"] == "COMPLETED", res["stop"]
    return d, out, res


def set_tr(d, path, outcomes):
    edit(d, "dryrun.json", lambda doc: doc["transport"].__setitem__(path, outcomes))


def write_body(d, name, text):
    (Path(d) / "bodies" / name).write_text(text, encoding="utf-8")


def chain(d, path, kind, pages, etag=None, last=None):
    """`pages` is a list of body texts; page k links to page k+1. Writes the body files and the transport outcomes."""
    outs = []
    for i, text in enumerate(pages, 1):
        name = "%s-x%d.json" % (kind, i)
        write_body(d, name, text)
        h = dict(JSON_CT, ETag='"%s-%d"' % (kind, i))
        if i < len(pages):
            h["Link"] = link(path, i + 1)
        outs.append({"file": "bodies/" + name, "headers": h})
    set_tr(d, path, outs)


def tag_pages(*groups):
    return [tags_body(g) for g in groups]


def rel_page(*items):
    return releases_body(items)


def gate(out, run_id="run-001"):
    return json.loads(rel(out, "runs/%s/gate-result.json" % run_id))


def updates(out, run_id="run-001"):
    base = Path(out) / "runs" / run_id / "gate-run" / "updates"
    return {d["title"]["en"]: d for d in (json.loads(p.read_text(encoding="utf-8")) for p in sorted(base.glob("*.json")))}


def preview_titles(out, res):
    return sorted(i["title"]["en"] for i in json.loads(rel(out, res["preview"]))["items"])


def no_preview(out, res):
    assert res["preview"] is None and not (Path(out) / "preview").exists()


def all_text(out):
    """Text of every artifact except the run state's raw body store (kiro-run/bodies: the acquired synthetic bodies, private)."""
    return "\n".join(p.read_text(encoding="utf-8", errors="replace") for p in sorted(Path(out).rglob("*"))
                     if p.is_file() and "kiro-run/bodies" not in p.as_posix())


def by_title(res, out):
    ups = updates(out, res["run_id"])
    return {t: d["update_id"] for t, d in ups.items()}


# ------------------------------------------------------------------------------------------ 1. the formal input and the path

def test_committed_fixture_equals_its_builder_output(tmp_path):
    build(tmp_path / "b")
    got = {str(p.relative_to(tmp_path / "b")): p.read_text(encoding="utf-8") for p in sorted((tmp_path / "b").rglob("*")) if p.is_file()}
    have = {str(p.relative_to(FIXTURE)): p.read_text(encoding="utf-8") for p in sorted(FIXTURE.rglob("*")) if p.is_file()}
    assert got == have == documents()
    assert json.loads(have["dryrun.json"])["synthetic"] is True


def test_github_run_reaches_manifest_gate_analysis_stub_review_package_and_preview(tmp_path):
    d, out, res = ok(tmp_path)
    assert [s["status"] for s in res["steps"]] == ["OK"] * 17 and res["update_outcome"] == "UPDATES_FOUND"
    assert res["transport_calls"] == CALLS
    gh = step(res, 4)["github"][SID]
    assert gh["scope"] == "COMPLETE_HISTORY" and gh["pages"] == 5 and gh["requests"] == 5 and gh["replayed"] == [] and gh["not_modified"] == []
    # normalization and identity: three records (tag + release of one version are one record), the file is evidence only
    assert len(res["record_ids"]) == 3 and set(res["decisions"].values()) == {"NEW"} and step(res, 5)["entries"] == 6
    assert sorted(updates(out)) == ["v0.9.0", "v1.0.0", "v1.1.0"]
    # manifest: every request is pinned (a page keeps its query as a path label)
    m = json.loads(rel(out, "runs/run-001/input-manifest.json"))
    assert len(m["inputs"]) == 5 and all(i["url"].startswith("https://github-api.example/repos/example-org/") for i in m["inputs"])
    assert any(i["url"].endswith("/tags/query/page_2") for i in m["inputs"])
    # real gate: PASS with evidence-backed release_status (no fixed value)
    g = gate(out)
    assert g["verdict"] == "PASS" and g["reason_codes"] == []
    ups = updates(out)
    for t in ("v1.0.0", "v1.1.0"):
        b = ups[t]["source_metadata"]["release_status_basis"]
        assert ups[t]["release_status"] == "stable" and b["anchor"].endswith("/blob/main/CHANGELOG.md") and b["statement"].startswith("Release status: stable")
        assert b["version"] == t[1:] and b["product"] == "ide" and b["confirmed_at"] == "2026-12-09T00:00:00Z" and b["statement_sha256"]
    b = ups["v0.9.0"]["source_metadata"]["release_status_basis"]
    assert ups["v0.9.0"]["release_status"] == "prerelease" and b["anchor"].endswith("/releases/tag/v0.9.0") and b["statement"] == "Release status: prerelease."
    # analysis stub, view and preview
    assert sorted(res["analysed"]) == sorted(res["record_ids"])
    for rid in res["record_ids"]:
        assert all((out / "kiro-analysis" / rid / (n + ".json")).is_file() for n in ("bundle", "agent-a", "agent-b", "analysis", "view.en", "view.ja"))
    assert preview_titles(out, res) == ["v0.9.0", "v1.0.0", "v1.1.0"] and json.loads(rel(out, res["preview"]))["data_origin"] == "SYNTHETIC"
    # Human Review Package: private, pending, bound to the gate result
    p = json.loads(rel(out, "private-review/run-001/human-review-package.json"))
    assert KR.validate_package(p) == [] and p["state"] == "PENDING_HUMAN_REVIEW" and p["publishable"] is False
    assert_digests(out, res)


def test_release_notes_body_and_file_body_never_reach_any_artifact(tmp_path):
    d, out, res = ok(tmp_path)
    text = all_text(out)
    assert "MUST NEVER BE READ" not in text and "Synthetic changelog (invented" not in text
    assert "github-file" not in text or "Evidence file" in text


def test_feed_html_and_github_run_through_the_same_steps_in_one_run(tmp_path):
    d = tmp_path / "fx"
    shutil.copytree(FX, d)
    merge_into(d)
    out = tmp_path / "out"
    res = run(d, out)
    assert res["outcome"] == "COMPLETED", res["stop"]
    assert [s["status"] for s in res["steps"]] == ["OK"] * 17
    s4 = step(res, 4)
    assert set(s4["github"]) == {SID} and len(s4["pages"]) == 3 + 5  # three feed/html pages and five GitHub pins
    m = json.loads(rel(out, "runs/run-001/input-manifest.json"))
    assert {i["source_id"] for i in m["inputs"]} == {"syn-feed-a", "syn-feed-b", "syn-page-c", SID}
    assert gate(out)["verdict"] == "PASS" and res["preview"]
    titles = preview_titles(out, res)
    assert "v1.1.0" in titles and any("1.2.0" in t for t in titles) and len(res["record_ids"]) == 5
    # sources are requested in source id order: feed-a, feed-b, the GitHub source, page-c
    assert res["transport_calls"] == ["https://feed-a.example/changelog.rss", "https://feed-b.example/changelog.atom"] + CALLS + [
        "https://page-c.example/changelog"]


def test_one_refused_github_source_refuses_the_whole_combined_run(tmp_path):
    d = tmp_path / "fx"
    shutil.copytree(FX, d)
    merge_into(d)
    set_tr(d, REL, [{"status": 429, "headers": {"Retry-After": "60"}}])
    out = tmp_path / "out"
    res = run(d, out)
    assert res["outcome"] == "REFUSED" and res["stop"]["step"] == 4 and res["stop"]["code"] == "HTTP_429"
    no_preview(out, res)
    assert res["artifacts"] == {} and not (out / "runs").exists()


def test_module_boundary_no_aidlc_client_no_second_collector_no_network_module():
    for mod in ("kiro_dryrun", "kiro_collect", "kiro_release"):
        tree = ast.parse((REPO / "src" / "adp" / (mod + ".py")).read_text(encoding="utf-8"))
        names = {a.name.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
        names |= {(n.module or "").split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.level == 0}
        assert not names & {"socket", "ssl", "http", "urllib", "requests", "subprocess", "httpx"}, mod
        used = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)} | {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
        assert "GhApiClient" not in used, mod  # the AI-DLC production client is never named in code
        imported = {a.name for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) for a in n.names}
        assert "GhApiClient" not in imported, mod
    dry = (REPO / "src" / "adp" / "kiro_dryrun.py").read_text(encoding="utf-8")
    assert "KC.collect_github(" in dry and "GitHubAdapter" not in dry  # run_dry reuses kiro_collect; it has no collector of its own


# --------------------------------------------------------------------------------------------------------- 2. Git Tags

def test_moved_tag_is_a_content_update_of_that_record_only(tmp_path):
    d, out, r1 = ok(tmp_path)
    ids = by_title(r1, out)
    body = json.loads((d / "bodies/tags-p1.json").read_text(encoding="utf-8"))
    body[0]["commit"]["sha"] = "f" * 40  # v1.1.0 now points to another commit
    write_body(d, "tags-p1.json", json.dumps(body, sort_keys=True, indent=1) + "\n")
    r2 = run(d, out, "run-002", NOW + DAY)
    assert r2["outcome"] == "COMPLETED" and r2["record_ids"] == r1["record_ids"]
    assert [r for r, v in r2["decisions"].items() if v == "CONTENT_UPDATE"] == [ids["v1.1.0"]] and r2["analysed"] == [ids["v1.1.0"]]
    assert sorted(r2["suppressed"]) == sorted([ids["v1.0.0"], ids["v0.9.0"]])
    assert step(r2, 8)["changes"]["https://github-api.example/" + TAGS] == "CONTENT_CHANGED_VALIDATORS_SAME"


def test_identical_rerun_is_a_no_update_run_with_the_same_preview(tmp_path):
    d, out, r1 = ok(tmp_path)
    r2 = run(d, out, "run-002", NOW + DAY)
    assert r2["outcome"] == "COMPLETED" and r2["update_outcome"] == "NO_UPDATES" and r2["analysed"] == []
    assert set(r2["decisions"].values()) == {"UNCHANGED"} and r2["record_ids"] == r1["record_ids"]
    assert rel(out, r2["preview"]) == rel(out, r1["preview"])


def test_tag_without_release_metadata_has_no_date_and_the_run_is_refused_without_preview(tmp_path):
    d = gfx(tmp_path)
    chain(d, TAGS, "tags", tag_pages(["v1.1.0", "v1.0.0"], ["v0.9.0", "v0.8.0"]))
    out = tmp_path / "out"
    res = run(d, out)
    assert res["outcome"] == "REFUSED" and res["stop"]["step"] == 11 and res["stop"]["code"] == "GATE_BLOCK"
    assert "review.unknown_status" in res["stop"]["detail"]  # a tag alone states no release status and has no date
    no_preview(out, res)


# ------------------------------------------------------------------------------------------------- 3. release metadata

def test_new_release_and_tag_is_the_only_new_record(tmp_path):
    d, out, r1 = ok(tmp_path)
    chain(d, TAGS, "tags", tag_pages(["v1.2.0", "v1.1.0", "v1.0.0"], ["v0.9.0"]))
    chain(d, REL, "releases", [rel_page(("v1.2.0", "2026-05-20", False), ("v1.1.0", "2026-04-15", False), ("v1.0.0", "2026-03-01", False)),
                               rel_page(("v0.9.0", "2026-02-01", True))])
    edit(d, "dryrun.json", lambda doc: None)
    set_file_statements(d, "Release status: stable (product: ide; version: 1.2.0). Release status: stable (product: ide; version: 1.1.0). "
                           "Release status: stable (product: ide; version: 1.0.0).")
    r2 = run(d, out, "run-002", NOW + DAY)
    assert r2["outcome"] == "COMPLETED", r2["stop"]
    new = [r for r, v in r2["decisions"].items() if v == "NEW"]
    assert len(new) == 1 and r2["analysed"] == new and len(r2["record_ids"]) == 4
    assert preview_titles(out, r2) == ["v0.9.0", "v1.0.0", "v1.1.0", "v1.2.0"]


def set_file_statements(d, text, etag='"syn-file-2"', last="Thu, 10 Dec 2026 00:00:00 GMT"):
    write_body(d, "file-changelog.json", file_body("# Synthetic changelog (invented test data)\n" + text + "\n"))
    h = dict(JSON_CT, ETag=etag)
    if last:
        h["Last-Modified"] = last
    set_tr(d, FILE, [{"file": "bodies/file-changelog.json", "headers": h}])


def test_prerelease_flag_is_the_only_statement_a_release_makes_and_stable_is_never_inferred(tmp_path):
    d = gfx(tmp_path)
    set_file_statements(d, "Release status: stable (product: ide; version: 1.1.0).")  # nothing for 1.0.0, and its release flags say "full"
    out = tmp_path / "out"
    res = run(d, out)
    assert res["outcome"] == "REFUSED" and res["stop"]["code"] == "GATE_REVIEW_REFUSED" and res["stop"]["step"] == 11
    ups = updates(out)
    assert ups["v1.0.0"]["release_status"] == "unknown" and ups["v1.0.0"]["source_metadata"]["release_status_code"] == "RELEASE_STATUS_NOT_STATED"
    assert ups["v0.9.0"]["release_status"] == "prerelease" and ups["v1.1.0"]["release_status"] == "stable"
    assert gate(out)["verdict"] == "REVIEW"
    no_preview(out, res)
    p = json.loads(rel(out, "private-review/run-001/human-review-package.json"))
    assert p["state"] == "PENDING_HUMAN_REVIEW" and p["publishable"] is False and not (out / "kiro-analysis").exists()


def test_draft_release_flag_is_a_draft_status_and_the_real_gate_blocks_it(tmp_path):
    d = gfx(tmp_path)
    chain(d, REL, "releases", [rel_page(("v1.1.0", "2026-04-15", False), ("v1.0.0", "2026-03-01", False)),
                               json.dumps([{"tag_name": "v0.9.0", "name": "v0.9.0", "published_at": "2026-02-01T09:00:00Z", "prerelease": False,
                                            "draft": True, "html_url": "https://github.com/example-org/example-repo/releases/tag/v0.9.0"}])])
    out = tmp_path / "out"
    res = run(d, out)
    ups = updates(out)
    assert ups["v0.9.0"]["release_status"] == "draft" and ups["v0.9.0"]["source_metadata"]["release_status_basis"]["statement"] == "Release status: draft."
    assert res["outcome"] == "REFUSED" and res["stop"]["code"] == "GATE_BLOCK" and gate(out)["reason_codes"] == ["policy.release_status"]
    no_preview(out, res)


def test_release_flag_contradicting_the_file_is_a_block_and_not_waived(tmp_path):
    d = gfx(tmp_path)
    set_file_statements(d, "Release status: stable (product: ide; version: 1.1.0). Release status: stable (product: ide; version: 1.0.0). "
                           "Release status: stable (product: ide; version: 0.9.0).")  # the release of 0.9.0 is flagged prerelease
    out = tmp_path / "out"
    res = run(d, out)
    assert res["outcome"] == "REFUSED" and res["stop"]["code"] == "GATE_BLOCK" and gate(out)["verdict"] == "BLOCK"
    assert "release_status.contradiction" in gate(out)["reason_codes"]
    assert updates(out)["v0.9.0"]["source_metadata"]["release_status_code"] == "RELEASE_STATUS_CONTRADICTION"
    no_preview(out, res)


# ------------------------------------------------------------------------------------------------ 4. synthetic file metadata

@pytest.mark.parametrize("text,code", [
    ("Release status: stable (product: cli; version: 1.1.0). Release status: stable (product: ide; version: 1.0.0).",
     "RELEASE_STATUS_NOT_STATED"),  # a statement for another product is not evidence for this record
    ("Release status: stable (product: ide; version: 1.0.0). Release status: stable (product: ide; version: 9.9.9).",
     "RELEASE_STATUS_NOT_STATED"),  # a statement for another version does not apply to 1.1.0
    ("Release status: stable. Release status: stable (product: ide; version: 1.0.0).", "RELEASE_STATUS_NOT_STATED"),  # no version: not usable
    ("Release status: shiny (product: ide; version: 1.1.0). Release status: stable (product: ide; version: 1.0.0).", "RELEASE_STATUS_INVALID"),
])
def test_file_statements_that_name_no_record_do_not_make_a_status(tmp_path, text, code):
    d = gfx(tmp_path)
    set_file_statements(d, text)
    out = tmp_path / "out"
    res = run(d, out)
    assert res["outcome"] == "REFUSED" and res["stop"]["code"] == "GATE_REVIEW_REFUSED"
    assert updates(out)["v1.1.0"]["source_metadata"]["release_status_code"] == code and updates(out)["v1.1.0"]["release_status"] == "unknown"
    no_preview(out, res)


def test_file_is_a_pinned_input_but_never_a_record_and_a_statement_change_updates_the_record(tmp_path):
    d, out, r1 = ok(tmp_path)
    ids = by_title(r1, out)
    assert len(r1["record_ids"]) == 3
    set_file_statements(d, "Release status: prerelease (product: ide; version: 1.1.0). Release status: stable (product: ide; version: 1.0.0).")
    r2 = run(d, out, "run-002", NOW + DAY)
    # FEAT-003 (Track B) changed this expectation. Before: outcome COMPLETED (the evidence change was analysed again and previewed with no
    # reanalysis check). After: the release status is evidence, EVIDENCE_CHANGED needs a verified independent reanalysis record, none is
    # supplied, so the run stops at step 13 (REVISION_REANALYSIS_UNVERIFIED) and writes no preview. The record level assertions are kept.
    assert r2["outcome"] == "REFUSED" and r2["stop"]["step"] == 13 and r2["stop"]["code"] == "REVISION_REANALYSIS_UNVERIFIED", r2["stop"]
    assert [r for r, v in r2["decisions"].items() if v == "CONTENT_UPDATE"] == [ids["v1.1.0"]]
    assert step(r2, 8)["changes"]["https://github-api.example/" + FILE] == "CONTENT_CHANGED"
    u = updates(out, "run-002")["v1.1.0"]
    assert u["release_status"] == "prerelease" and u["source_metadata"]["release_status_basis"]["statement"].startswith("Release status: prerelease")


# ---------------------------------------------------------------------------------------------------------- 5. pagination

def test_many_pages_are_all_read_and_pinned(tmp_path):
    d = gfx(tmp_path)
    chain(d, TAGS, "tags", tag_pages(["v1.1.0"], ["v1.0.0"], ["v0.9.0"]))
    out = tmp_path / "out"
    res = run(d, out)
    assert res["outcome"] == "COMPLETED" and res["transport_calls"].count(TAGS) == 1
    assert [c for c in res["transport_calls"] if c.startswith(TAGS)] == [TAGS, TAGS + "?page=2", TAGS + "?page=3"]
    assert step(res, 4)["github"][SID]["pages"] == 6 and len(json.loads(rel(out, "runs/run-001/input-manifest.json"))["inputs"]) == 6


def test_page_limit_of_the_approved_budget_is_never_a_complete_read(tmp_path):
    d = gfx(tmp_path)
    chain(d, TAGS, "tags", tag_pages(["v1.1.0"], ["v1.0.0"], ["v0.9.0"], ["v0.8.0"]))
    edit(d, "budgets.json", lambda doc: doc["budgets"][0].update(max_pages=3))
    from test_adp_wp71_e2e import reapprove
    reapprove(d)
    out = tmp_path / "out"
    res = run(d, out)
    assert res["outcome"] == "REFUSED" and res["stop"]["step"] == 4 and res["stop"]["code"] == "SCOPE_LIMITED"
    assert res["stop"]["state_status"] == "BUDGET_EXHAUSTED"
    no_preview(out, res)
    assert res["artifacts"] == {} and res["update_outcome"] is None


@pytest.mark.parametrize("kind,code", [
    ("cycle", "CYCLIC_PAGINATION"),
    ("cross_host", "BAD_NEXT_LINK"),
    ("other_endpoint", "NEXT_LINK_OUTSIDE_ENDPOINT"),
])
def test_invalid_pagination_is_a_failed_stop_not_a_partial_result(tmp_path, kind, code):
    d = gfx(tmp_path)
    if kind == "cycle":
        outs = [{"file": "bodies/tags-p1.json", "headers": dict(JSON_CT, Link=link(TAGS, 2))},
                {"file": "bodies/tags-p2.json", "headers": dict(JSON_CT, Link=link(TAGS, 2))}]
    else:
        nxt = {"cross_host": "https://evil.example/repos/example-org/example-repo/tags?page=2",
               "other_endpoint": API + "repos/example-org/example-repo/releases?page=2"}[kind]
        outs = [{"file": "bodies/tags-p1.json", "headers": dict(JSON_CT, Link='<%s>; rel="next"' % nxt)}]
    set_tr(d, TAGS, outs)
    out = tmp_path / "out"
    res = run(d, out)
    assert res["outcome"] == "REFUSED" and res["stop"]["step"] == 4 and res["stop"]["state_status"] == "FAILED"
    assert res["stop"]["code"] in (code, "BAD_NEXT_LINK", "NEXT_LINK_OUTSIDE_ENDPOINT")
    no_preview(out, res)
    assert res["artifacts"] == {}


@pytest.mark.parametrize("fault,code", [({"file": "bodies/tags-p1.json", "headers": {}}, "CONTENT_TYPE_MISSING"),
                                        ({"file": "bodies/tags-p1.json", "headers": {"Content-Type": "text/html"}}, "CONTENT_TYPE_NOT_ALLOWED"),
                                        ({"status": 302, "headers": {"Location": "https://elsewhere.example/x", **JSON_CT}}, "REDIRECT_REFUSED"),
                                        ({"status": 404}, "HTTP_404")])
def test_transport_contract_violations_fail_the_run(tmp_path, fault, code):
    d = gfx(tmp_path)
    set_tr(d, TAGS, [fault])
    res = run(d, tmp_path / "out")
    assert res["outcome"] == "REFUSED" and res["stop"]["code"] == code and res["stop"]["state_status"] == "FAILED"
    no_preview(tmp_path / "out", res)


# ------------------------------------------------------- 6. conditional GET, ETag, Last-Modified, 304

def file_request(spy_list, n=-1):
    return [h for u, h in spy_list[n].requests if u == FILE]


def test_second_run_sends_validators_and_a_304_reuses_the_pinned_body(tmp_path, spy):
    d, out, r1 = ok(tmp_path)
    assert file_request(spy, 0) == [{}]  # the first request has no validators
    r2 = run(d, out, "run-002", NOW + DAY)
    assert r2["outcome"] == "COMPLETED" and r2["update_outcome"] == "NO_UPDATES"
    assert file_request(spy, 1) == [{"If-None-Match": '"syn-file-1"', "If-Modified-Since": "Wed, 09 Dec 2026 00:00:00 GMT"}]
    assert [h for u, h in spy[1].requests if u != FILE] == [{}] * 4  # list endpoints are never conditional
    s4 = step(r2, 4)
    assert s4["github"][SID]["not_modified"] == [FILE]
    assert step(r2, 8)["changes"]["https://github-api.example/" + FILE] == "UNCHANGED"
    inp = {i["url"]: i for i in json.loads(rel(out, "runs/run-002/input-manifest.json"))["inputs"]}["https://github-api.example/" + FILE]
    assert inp["etag"] == '"syn-file-1"' and inp["last_modified"] == "Wed, 09 Dec 2026 00:00:00 GMT" and inp["fetched_at"] == "2026-12-09T00:00:00Z"
    assert rel(out, r2["preview"]) == rel(out, r1["preview"])


@pytest.mark.parametrize("drop,sent", [("Last-Modified", ["If-None-Match"]), ("ETag", ["If-Modified-Since"])])
def test_one_validator_only_sends_only_that_header(tmp_path, spy, drop, sent):
    d = gfx(tmp_path)
    edit(d, "dryrun.json", lambda doc: doc["transport"][FILE][0]["headers"].pop(drop))
    out = tmp_path / "out"
    assert run(d, out)["outcome"] == "COMPLETED"
    r2 = run(d, out, "run-002", NOW + DAY)
    assert r2["outcome"] == "COMPLETED" and list(file_request(spy, 1)[0]) == sent
    assert step(r2, 4)["github"][SID]["not_modified"] == [FILE]


def test_explicit_304_outcome_is_reused_only_when_it_matches_the_pin(tmp_path):
    d, out, r1 = ok(tmp_path)
    set_tr(d, FILE, [{"status": 304, "headers": {"ETag": '"syn-file-1"'}}])
    edit(d, "dryrun.json", lambda doc: doc.__setitem__("conditional", False))
    r2 = run(d, out, "run-002", NOW + DAY)
    assert r2["outcome"] == "COMPLETED" and step(r2, 4)["github"][SID]["not_modified"] == [FILE]
    set_tr(d, FILE, [{"status": 304, "headers": {"ETag": '"someone-else"'}}])
    r3 = run(d, out, "run-003", NOW + 2 * DAY)
    assert r3["outcome"] == "REFUSED" and r3["stop"]["code"] == "PIN_MISMATCH_ON_304" and r3["stop"]["state_status"] == "FAILED"
    assert not (out / "preview" / "run-003").exists()


def test_304_without_a_request_that_carried_validators_is_refused(tmp_path):
    d = gfx(tmp_path)
    set_tr(d, FILE, [{"status": 304, "headers": {"ETag": '"syn-file-1"'}}])
    out = tmp_path / "out"
    res = run(d, out)
    assert res["outcome"] == "REFUSED" and res["stop"]["step"] == 4 and res["stop"]["state_status"] == "FAILED"
    no_preview(out, res)


def test_304_with_a_body_is_refused(tmp_path):
    d, out, r1 = ok(tmp_path)
    set_tr(d, FILE, [{"status": 304, "file": "bodies/file-changelog.json", "headers": {"ETag": '"syn-file-1"'}}])
    edit(d, "dryrun.json", lambda doc: doc.__setitem__("conditional", False))
    r2 = run(d, out, "run-002", NOW + DAY)
    assert r2["outcome"] == "REFUSED" and r2["stop"]["code"] == "NOT_MODIFIED_WITH_BODY"
    assert not (out / "preview" / "run-002").exists()


def test_changed_file_answers_200_with_new_validators_and_the_pin_follows(tmp_path):
    d, out, r1 = ok(tmp_path)
    set_file_statements(d, "Release status: stable (product: ide; version: 1.1.0). Release status: stable (product: ide; version: 1.0.0). "
                           "Reviewed again.", etag='"syn-file-2"', last="Thu, 10 Dec 2026 00:00:00 GMT")
    r2 = run(d, out, "run-002", NOW + DAY)
    assert r2["outcome"] == "COMPLETED" and step(r2, 4)["github"][SID]["not_modified"] == []
    inp = {i["url"]: i for i in json.loads(rel(out, "runs/run-002/input-manifest.json"))["inputs"]}["https://github-api.example/" + FILE]
    assert inp["etag"] == '"syn-file-2"' and inp["fetched_at"] == "2026-12-10T00:00:00Z"
    assert step(r2, 8)["changes"]["https://github-api.example/" + FILE] == "CONTENT_CHANGED"


def test_a_tampered_cached_body_is_never_reused_for_a_304(tmp_path):
    d, out, r1 = ok(tmp_path)
    m = json.loads(rel(out, "runs/run-001/input-manifest.json"))
    pin = next(i for i in m["inputs"] if i["url"].endswith("/CHANGELOG.md"))
    (out / "kiro-run" / "bodies" / (pin["content_sha256"] + ".body")).write_bytes(b"tampered")
    r2 = run(d, out, "run-002", NOW + DAY)
    # fail closed: the 304 is not reused with a body that no longer matches its pin
    assert r2["outcome"] == "REFUSED" and r2["stop"]["code"] == "CACHED_BODY_MISMATCH" and r2["stop"]["state_status"] == "FAILED"
    assert not (out / "preview" / "run-002").exists()


# ----------------------------------------------------------------------------- 7. rate limit, 403/429, Retry-After

def test_rate_limit_exhausted_with_a_next_page_is_a_blocked_access_stop(tmp_path):
    d = gfx(tmp_path)
    edit(d, "dryrun.json", lambda doc: doc["transport"][TAGS][0]["headers"].update({"x-ratelimit-remaining": "0"}))
    out = tmp_path / "out"
    res = run(d, out)
    assert res["outcome"] == "REFUSED" and res["stop"]["code"] == "RATE_LIMIT_EXHAUSTED" and res["stop"]["state_status"] == "BLOCKED_ACCESS"
    assert res["transport_calls"] == [TAGS]
    no_preview(out, res)
    r2 = run(d, out, "run-002", NOW + DAY)
    assert r2["stop"]["code"] == "HUMAN_DECISION_REQUIRED" and r2["transport_calls"] == []


@pytest.mark.parametrize("status", [403, 429])
@pytest.mark.parametrize("header,value,days_ok", [("Retry-After", "999999", 12), ("retry-after", "999999", 12), ("Retry-After", "soon", None), (None, None, 1)])
def test_403_429_on_a_later_page_blocks_and_acknowledge_block_applies_retry_after(tmp_path, status, header, value, days_ok):
    d = gfx(tmp_path)
    good = load(d, "dryrun.json")["transport"][REL]
    set_tr(d, REL, [good[0], {"status": status, "headers": {header: value} if header else {}}])
    out = tmp_path / "out"
    r1 = run(d, out)
    assert r1["outcome"] == "REFUSED" and r1["stop"]["code"] == "HTTP_%d" % status and r1["stop"]["state_status"] == "BLOCKED_ACCESS"
    assert r1["transport_calls"] == CALLS[:4]  # no retry and no request after the block (not even the file)
    no_preview(out, r1)
    root = str(out / "kiro-run")
    blk = RS.load(root)["block"]
    assert blk["status"] == status and blk["retry_after"] == value and blk["blocked_at"] == "2026-12-09T00:00:00Z" and blk["step"] == 4
    r2 = run(d, out, "run-001", NOW + DAY)
    assert r2["stop"]["code"] == "HUMAN_DECISION_REQUIRED" and r2["transport_calls"] == []
    with pytest.raises(B.BackfillError) as ei:
        B.acknowledge_block(root, "synthetic-operator", NOW + timedelta(hours=1))
    assert ei.value.code == "ACK_TOO_EARLY"
    if days_ok is None:
        with pytest.raises(B.BackfillError) as ei:
            B.acknowledge_block(root, "synthetic-operator", NOW + timedelta(days=3650))
        assert "fail closed" in str(ei.value)
        return
    if header:
        with pytest.raises(B.BackfillError):
            B.acknowledge_block(root, "synthetic-operator", NOW + timedelta(days=11))
    assert B.acknowledge_block(root, "synthetic-operator", NOW + timedelta(days=days_ok))["status"] == "INTERRUPTED"


@pytest.mark.parametrize("status", [403, 429])
def test_block_resume_after_acknowledgement_does_not_request_the_read_pages_again(tmp_path, status):
    _, ref_out, ref = ok(tmp_path, d=gfx(tmp_path, "ref"), out=tmp_path / "ref-out")
    d = gfx(tmp_path)
    good = load(d, "dryrun.json")["transport"][REL]
    set_tr(d, REL, [good[0], {"status": status, "headers": {"Retry-After": "60"}}])
    out = tmp_path / "out"
    r1 = run(d, out)
    assert r1["stop"]["state_status"] == "BLOCKED_ACCESS"
    st = RS.load(str(out / "kiro-run"))
    assert sorted(u for u, p in st["pages"].items() if p["status"] == "DONE") == sorted([TAGS, TAGS + "?page=2", REL])
    B.acknowledge_block(str(out / "kiro-run"), "synthetic-operator", NOW + 2 * DAY)
    set_tr(d, REL, [good[1]])  # only the page that was not read is answered: a repeated page 1 request would get page 2
    r2 = run(d, out, "run-001", NOW + 2 * DAY)
    assert r2["outcome"] == "COMPLETED", r2["stop"]
    assert r2["transport_calls"] == [REL + "?page=2", FILE]  # the pages read before the block are answered from the state
    s4 = step(r2, 4)
    assert sorted(s4["github"][SID]["replayed"]) == sorted([TAGS, TAGS + "?page=2", REL])
    assert r2["record_ids"] == ref["record_ids"] and rel(out, r2["preview"]) == rel(ref_out, ref["preview"])


def test_replayed_pages_keep_their_first_fetch_time_and_the_gate_is_checked_again(tmp_path):
    d = gfx(tmp_path)
    good = load(d, "dryrun.json")["transport"][REL]
    set_tr(d, REL, [good[0], {"status": 503}])
    out = tmp_path / "out"
    r1 = run(d, out)
    assert r1["outcome"] == "INTERRUPTED" and r1["stop"]["code"] == "HTTP_503" and r1["stop"]["state_status"] == "INTERRUPTED"
    set_tr(d, REL, [good[1]])
    r2 = run(d, out, "run-001", NOW + timedelta(hours=1))
    assert r2["outcome"] == "COMPLETED", r2["stop"]
    m = json.loads(rel(out, "runs/run-001/input-manifest.json"))
    at = {i["url"]: i["fetched_at"] for i in m["inputs"]}
    assert at["https://github-api.example/" + TAGS] == "2026-12-09T00:00:00Z" and at["https://github-api.example/" + FILE] == "2026-12-09T01:00:00Z"


# ------------------------------------------------------------------------------------------------------------ 8. resume

@pytest.mark.parametrize("fault,code,calls", [({"status": 503}, "HTTP_503", CALLS[:4]),
                                              ({"raise": "TimeoutError"}, "TRANSPORT_TIMEOUTERROR", CALLS[:4]),
                                              ({"raise": "ConnectionError"}, "TRANSPORT_CONNECTIONERROR", CALLS[:4]),
                                              ({"raise": "Interrupted"}, "TRANSPORT_INTERRUPTED", CALLS[:4])])
def test_interrupted_run_resumes_to_the_result_of_an_uninterrupted_run(tmp_path, fault, code, calls):
    _, ref_out, ref = ok(tmp_path, d=gfx(tmp_path, "ref"), out=tmp_path / "ref-out")
    d, out = gfx(tmp_path), tmp_path / "out"
    good = load(d, "dryrun.json")["transport"][REL]
    set_tr(d, REL, [good[0], fault])
    r1 = run(d, out)
    assert r1["outcome"] == "INTERRUPTED" and r1["stop"]["step"] == 4 and r1["stop"]["state_status"] == "INTERRUPTED"
    assert r1["stop"]["code"] in (code, "TRANSPORT_OSERROR", "TRANSPORT_EXCEPTION") or code.startswith("TRANSPORT_")
    assert r1["transport_calls"] == calls and r1["artifacts"] == {} and not (out / "runs").exists()
    st = RS.load(str(out / "kiro-run"))
    assert st["status"] == "INTERRUPTED" and len([p for p in st["pages"].values() if p["status"] == "DONE"]) == 3
    set_tr(d, REL, [good[1]])
    r2 = run(d, out, "run-001", NOW + timedelta(hours=1))
    assert r2["outcome"] == "COMPLETED" and r2["transport_calls"] == [REL + "?page=2", FILE]
    assert len(step(r2, 4)["resumed"]) == 3
    assert r2["record_ids"] == ref["record_ids"] and rel(out, r2["preview"]) == rel(ref_out, ref["preview"]) and rel(out, r2["preview"]) == rel(ref_out, ref["preview"])


def test_resume_still_refuses_when_the_state_body_was_altered(tmp_path):
    d, out = gfx(tmp_path), tmp_path / "out"
    good = load(d, "dryrun.json")["transport"][REL]
    set_tr(d, REL, [good[0], {"status": 503}])
    assert run(d, out)["outcome"] == "INTERRUPTED"
    st = RS.load(str(out / "kiro-run"))
    sha = st["pages"][TAGS]["body_sha256"]
    (out / "kiro-run" / "bodies" / (sha + ".body")).write_bytes(b"[]")
    set_tr(d, REL, [good[1]])
    r2 = run(d, out, "run-001", NOW + timedelta(hours=1))
    assert r2["outcome"] == "REFUSED" and r2["stop"]["code"] == "STATE_BODY_MISMATCH" and r2["preview"] is None


def test_request_budget_of_the_session_stops_a_github_source(tmp_path):
    d = gfx(tmp_path)
    edit(d, "budgets.json", lambda doc: doc["budgets"][0].update(max_requests_per_session=3))
    from test_adp_wp71_e2e import reapprove
    reapprove(d)
    out = tmp_path / "out"
    res = run(d, out)
    assert res["outcome"] == "REFUSED" and res["stop"]["state_status"] == "BUDGET_EXHAUSTED" and res["stop"]["code"] in ("SCOPE_LIMITED", "REQUEST_LIMIT_SESSION", "REQUEST_BUDGET_EXCEEDED")
    assert len(res["transport_calls"]) <= 3  # WP7.2 Track A: enforced before each request
    no_preview(out, res)


# ---------------------------------------------------------------------------------------------- 9. permission revocation

@pytest.mark.parametrize("stage,stop_step,code", [(PG.STAGE_PROCESS, 5, "PROCESS_NOT_PERMITTED"),
                                                  (PG.STAGE_PUBLISH, 11, "SCOPE_DECLARATION_INVALID"),
                                                  (PG.STAGE_REDISTRIBUTE, 14, "REDISTRIBUTE_NOT_PERMITTED")])
def test_permission_revoked_between_runs_is_refused_at_that_stage_for_a_github_source(tmp_path, stage, stop_step, code):
    d, out, r1 = ok(tmp_path)
    revoke(d, SID, stage)
    r2 = run(d, out, "run-002", NOW + DAY)
    assert r2["outcome"] == "REFUSED" and r2["stop"]["step"] == stop_step and r2["stop"]["code"] == code and SID in r2["stop"]["detail"]
    assert not (out / "preview" / "run-002").exists() and r2["preview"] is None


def test_acquire_revoked_between_runs_is_refused_before_any_github_request(tmp_path):
    d, out, r1 = ok(tmp_path)
    revoke(d, SID, PG.STAGE_ACQUIRE)
    r2 = run(d, out, "run-002", NOW + DAY)
    assert r2["stop"]["step"] == 2 and r2["stop"]["code"] == "GATE_EVIDENCE_REVOKED" and r2["transport_calls"] == []


def test_permission_revoked_in_the_middle_of_the_collection_stops_it(tmp_path, monkeypatch):
    d = gfx(tmp_path)
    reg_holder = {}
    orig = DR.Registry

    def capture(doc, now=None):
        reg = orig(doc, now=now)
        reg_holder["reg"] = reg
        return reg
    monkeypatch.setattr(DR, "Registry", capture)
    orig_t = KT.synthetic_transport

    def hook_factory(*a, **k):
        def hook(url, n):
            if n == 2:  # between the first and the second page: ACQUIRE evidence is withdrawn
                src = next(s for s in reg_holder["reg"].doc["sources"] if s["source_id"] == SID)
                src["permission_evidence"]["ACQUIRE"]["revoked"] = True
                src["permission_evidence"]["ACQUIRE"]["revoked_at"] = "2026-12-05"
        return orig_t(*a, hook=hook, **k)
    monkeypatch.setattr(DR.KT, "synthetic_transport", hook_factory)
    out = tmp_path / "out"
    res = run(d, out)
    assert res["outcome"] == "REFUSED" and res["stop"]["step"] == 4 and res["transport_calls"] == [TAGS, TAGS + "?page=2"]
    assert res["stop"]["code"] in ("REGISTRY_CHANGED", "GATE_EVIDENCE_REVOKED") or res["stop"]["code"].startswith("GATE_")
    no_preview(out, res)
    assert res["artifacts"] == {}


# --------------------------------------------------------------------------------------- 10. gate enforcement stays intact

def test_github_path_has_no_preview_unless_the_real_gate_says_pass(tmp_path, monkeypatch):
    d = gfx(tmp_path)
    out = tmp_path / "out"
    real = DR.KS.run_gate_scoped

    def review(*a, **k):
        r = real(*a, **k)
        return dict(r, verdict="REVIEW", reason_codes=sorted(set(r["reason_codes"]) | {"SYNTHETIC_FORCED"}))
    monkeypatch.setattr(DR.KS, "run_gate_scoped", review)
    res = run(d, out)
    assert res["outcome"] == "REFUSED" and res["stop"]["code"] == "GATE_REVIEW_REFUSED"
    no_preview(out, res)
    assert (out / "private-review" / "run-001" / "human-review-package.json").is_file()


def test_tampered_gate_artifact_after_the_gate_refuses_the_github_preview(tmp_path, monkeypatch):
    d = gfx(tmp_path)
    out = tmp_path / "out"
    orig = DR._step14

    def tamper(r, st):
        orig(r, st)
        p = next(Path(r.out, "runs", r.run_id, "gate-run", "updates").glob("*.json"))
        p.write_text(p.read_text(encoding="utf-8").replace("stable", "unknown", 1), encoding="utf-8")
    monkeypatch.setattr(DR, "_step14", tamper)
    res = run(d, out)
    assert res["outcome"] == "REFUSED" and res["stop"]["step"] == 15 and res["stop"]["code"] == "PREVIEW_BINDING_REFUSED"
    no_preview(out, res)


# --------------------------------------------------------------------------------------------- 11. product= for availability

def test_availability_product_is_passed_to_the_analysis_through_run_dry(tmp_path):
    """Without `availability_products` the claim "The feature is in public preview" gives PREVIEW (WP7.1 behaviour). With the product name
    the same claim is rejected (SUBJECT_MISMATCH: its subject is not exactly the product), so the status is UNKNOWN."""
    def statuses(name, product):
        d = tmp_path / name
        shutil.copytree(FX, d)
        if product:
            edit(d, "dryrun.json", lambda doc: doc.__setitem__("availability_products", {"ide": product}))
        res = run(d, tmp_path / ("o-" + name))
        assert res["outcome"] == "COMPLETED"
        return res, [json.loads(rel(tmp_path / ("o-" + name), "kiro-analysis/%s/analysis.json" % rid))["availability"]["status"]
                     for rid in res["record_ids"]]
    plain, got = statuses("plain", None)
    assert sorted(got) == ["PREVIEW", "UNKNOWN"]
    named, got = statuses("named", "Kiro IDE")
    assert got == ["UNKNOWN", "UNKNOWN"]
    for rid in named["record_ids"]:
        assert json.loads(rel(tmp_path / "o-named", "kiro-analysis/%s/bundle.json" % rid))["product"] == "Kiro IDE"
        assert "product" not in json.loads(rel(tmp_path / "o-plain", "kiro-analysis/%s/bundle.json" % rid))


def test_github_run_with_an_availability_product_still_reaches_the_preview(tmp_path):
    d = gfx(tmp_path)
    edit(d, "dryrun.json", lambda doc: doc.__setitem__("availability_products", {"ide": "Kiro IDE"}))
    out = tmp_path / "out"
    res = run(d, out)
    assert res["outcome"] == "COMPLETED" and json.loads(rel(out, "kiro-analysis/%s/bundle.json" % res["record_ids"][0]))["product"] == "Kiro IDE"
