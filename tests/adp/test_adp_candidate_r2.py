"""Candidate revision r2 of the AI-DLC analyses (v2.11.5, v2.11.4): hashes, scope of the edits, quote size, ja/en consistency, gates.

Offline and deterministic. These tests check the files in the repository. They do not check that a claim is true: the semantic check was done by an
AI agent (recorded in semantic-verification.json) and is not human fact checking. Nothing here approves or publishes anything.
"""
import hashlib
import json
import re
import tempfile
from pathlib import Path

import pytest

from adp import analysis as AN
from adp import publish_check as PC
from adp import quality as Q
from adp import record as Rec
from adp import urlcheck as U
from adp.registry import Registry
from adp_helpers import registered_approval_only  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
EV1 = ROOT / "docs" / "evidence" / "phase-1" / "technical-evidence-audit"
EV = ROOT / "docs" / "evidence" / "phase-1" / "technical-evidence-audit-r2"
C1 = EV1 / "aidlc-candidate"
C2 = EV / "aidlc-candidate-r2"
DOC = ROOT / "docs" / "design" / "phase-1" / "technical-evidence-audit-r2"
VERSIONS = ("11.5", "11.4")
CLASSES = {"SUPPORTED", "PARTIALLY_SUPPORTED", "UNSUPPORTED", "CONTRADICTED", "INFERENCE", "UNKNOWN"}


def _uid(v):
    return "aidlc-release-v2.%s" % v


