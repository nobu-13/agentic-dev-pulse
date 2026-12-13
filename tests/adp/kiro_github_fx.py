"""Formal synthetic input of the GitHub source for kiro_dryrun.run_dry (WP7.2 completion, Track B). No network, no AI-DLC GhApiClient.

`build(dir)` writes the committed fixture directory tests/adp/fixtures/kiro_synthetic/github (a test checks that the committed files
equal this output). One GITHUB_API source `syn-gh-ide` (division ide, owner `example-org`) with three endpoints: tags (2 pages), releases
(2 pages) and a fixed path file CHANGELOG.md (metadata and explicit `Release status:` statements). Variants are made by tests with
`edit_*` helpers on a copy below tmp_path; the committed fixture is never edited in place.

Records: 1.1.0 and 1.0.0 are stated stable by the file, 0.9.0 is stated prerelease by the prerelease flag of its release.
"""
import base64
import json
from pathlib import Path

from adp import kiro_approval as AP
from adp import kiro_scope as KS
from adp.registry import Registry
from adp.util import sha256_text
from adp_helpers import NOW

SID = "syn-gh-ide"
REPO = "repos/example-org/example-repo"
TAGS, REL, FILE = REPO + "/tags", REPO + "/releases", REPO + "/contents/CHANGELOG.md"
ENDPOINTS = [TAGS, REL, FILE]
API = "https://api.github.com/"
HTML = "https://github.com/example-org/example-repo/"
JSON_CT = {"Content-Type": "application/json; charset=utf-8"}
FIXTURE = Path(__file__).resolve().parent / "fixtures" / "kiro_synthetic" / "github"
TAGS_P = [["v1.1.0", "v1.0.0"], ["v0.9.0"]]
REL_P = [[("v1.1.0", "2026-04-15", False), ("v1.0.0", "2026-03-01", False)], [("v0.9.0", "2026-02-01", True)]]
STATEMENTS = ("Release status: stable (product: ide; version: 1.1.0). Release status: stable (product: ide; version: 1.0.0).")
FILE_TEXT = "# Synthetic changelog (invented test data)\n" + STATEMENTS + "\n"


def sha(name):
    return sha256_text("syn-commit-" + name)[:40]


def tags_body(names):
    return json.dumps([{"name": n, "commit": {"sha": sha(n)}} for n in names], sort_keys=True, indent=1) + "\n"


def releases_body(items):
    return json.dumps([{"tag_name": t, "name": t, "published_at": d + "T09:00:00Z", "prerelease": pre, "draft": False,
                        "html_url": HTML + "releases/tag/" + t, "body": "SYNTHETIC NOTES THAT MUST NEVER BE READ"}
                       for t, d, pre in items], sort_keys=True, indent=1) + "\n"


def file_body(text=FILE_TEXT):
    return json.dumps({"path": "CHANGELOG.md", "html_url": HTML + "blob/main/CHANGELOG.md", "encoding": "base64",
                       "content": base64.b64encode(text.encode()).decode(), "sha": sha256_text(text)[:40]}, sort_keys=True, indent=1) + "\n"


def link(path, page):
    return '<%s%s?page=%d>; rel="next"' % (API, path, page)


def source():
    from test_adp_wp71_e2e import FX
    s = json.loads((FX / "registry.json").read_text(encoding="utf-8"))["registry"]["sources"][0]
    s.update(source_id=SID, method="GITHUB_API", endpoints=list(ENDPOINTS), content_types=["metadata"])
    s["rate_limit"]["self_imposed"].update(conditional_get=True, max_requests_per_run=30)
    return s


def bodies(tags=TAGS_P, rel=REL_P, text=FILE_TEXT):
    out = {}
    for i, p in enumerate(tags):
        out["bodies/tags-p%d.json" % (i + 1)] = tags_body(p)
    for i, p in enumerate(rel):
        out["bodies/releases-p%d.json" % (i + 1)] = releases_body(p)
    out["bodies/file-changelog.json"] = file_body(text)
    return out


def transport(n_tags=2, n_rel=2):
    t = {TAGS: [], REL: [], FILE: [{"file": "bodies/file-changelog.json", "headers": dict(JSON_CT, ETag='"syn-file-1"',
                                                                                         **{"Last-Modified": "Wed, 09 Dec 2026 00:00:00 GMT"})}]}
    for path, n, name in ((TAGS, n_tags, "tags"), (REL, n_rel, "releases")):
        for i in range(1, n + 1):
            h = dict(JSON_CT, ETag='"syn-%s-%d"' % (name, i))
            if i < n:
                h["Link"] = link(path, i + 1)
            t[path].append({"file": "bodies/%s-p%d.json" % (name, i), "headers": h})
    return t


