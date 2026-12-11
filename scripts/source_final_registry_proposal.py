#!/usr/bin/env python3
"""WP4 (source-eligibility-final): write the PROPOSED formal Source Registry entries for aidlc-git-files, aidlc-release-meta, aidlc-tags.

Offline and deterministic. Reads sources.json (never writes it) and writes, under docs/evidence/phase-1/source-eligibility-final/:
  sources.proposed.json   the whole registry with only the three aidlc entries changed (everything else byte-identical)
  sources.proposed.diff   unified diff sources.json -> sources.proposed.json
Nothing is enabled. verified_by, verified_at, enabled_by and enabled_at stay null: only a human may fill them in.
The wording never claims that an individual permission was requested or received. The statements are readings of published terms.
"""
import copy
import difflib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "evidence" / "phase-1" / "source-eligibility-final"
CHECKED = "2026-12-11"
REEVAL = "2027-03-11"  # provisional (three months); a human sets the final date
PIN = "30d674ed196c7051222130ce344bf513c82eff2b"
TERMS = [
    {"url": "https://docs.github.com/en/site-policy/github-terms/github-terms-of-service", "last_updated": "2026-04-27", "checked_at": CHECKED},
    {"url": "https://docs.github.com/en/site-policy/acceptable-use-policies/github-acceptable-use-policies", "last_updated": None, "checked_at": CHECKED},
    {"url": "https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api", "last_updated": None, "checked_at": CHECKED},
    {"url": "https://docs.github.com/en/rest/using-the-rest-api/best-practices-for-using-the-rest-api", "last_updated": None, "checked_at": CHECKED},
    {"url": "https://docs.github.com/en/rest/using-the-rest-api/using-pagination-in-the-rest-api", "last_updated": None, "checked_at": CHECKED},
]
NOT_VERIFIED = "Agent-proposed on %s from published terms. Not verified by a human. No individual permission was requested from or received from GitHub or AWS." % CHECKED
ACCESS = ("Read-only REST GET through the authenticated gh client, serial, with the self-imposed limits of this entry. GitHub Terms of Service section H (API Terms) "
          "and Acceptable Use Policies section 7 (collection through the API is separate from scraping) were read on %s. " % CHECKED) + NOT_VERIFIED
RATE_DOC = ("REST primary limit 5,000 requests per hour for an authenticated user (60 unauthenticated); secondary limits (concurrency, points per minute, content creation) "
            "exist and may change without notice; on 403/429 follow Retry-After or x-ratelimit-reset. Read %s. The self-imposed caps are far below the primary limit." % CHECKED)
EVIDENCE_LICENSE = [
    {"url": "https://github.com/awslabs/aidlc-workflows", "label": "VERIFIED"},
    {"url": "https://github.com/awslabs/aidlc-workflows/blob/%s/LICENSE" % PIN, "label": "VERIFIED"},
    {"url": "https://raw.githubusercontent.com/spdx/license-list-data/main/text/MIT-0.txt", "label": "VERIFIED"},
    {"url": "https://opensource.org/license/mit-0", "label": "REPORTED"},
    {"url": "https://spdx.github.io/license-list-data/MIT-0.html", "label": "REPORTED"},
]
EVIDENCE_META = [
    {"url": "https://github.com/awslabs/aidlc-workflows", "label": "VERIFIED"},
    {"url": "https://github.com/awslabs/aidlc-workflows/releases", "label": "VERIFIED"},
    {"url": "https://docs.github.com/en/site-policy/github-terms/github-terms-of-service", "label": "VERIFIED"},
]
TRIGGERS = ["HTTP_403", "HTTP_429", "TERMS_UPDATED", "LICENSE_CHANGED", "SCOPE_EXTENDED", "GITHUB_API_TERMS_CHANGED"]
HUMAN = ["Verify the license reading and every permission below, then record verified_by and verified_at",
         "Decide the formal enabling and record enabled_by and enabled_at (only a human; this proposal leaves them null)",
         "Confirm the final re_evaluation date (provisional %s)" % REEVAL]
BACKFILL = {"mode": "Historical Backfill starts only when a human starts it; it is not a scheduled run",
            "inventory": "REST list pages up to max_pages 50 at per_page 100; incomplete reads make the Inventory INCOMPLETE and backfill-init refuses it",
            "min_interval_s": 1.0, "min_interval_enforced": True,
            "max_requests_per_run": "not applied: the 30-request cap of the scheduled run is enforced by the adapter guard, the inventory fetcher has no request counter (page cap only)",
            "file_reads": "CHANGELOG.md of each candidate commit; the Inventory snapshot reads raw.githubusercontent.com, rebuild from pinned commits reads contents?ref=<commit> through the guard",
            "note": "Historical Backfill limits and scheduled-run limits are separate; a limit hit is resumable and never COMPLETE or NO_UPDATES"}