def _load(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def _r2(v):
    return _load(C2 / "candidate-site-data" / "updates" / (_uid(v) + ".json"))


def _r1(v):
    return _load(C1 / "candidate-site-data" / "updates" / (_uid(v) + ".json"))


def _claims(d):
    return {c["claim_id"]: c for c in d["record"]["claims"]}


def _sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def _run(a, b):
    """Longest common substring length (exact)."""
    best = 0
    for i in range(len(a)):
        while i + best + 1 <= len(a) and a[i:i + best + 1] in b:
            best += 1
    return best


@pytest.mark.parametrize("v", VERSIONS)
def test_r2_record_validates_and_is_not_approved(v):
    d = _r2(v)
    rec = d["record"]
    assert Rec.validate_record(rec) == [] and U.external_url_problems(rec) == []
    assert rec["source_metadata"]["analysis"]["output_sha256"] == AN.analysis_digest(rec)
    assert Q.pin_problems(rec) == [] and Q.unknown_record_problems(rec) == [] and Q.aws_record_problems(rec) == []
    assert Q.coverage_record_problems(rec) == []
    assert Q.parity_record_flags(rec) == [] and Q.condition_record_flags(rec) == []
    assert rec["review_status"] == "REVIEW_REQUIRED" and "human_review" not in d
    assert d["labels"]["preview_not_published"] is True and d["labels"]["candidate_not_published"] is True
    assert rec["source_metadata"]["analysis"]["candidate_revision"]["revision"] == "adp-technical-evidence-audit/r2"
    assert rec["source_metadata"]["analysis"]["candidate_revision"]["human_review"] == "NOT_DONE"


def test_nothing_in_r2_is_approved_and_no_site_data_exists():
    for p in EV.rglob("*"):
        if p.is_file() and "past-evidence-manifest" not in p.name:
            assert "HUMAN_APPROVED" not in p.read_text(encoding="utf-8"), p
    assert not (ROOT / "data" / "site-data").exists() or registered_approval_only()


def test_hashes_match_files_records_previews_and_outputs():
    h = _load(EV / "candidate-hashes.json")
    assert h["status"] == "CANDIDATE_NOT_PUBLISHED" and h["human_review"] == "NOT_DONE" and h["revision"] == "adp-technical-evidence-audit/r2"
    r1h = _load(EV1 / "candidate-hashes.json")
    assert {r["update_id"] for r in h["records"]} == {_uid(v) for v in VERSIONS}
    for r in h["records"]:
        p = C2.parent / r["file"]
        assert _sha(p) == r["file_sha256"]
        assert PC.review_digest(_load(p)["record"]) == r["record_sha256"]
        old = next(x for x in r1h["records"] if x["update_id"] == r["update_id"])
        assert r["r1_record_sha256"] == old["record_sha256"] and r["original_base_record_sha256"] == old["base_record_sha256"]
        assert r["record_sha256"] != r["r1_record_sha256"]  # r2 really is a new revision
        assert _sha(C2.parent / r["analysis_output_file"]) == r["analysis_output_sha256"]
        for lang in ("en", "ja"):
            assert _sha(C2 / "preview" / ("%s.%s.md" % (r["update_id"], lang))) == r["preview_sha256"][lang]
    assert _sha(C2 / "candidate-site-data" / "index.json") == h["index_file_sha256"] == h["r1_index_file_sha256"]
    # the hash of the r1 candidate in the old evidence is untouched
    for r in r1h["records"]:
        assert PC.review_digest(_r1(r["update_id"].replace("aidlc-release-v2.", ""))["record"]) == r["record_sha256"]


def test_analysis_output_matches_the_record_claims():
    for v in VERSIONS:
        out = _load(C2 / "analysis-output" / (_uid(v) + ".json"))
        rec_claims = _claims(_r2(v))
        texts = {}
        for sec, items in out["fields"].items():
            for it in items:
                texts[json.dumps(it["text"], sort_keys=True)] = it
        for c in rec_claims.values():
            assert json.dumps(c["text"], sort_keys=True) in texts, "%s/%s: analysis output differs from the record" % (v, c["claim_id"])


def test_edits_touch_only_the_listed_claims_and_both_languages():
    diff = _load(C2 / "before-after-diff.json")
    assert diff["original_unchanged"] is True and diff["r1_unchanged"] is True
    seen = 0
    for v in VERSIONS:
        listed = {c["claim_id"]: c for c in diff["changes"][v]}
        a, b = _claims(_r1(v)), _claims(_r2(v))
        assert set(a) == set(b)
        changed = {k for k in b if b[k] != a[k]}
        assert changed == set(listed)
        for k in changed:
            for lang in ("en", "ja"):
                assert b[k]["text"][lang] != a[k]["text"][lang], "%s/%s %s not edited with its translation" % (v, k, lang)
                assert b[k]["text"][lang].strip()
            assert b[k]["evidence_refs"] == a[k]["evidence_refs"] and b[k]["kind"] == a[k]["kind"] and b[k].get("scope") == a[k].get("scope")
            assert listed[k]["before"] == a[k]["text"] and listed[k]["after"] == b[k]["text"]
            # code spans (commands, flags, exit codes, error strings) stay the same set in both languages
            ens = set(re.findall(r"`([^`]+)`", b[k]["text"]["en"]))
            jas = set(re.findall(r"`([^`]+)`", b[k]["text"]["ja"]))
            assert ens == jas, "%s/%s code spans differ between en and ja: %s" % (v, k, sorted(ens ^ jas))
        seen += len(changed)
        ra, rb = _r1(v)["record"], _r2(v)["record"]
        for key in ("summary", "title", "evidence_references", "source_references", "content_sha256", "update_id", "version"):
            assert ra[key] == rb[key], key
        assert ra["source_metadata"]["analysis"]["quick_summary"] == rb["source_metadata"]["analysis"]["quick_summary"]
    assert seen == 28


def test_commands_and_exit_codes_survive_the_rewrites():
    must = {("11.5", "specific-changes-4"): ["`--help`", "`-h`", "`help`", "exits 0", "exits 1", "`workspace-sync does not take <flag>; nothing was changed`", "`--force`", "`--project-dir <path>`"],
            ("11.5", "specific-changes-6"): ["exits 0", "`no installed plugins; nothing to sync`", "exit 1", "`host inventory unavailable; ...`", "`bun .aidlc/tools/<plugin-tool>.ts ...`"],
            ("11.5", "specific-changes-7"): ["`agentModels`", "`Warning:`", "`\"status\"`"],
            ("11.4", "specific-changes-4"): ["`- **Integration branch**: <name>`", "`## Way of Working`", "exit 1", "`aidlc unit share`"],
            ("11.4", "specific-changes-7"): ["`--url`", "`repos.json`", "`Nothing was added: ...`", "`not_added`", "`git@github.com:<org>/<name>.git`"],
            ("11.4", "specific-changes-11"): ["`data.checks`", "`\"warning\"`", "`aidlc engine gen runners --check`", "exits 1"],
            ("11.4", "specific-changes-23"): ["`AllSigned`", "`Restricted`", "`command pointer validation failed`", "`Windows uninstall recovery failed: invalid Windows uninstall journal(s)`", "`irm ... | iex`"],
            ("11.4", "specific-changes-24"): ["`aidlc plugin build <harness>`", "`/aidlc plugin select --rules-level <plugin>=<org|team|project>`"]}
    for (v, cid), needles in must.items():
        en = _claims(_r2(v))[cid]["text"]["en"]
        for n in needles:
            assert n in en, "%s/%s lost %s" % (v, cid, n)


@pytest.mark.parametrize("v", VERSIONS)
def test_quote_size_and_no_long_verbatim_run_against_the_quotes(v):
    rec = _r2(v)["record"]
    quotes = [e.get("excerpt", "") for e in rec["evidence_references"] if e.get("excerpt")]
    assert quotes and max(len(q) for q in quotes) <= 200
    for c in rec["claims"]:
        if c["kind"] == "FACT":
            assert max((_run(c["text"]["en"], q) for q in quotes), default=0) < 200, c["claim_id"]


def test_verbatim_check_file_is_consistent_with_the_records():
    vb = _load(EV / "verbatim-check.json")
    assert "not a legal safe harbor" in vb["note"]
    for v in VERSIONS:
        x = vb["versions"][v]
        assert x["claims_at_or_over_200_after"] == [] and x["max_run_cited_after"] < 200 and x["max_run_whole_file_after"] < 200
        claims = _claims(_r2(v))
        for row in x["claims"]:
            assert row["en_chars_after"] == len(claims[row["claim_id"]]["text"]["en"])
        assert {r["claim_id"] for r in x["claims"]} == {k for k, c in claims.items() if c["kind"] == "FACT"}
    assert sum(len(vb["versions"][v]["claims_at_or_over_200_before"]) for v in VERSIONS) == 11


def test_semantic_verification_covers_the_51_plus_the_six_and_is_labelled_ai():
    s = _load(EV / "semantic-verification.json")
    assert s["verification_kind"] == "AI_VERIFICATION" and s["human_fact_check"] == "NOT_DONE" and s["release_notes_body_used"] is False
    assert s["behavior_execution"] == "NOT_EXECUTED" and set(s["sources_used"]) == {"aidlc-git-files", "aidlc-tags", "aidlc-release-meta"}
    audit = _load(EV1 / "claim-audit.json")["claims"]
    token = {(v, r["claim_id"]) for v in VERSIONS for r in audit[v] if r["verification_depth"] == "AI_TOKEN_CHECK"}
    assert len(token) == 51
    rows = {(r["version"], r["claim_id"]): r for r in s["claims"]}
    assert token <= set(rows) and len(rows) == 56 == s["reviewed_claims"]
    assert {("11.5", "specific-changes-2"), ("11.5", "compatibility-2"), ("11.5", "applicability-1"),
            ("11.4", "specific-changes-10"), ("11.4", "how-to-use-2"), ("11.4", "security-considerations-2")} <= set(rows)
    counts = {k: 0 for k in CLASSES}
    for (v, cid), r in rows.items():
        assert r["classification_checked_text"] in CLASSES and r["kind"] == "FACT"
        counts[r["classification_checked_text"]] += 1
        if r["classification_checked_text"] != "SUPPORTED":
            assert r["issue"] and r["r2_action"] == "TEXT_CORRECTED" and r["after_fix_ai_recheck"] == "SUPPORTED", (v, cid)
        # an edited text may name a release (2.11.0 / 2.11.4) that the cited lines do not repeat; no other ungrounded token is allowed
        assert set(r["ungrounded_code_or_number_tokens_in_r2_text"]) <= ({"2.11.0", "2.11.4", "2.11.5"} if r["r2_action"] == "TEXT_CORRECTED" else set(r["ungrounded_code_or_number_tokens_in_r2_text"]))
        assert cid in _claims(_r2(v))
    assert counts == s["counts_checked_text"] and counts["PARTIALLY_SUPPORTED"] == 17 and counts["SUPPORTED"] == 39
    assert counts["UNSUPPORTED"] == counts["CONTRADICTED"] == counts["INFERENCE"] == counts["UNKNOWN"] == 0


def test_previews_have_no_trailing_whitespace_and_carry_the_labels():
    for p in (C2 / "preview").glob("*.md"):
        text = p.read_text(encoding="utf-8")
        assert not [i for i, line in enumerate(text.splitlines(), 1) if line != line.rstrip()], p
        assert "NOT PUBLISHED" in text or "未公開" in text
        assert text.endswith("\n") and not text.endswith("\n\n")


def test_publication_gate_still_refuses_r2_and_the_refusals_are_the_intended_ones():
    with tempfile.TemporaryDirectory() as td:
        site = Path(td) / "site-data"
        (site / "updates").mkdir(parents=True)
        items = []
        for v in VERSIONS:
            d = _r2(v)
            (site / "updates" / (_uid(v) + ".json")).write_text(json.dumps(d), encoding="utf-8")
            items.append({"update_id": d["record"]["update_id"], "review_status": "REVIEW_REQUIRED", "data_origin": "REAL"})
        (site / "index.json").write_text(json.dumps({"schema_version": "adp-site-data/v1", "published": False, "preview_not_published": True,
                                                     "data_origin": "REAL", "items": items}), encoding="utf-8")
        codes = {c for c, _ in PC.check_published(td, Registry.load(), allow_any_dir=True)}
    assert {"NO_HUMAN_REVIEW", "REVIEW_STATUS", "PREVIEW"} <= codes
    assert not codes & {"EXTERNAL_URL_NOT_HTTPS", "RECORD_SCHEMA", "RECORD_CHANGED_AFTER_REVIEW", "STALE_REVIEW"}
    v = _load(EV / "validation.json")
    assert v["publication_gate_probe"]["refused"] is True and not v["publication_gate_probe"]["https_error"] and not v["publication_gate_probe"]["schema_error"]
    assert v["data_site_data_created"] is False and v["human_review"] == "NOT_DONE"
    for ver in VERSIONS:
        assert v["record_checks"][ver]["problems"] == [] and v["record_checks"][ver]["mechanical_flags"] == []
        assert v["references_match"][ver] == v["references_checked"][ver] == len(_r2(ver)["record"]["evidence_references"])


def test_full_quality_gate_run_result_is_recorded_honestly():
    g = _load(EV / "gate-run" / "twin-comparison.json")
    assert g["gate_verdict"] in ("PASS", "REVIEW") and set(g["gate_reason_codes"]) <= {"review.unknowns"}
    assert g["remote_writes"] == 0 and g["sources_json_changed"] is False and "twins" in g["limit"]
    for v in VERSIONS:
        t = g["twins"][_uid(v)]
        assert t["claims_equal"] and t["evidence_references_equal"] and t["summary_title_equal"]
        assert t["analysis_output_sha256_twin"] == t["analysis_output_sha256_candidate"] == _r2(v)["record"]["source_metadata"]["analysis"]["output_sha256"]
    res = _load(EV / "gate-run" / "gate-result.json")
    assert res["verdict"] == g["gate_verdict"] and not [c for c in res["checks"] if c["result"] == "FAILED" and c["id"] != "review.unknowns"]


def test_kiro_official_site_sources_stay_disabled_and_aidlc_sources_are_not_enabled_in_the_registry():
    sources = _load(ROOT / "sources.json")["sources"]
    for s in sources:
        if s["source_id"] in ("kiro-changelog-page", "kiro-docs"):  # WP9: the feeds and .md indexes are enabled collection targets
            assert s["enabled"] is False and s["eligibility_status"] in ("CONDITIONAL", "EXCLUDED"), s["source_id"]
        if s["source_id"] == "aidlc-release-notes":
            assert s["enabled"] is False, s["source_id"]
        if s["source_id"] in ("aidlc-git-files", "aidlc-tags", "aidlc-release-meta"):
            assert s["enabled"] is True, s["source_id"]  # formally enabled 2026-12-11 (source registry activation)
    notes = next(s for s in sources if s["source_id"] == "aidlc-release-notes")
    assert notes["eligibility_status"] == "CONDITIONAL"
    for v in VERSIONS:
        for e in _r2(v)["record"]["evidence_references"]:
            assert e["source_id"] in ("aidlc-git-files", "aidlc-tags", "aidlc-release-meta")


def test_documents_exist_and_keep_the_required_distinctions():
    terms = (DOC / "source-terms-review.md").read_text(encoding="utf-8")
    for needle in ("MIT-0", "09951d9f8743a65d034616e602995a40a56c5cbd", "not a human approval", "Release Notes body is separate", "supplement_paths",
                   "Agent proposals", "NOT_EXECUTED", "UNKNOWN", "project policy"):
        assert needle.lower() in terms.lower(), needle
    review = (DOC / "human-review.md").read_text(encoding="utf-8")
    for n in range(1, 10):
        assert re.search(r"^## %d\. " % n, review, re.M), n
    for needle in ("AI verification, not human fact checking", "early publication", "two-package MVP", "- [ ]", "HUMAN_APPROVED"):
        assert needle in review, needle
    assert "- [x]" not in review.lower()
    assert not [i for i, line in enumerate(review.splitlines(), 1) if line != line.rstrip()]
    supp = (DOC / "pending-wording-supplement.md").read_text(encoding="utf-8")
    assert "82ee9b7a2031c7f9ab539b6cb390f63b535f6957" in supp and "APPROVED" in supp
    report = (ROOT / "docs" / "design" / "phase-1" / "technical-evidence-audit" / "final-report.md").read_text(encoding="utf-8")
    assert "Independent review PENDING (section 12)" not in report