def declaration():
    d = {"schema_version": "adp-kiro-scope-declaration/v1", "package": "kiro", "declared_at": "2026-12-01", "valid_until": "2027-06-01",
         "public_statement_ref": "syn-statement-v1", "package_snapshot": {"cli": [], "ide": [SID]},
         "approved_scope": [{"division": "ide", "source_id": SID, "window": {"basis": "APPROVED_BACKFILL", "from": "2026-01-01",
                                                                           "to": "2026-12-31"}}],
         "declared_unsupported": [{"item": i, "reason_code": "NO_SOURCE", "review_date": "2027-01-15"}
                                  for i in ("cli", "web", "crew", "extensions", "models", "powers", "mobile", "agents")]}
    return KS.approve(d, "synthetic-human-reviewer", "2026-12-02")


def budget():
    return {"approved_on": "2026-12-01", "approver": "synthetic-human", "batch_size": 3, "budget_id": "syn-budget-gh-ide",
            "expires_on": "2027-03-31", "max_analysis_per_session": 10, "max_pages": 6, "max_requests_per_session": 12,
            "max_requests_total": 60, "max_retries": 2, "max_sessions": 20, "min_delay_seconds": 1,
            "pages": sorted("https://github-api.example/" + e for e in ENDPOINTS), "source_id": SID, "terms_ref": "synthetic-terms-v1"}


def approval(b, reg):
    return {"approval_id": "syn-approval-gh-ide", "approved_at": "2026-12-01T00:00:00Z", "approved_by": "synthetic-human-approver",
            "budget_digest": AP.budget_digest(b), "budget_id": b["budget_id"], "expires_on": b["expires_on"],
            "permission_evidence_ref": AP.permission_evidence_ref(reg, b["source_id"], NOW),
            "schema_version": "adp-kiro-backfill-approval/v1", "source_id": SID}


def documents():
    """{relative path: text} of the whole fixture directory."""
    reg_doc = {"schema_version": "adp-sources/v1", "sources": [source()]}
    b = budget()
    docs = {
        "registry.json": {"synthetic": True, "registry": reg_doc},
        "declaration.json": {"synthetic": True, "declaration": declaration()},
        "budgets.json": {"synthetic": True, "budgets": [b]},
        "approvals.json": {"synthetic": True, "approvals": [approval(b, Registry(reg_doc, now=NOW))]},
        "dryrun.json": {"schema_version": "adp-kiro-dryrun-fixtures/v1", "synthetic": True, "package": "kiro", "registry": "registry.json",
                        "declaration": "declaration.json", "budgets": "budgets.json", "approvals": "approvals.json", "conditional": True,
                        "divisions": {"divisions": {"cli": {"required_for_package": True, "source_ids": [], "verified_in_phase1": False},
                                                    "ide": {"required_for_package": True, "source_ids": [SID],
                                                            "verified_in_phase1": True}}, "package_wide_source_ids": []},
                        "limits": {"max_updates_per_run": 20}, "transport": transport(),
                        "note": "WP7.2 completion Track B: GitHub source through run_dry. Invented data, reserved hosts, no network."}}
    out = {k: json.dumps(v, ensure_ascii=False, indent=2, sort_keys=True) + "\n" for k, v in docs.items()}
    out.update(bodies())
    return out


def merge_into(d):
    """Add the GitHub source to a copy of the Feed and HTML e2e fixture (tests/adp/fixtures/kiro_synthetic/e2e): one run, three
    methods (OFFICIAL_FEED, PERMITTED_WEB, GITHUB_API), one division, one declaration."""
    d = Path(d)
    docs = documents()

    def load(n):
        return json.loads((d / n).read_text(encoding="utf-8"))

    def save(n, obj):
        (d / n).write_text(json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    reg, bud, app, dr, decl = load("registry.json"), load("budgets.json"), load("approvals.json"), load("dryrun.json"), load("declaration.json")
    reg["registry"]["sources"].append(source())
    bud["budgets"].append(budget())
    app["approvals"].append(approval(budget(), Registry(reg["registry"], now=NOW)))
    gh = json.loads(docs["dryrun.json"])
    dr["divisions"]["divisions"]["ide"]["source_ids"].append(SID)
    dr["transport"].update(gh["transport"])
    dr["conditional"] = True
    c = decl["declaration"]
    c["approved_scope"].append(declaration()["approved_scope"][0])
    c["package_snapshot"]["ide"].append(SID)
    decl["declaration"] = KS.approve(c, "synthetic-human-reviewer", "2026-12-02")
    for n, o in (("registry.json", reg), ("budgets.json", bud), ("approvals.json", app), ("dryrun.json", dr), ("declaration.json", decl)):
        save(n, o)
    for rel in [k for k in docs if k.startswith("bodies/")]:
        (d / rel).parent.mkdir(parents=True, exist_ok=True)
        (d / rel).write_text(docs[rel], encoding="utf-8")
    return d


def build(target):
    target = Path(target)
    for rel, text in documents().items():
        p = target / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    return target


if __name__ == "__main__":
    import sys
    build(sys.argv[1] if len(sys.argv) > 1 else FIXTURE)