SCHEDULED = {"max_requests_per_run": 30, "min_interval_s": 1, "conditional_get": False,
             "conditional_get_note": "declared true in the current sources.json but no code sends If-None-Match or If-Modified-Since (checked 2026-12-11); the proposal does not claim it",
             "on_limit": "LIMITED or INCOMPLETE scope, package COLLECTION_PARTIAL or COLLECTION_FAILED; never COMPLETE and never NO_UPDATES; no retry inside the run"}


def common(final):
    return {"proposal_status": "AGENT_PROPOSAL_NOT_APPROVED", "schema_status": "additional property, not in sources.schema.json v1 (see schema-extension.proposal.json)",
            "checked_at": CHECKED, "reeval_due_provisional": REEVAL, "limits": {"scheduled_run": SCHEDULED, "historical_backfill": BACKFILL}, "human_actions_required": HUMAN, **final}


def git_files(s):
    s = copy.deepcopy(s)
    s["terms_urls"] = TERMS
    s["license"] = {"spdx": "MIT-0", "scope": ("Repository files of awslabs/aidlc-workflows read at a pinned commit (used here: root CHANGELOG.md and README.md). "
                                              "The root LICENSE (one blob, MIT-0 text) is identical at all 34 pinned commits; at v1.0.0 and v1.0.1 sub-paths under scripts/ also carry other licenses or notices "
                                              "(not used). Does not cover GitHub API responses.")}
    s["automation_permission"] = {"state": "GRANTED", "basis": ["SERVICE_TERMS"], "evidence": ACCESS}
    s["processing_permission"] = {"state": "GRANTED", "basis": ["LICENSE"], "evidence": (
        "Basis is the MIT-0 text of the repository LICENSE (blob 09951d9f at every pinned commit checked), which permits use and modification of the files without attribution. "
        "AI processing by an agent; no external LLM API; no model training. Scope: root repository files only. " + NOT_VERIFIED)}
    s["publication_permission"] = {"state": "GRANTED", "basis": ["LICENSE"], "evidence": (
        "Basis is MIT-0 (publish and distribute). Published are AI-written summaries, quotes of at most 200 characters and commit-pinned permalinks. "
        "The limits come from project policy, not from the license. " + NOT_VERIFIED)}
    s["redistribution_permission"] = {"state": "CONDITIONAL", "basis": ["LICENSE"], "evidence": (
        "Two layers are kept apart. License scope: MIT-0 allows redistribution of the repository files. Project policy: no full reproduction, no full translation, no raw source text in the public repo. "
        "A human confirms that the narrower project policy is intended. Not a license limitation. " + NOT_VERIFIED)}
    s["rate_limit"] = {"documented": RATE_DOC, "self_imposed": {"max_requests_per_run": 30, "min_interval_s": 1, "conditional_get": False}}
    s["eligibility_status"], s["conditions"], s["mvp_adoption"] = "ELIGIBLE", [], "ADOPT"
    s["evidence"], s["reeval_due"], s["reeval_triggers"] = EVIDENCE_LICENSE, REEVAL, TRIGGERS
    s["final_eligibility"] = common({
        "layers": {"license_grant": "MIT-0 on repository files (processing, publication, redistribution within scope)",
                   "service_terms": "GitHub Terms of Service H and Acceptable Use Policies for automated read-only REST access",
                   "project_decision": "no full reproduction, no full translation, quotes up to 200 characters, AI-generated disclosure, link to the pinned source"},
        "use_scope": ["CHANGELOG.md and README.md at commit SHAs resolved from the release tags of awslabs/aidlc-workflows", "section of one version at a time", "evidence: line hashes, blob SHA, permalinks, quotes up to 200 characters"],
        "exclusions": ["files under another license or notice (scripts/aidlc-designreview, scripts/aidlc-traceability, scripts/aidlc-codereview at v1.0.0 and v1.0.1)",
                       "supplement_paths widening (core/, docs/): a separate human decision, not part of this entry", "images, logos and binary files", "Release Notes body", "Issues, pull requests and discussions",
                       "GitHub Pages and the atom feed", "files at an unpinned ref", "full text reproduction and full translation"],
        "redistribution": {"license_scope": "MIT-0 permits it for root repository files", "project_policy": "raw text is not redistributed; only short quotes and permalinks"},
        "reeval_conditions": ["LICENSE blob changes at a newly pinned commit", "GitHub terms or API rate-limit documentation change", "HTTP 403 or 429", "a new path or file type is added to the use scope"]})
    return s


def meta(s, endpoint_note, fields, excluded, what):
    s = copy.deepcopy(s)
    s["terms_urls"] = TERMS
    s["license"] = {"spdx": "UNKNOWN", "scope": ("Not applied: the repository license (MIT-0) covers repository files, not GitHub API responses. %s are facts held by GitHub; "
                                                  "their use rests on the GitHub terms and a human decision." % what)}
    s["automation_permission"] = {"state": "GRANTED", "basis": ["SERVICE_TERMS"], "evidence": ACCESS}
    cond = ("Factual metadata of this repository (%s). The repository MIT-0 is not applied to the API response. In the GitHub terms read on %s no restriction on this use was found; "
            "finding no restriction is not a grant. Moves to GRANTED only after a human decision recorded as HUMAN_DECISION. " % (fields, CHECKED)) + NOT_VERIFIED
    s["processing_permission"] = {"state": "CONDITIONAL", "basis": ["SERVICE_TERMS"], "evidence": cond}
    s["publication_permission"] = {"state": "CONDITIONAL", "basis": ["SERVICE_TERMS"], "evidence": cond}
    s["redistribution_permission"] = {"state": "UNCONFIRMED", "basis": ["NONE"], "evidence": (
        "Not required for the MVP. Individual facts (version, date, commit SHA, URL) are shown with a link; raw API responses are not published or redistributed.")}
    s["rate_limit"] = {"documented": RATE_DOC, "self_imposed": {"max_requests_per_run": 30, "min_interval_s": 1, "conditional_get": False}}
    s["eligibility_status"] = "CONDITIONAL"
    s["conditions"] = [{"text": "A human decision (HUMAN_DECISION) that this factual metadata may be processed and published under the GitHub terms is recorded", "satisfied": False}]
    s["mvp_adoption"] = "ADOPT"
    s["evidence"], s["reeval_due"], s["reeval_triggers"] = EVIDENCE_META, REEVAL, TRIGGERS
    s["final_eligibility"] = common({
        "layers": {"license_grant": "none applied (MIT-0 is not applied to API responses)", "service_terms": "GitHub Terms of Service H and Acceptable Use Policies for automated read-only REST access",
                   "project_decision": "facts only; no raw API response is published; decision pending (HUMAN_DECISION)"},
        "use_scope": [endpoint_note, "fields: " + fields],
        "exclusions": excluded + ["the whole API response is not published or stored", "Release Notes body (the API returns it, the code never reads or stores it)"],
        "redistribution": {"license_scope": "not applicable (no license applied)", "project_policy": "single facts with a link, no raw response"},
        "reeval_conditions": ["GitHub terms or API documentation change", "HTTP 403 or 429", "a new field is added to the use scope", "the human decision is withdrawn or changed"],
        "grant_basis_note": "NO_RESTRICTION_FOUND alone is not accepted as a grant basis in this proposal"})
    return s


def build(doc):
    out = copy.deepcopy(doc)
    by = {s["source_id"]: i for i, s in enumerate(out["sources"])}
    o = out["sources"]
    o[by["aidlc-git-files"]] = git_files(o[by["aidlc-git-files"]])
    o[by["aidlc-release-meta"]] = meta(o[by["aidlc-release-meta"]], "GET repos/awslabs/aidlc-workflows/releases (list, metadata fields only)",
                                       "tag_name, name, published_at, prerelease, draft, html_url",
                                       ["body", "assets", "author and reactions", "tarball and zipball URLs"], "Release metadata")
    o[by["aidlc-tags"]] = meta(o[by["aidlc-tags"]], "GET repos/awslabs/aidlc-workflows/tags (list)", "name, commit.sha",
                               ["tarball and zipball URLs", "node_id"], "Tag names and tag commit SHAs")
    return out


def main():
    raw = (ROOT / "sources.json").read_text(encoding="utf-8")
    doc = json.loads(raw)
    assert json.dumps(doc, indent=2, ensure_ascii=False) + "\n" == raw, "sources.json formatting changed"
    new = json.dumps(build(doc), indent=2, ensure_ascii=False) + "\n"
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "sources.proposed.json").write_text(new, encoding="utf-8")
    diff = "".join(difflib.unified_diff(raw.splitlines(True), new.splitlines(True), "a/sources.json", "b/docs/evidence/phase-1/source-eligibility-final/sources.proposed.json", n=2))
    (OUT / "sources.proposed.diff").write_text(diff, encoding="utf-8")
    print("diff lines", diff.count("\n"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
