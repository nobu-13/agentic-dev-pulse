#!/usr/bin/env python3
"""Integrated content improvement WP7: the Human Review Package for the 34 revised candidates.

Built from committed files of docs/evidence/phase-1/integrated-content-improvement/ only (read only): candidates/<version>/{record.json,
change-log.json}, wp7/offline-verification.json and wp7/live-rebuild.json (written by scripts/integrated_wp7_verify.py), quality-gate-after.json
and integrated-findings.json. The independent re-review result is read from independent-re-review/results.json when that file exists and its
entry names the current Review Digest; otherwise the entry shows PENDING. Deterministic: no model, no network, no clock. Nothing is approved and
HUMAN_APPROVED is never written. data/ and site-data are not touched. Only text already in the records and change logs is copied; no raw
CHANGELOG body is read.

Writes review-package/index.md, review-package/<version>.md, review-package/triage.md and wp7/README.md.
Usage: python3 scripts/integrated_review_package.py [--check]
"""
import argparse
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))

from adp.publish_check import review_digest  # noqa: E402

_spec = importlib.util.spec_from_file_location("recovery_review_package", os.path.join(HERE, "recovery_review_package.py"))
RRP = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(RRP)

ICI = os.path.join(ROOT, "docs", "evidence", "phase-1", "integrated-content-improvement")
CAND = os.path.join(ICI, "candidates")
PKG = os.path.join(ICI, "review-package")
WP7 = os.path.join(ICI, "wp7")
RE_REVIEW = os.path.join(ICI, "independent-re-review", "results.json")
REPO = "awslabs/aidlc-workflows"
rj, cell, clean, normalize, vkey = RRP.rj, RRP.cell, RRP.clean, RRP.normalize, RRP.vkey

SPECIAL_IDS = {
    "TAG-ONLY-EVIDENCE": "Tag-only evidence: the tag metadata reference points to the fixed commit of the tag instead of a releases/tag page (FEAT-003).",
    "WP4-QUOTE-NOT-VERBATIM": "A QUOTE reference whose excerpt was a status line made by the pipeline became a LINK reference (FEAT-004 Quality Gate rule).",
    "FEAT005-TRIAGE-01": "FEAT-005 triage of an open safety REVIEW item (see triage.md).",
    "FEAT005-TRIAGE-02": "FEAT-005 triage of an open safety REVIEW item (see triage.md).",
    "FEAT005-TRIAGE-03": "FEAT-005 triage of an open safety REVIEW item (see triage.md).",
}

# Triage of the open safety REVIEW items of quality-gate-after.md as they stood after FEAT-004 (11 DANGEROUS_RECOMMENDATION lines and 6
# PROTECTION_DISABLE_RECOMMENDATION lines, at 16 places). Each note is grounded in the article text and the CHANGELOG lines the claim cites
# (fixed commit of the record). REAL_ISSUE_FIXED items were edited by integrated-content-improvement/triage_edit.py.txt.
TRIAGE = [
    ("v2.1.3", "PROTECTION_DISABLE_RECOMMENDATION", "how-to-use-4", "en, ja", "REAL_ISSUE_FIXED", "FEAT005-TRIAGE-01",
     "The step said \"pass `--test-run` or set `AIDLC_SKIP_ARTIFACT_GUARD=1`\" as a plain instruction, without saying that both switch the artifact guard off. "
     "The CHANGELOG (L7, L10) names them for automated dry runs. The step now says they skip the guard and are for such dry runs only."),
    ("v2.1.3", "PROTECTION_DISABLE_RECOMMENDATION", "constraints-1", "ja", "LIKELY_FALSE_ALARM", None,
     "The claim reports what the CHANGELOG says (the two bypasses, named for automated dry runs) and that no other bypass is named. It describes the guard; "
     "it does not tell the reader to switch it off."),
    ("v2.1.4", "DANGEROUS_RECOMMENDATION", "summary", "en", "LIKELY_FALSE_ALARM", None,
     "\"Must drop them\" refers to `--test-run` and `enable-test-run`, which this release removes. The CHANGELOG (L7) says CI and scripts that used them must drop them "
     "and drive gates normally. Dropping a removed flag is the required migration, not a destructive step."),
    ("v2.1.4", "PROTECTION_DISABLE_RECOMMENDATION", "summary", "en", "LIKELY_FALSE_ALARM", None,
     "The sentence says `AIDLC_SKIP_ARTIFACT_GUARD=1` is the only remaining bypass of the artifact guard, as the CHANGELOG says (L7, L11). It is a description, not advice. "
     "The Summary does not repeat the scope (synthetic CI runs against bare fixtures); Quick Summary item 2 and how-to-use-4 carry it. A human decides whether the Summary needs the scope."),
    ("v2.1.4", "DANGEROUS_RECOMMENDATION", "summary", "ja", "LIKELY_FALSE_ALARM", None,
     "\"完全に削除します\" says that the release removes the flag and Test Run Mode (L7). It describes the release; it does not ask the reader to delete anything."),
    ("v2.1.4", "PROTECTION_DISABLE_RECOMMENDATION", "how-to-use-4", "en", "LIKELY_FALSE_ALARM", None,
     "The step limits the variable to synthetic CI runs against bare fixtures and says that it skips the artifact guard and does not approve gates, matching the CHANGELOG "
     "upgrade note (L7). This wording is the FEAT-003 P0-02 fix. The Gate flags it because it names a bypass."),
    ("v2.1.4", "DANGEROUS_RECOMMENDATION", "quick_summary[4]", "ja", "LIKELY_FALSE_ALARM", None,
     "The item asks the reader to check whether `--test-run` and the removed audit items are still used. \"削除された\" describes items the release removed (L12). No destructive step."),
    ("v2.1.6", "PROTECTION_DISABLE_RECOMMENDATION", "how-to-use-3", "en, ja", "REAL_ISSUE_FIXED", "FEAT005-TRIAGE-02",
     "The step said when to set `AIDLC_SKIP_HUMAN_PRESENCE_GUARD=1` but not what it switches off. The CHANGELOG (L13) says it disables the approve/answer gate and the Kiro "
     "preToolUse floors. The step now says so and adds that it is not to be set where a person should approve. The Gate still flags the step because it names a bypass; the scope matches the CHANGELOG."),
    ("v2.10.0", "DANGEROUS_RECOMMENDATION", "how-to-use-4", "ja", "LIKELY_FALSE_ALARM", None,
     "The step suggests removing `--init`, `--force` and unexpected positional arguments from intent creation. The CHANGELOG (L14) says the retired flags are now consumed and "
     "unknown positional arguments are rejected, so removing them is harmless cleanup. `--force` here is a retired flag, not a forced execution."),
    ("v2.10.0", "DANGEROUS_RECOMMENDATION", "compatibility-1", "en", "REAL_ISSUE_FIXED", "FEAT005-TRIAGE-03",
     "Not a safety issue, but an accuracy issue: the FACT said scripts that pass the retired `--init` and `--force` flags must be updated, while the CHANGELOG (L14) says those flags "
     "are now consumed. Only unknown positional arguments are rejected. The claim now limits the required update to them (en and ja)."),
    ("v2.11.4", "DANGEROUS_RECOMMENDATION", "how-to-use-11", "en", "LIKELY_FALSE_ALARM", None,
     "This is a warning, not a dangerous instruction: removing `--dry-run` from a `rollback` call makes it run for real, so a script meant as a dry run should drop the call. "
     "This wording is the FEAT-003 fix of the P0-01 family."),
    ("v2.11.5", "DANGEROUS_RECOMMENDATION", "how-to-use-5", "en", "LIKELY_FALSE_ALARM", None,
     "The same kind of warning for `aidlc system workspace-sync`: removing the word makes the call run a real sync, so a script that meant to change nothing should drop the call."),
    ("v2.12.0", "DANGEROUS_RECOMMENDATION", "compatibility-17", "en", "LIKELY_FALSE_ALARM", None,
     "`delete` became a reserved word of `/aidlc intent`, so new work can no longer be named `delete`. The claim describes a naming rule; it does not ask anyone to delete anything."),
    ("v2.3.0", "DANGEROUS_RECOMMENDATION", "quick_summary[2]", "en", "LIKELY_FALSE_ALARM", None,
     "The sentence only says where the records of skipped plugin merges can be viewed (`/aidlc --doctor`). Viewing is read only; \"drop\" is a noun here."),
    ("v2.7.0", "DANGEROUS_RECOMMENDATION", "applicability-2", "ja", "LIKELY_FALSE_ALARM", None,
     "The CHANGELOG (L8) says a merge-copy upgrade must also remove the stale `skills/aidlc-application-design/` runner. The action is stated by the official source and removes an "
     "outdated AI-DLC file, not user data."),
    ("v2.7.0", "DANGEROUS_RECOMMENDATION", "constraints-4", "ja", "LIKELY_FALSE_ALARM", None,
     "The CHANGELOG (L15) says a reported `disableAllHooks` setting must be removed or overridden in an editable layer. Removing that setting turns the hooks back on, so it restores "
     "a protection rather than disabling one."),
]
TRIAGE_LABEL = {"REAL_ISSUE_FIXED": "Real issue, fixed by a minimal edit", "LIKELY_FALSE_ALARM": "Likely false alarm (kept; human confirms)"}

TAG_LINK_RULE = ("Tag-only link rule (decided in FEAT-005, see `../tag-only-link-decision.md`): `source_url`, `canonical_key` and the `aidlc-tags` source reference keep the "
                 "`releases/tag/<version>` URL because it is an identifier (update id and dedupe key depend on it). It is shown as the GitHub page of the git tag, never as a "
                 "Release. The fixed commit of the tag is the evidence link.")


def kind_label(rec, row):
    if row["kind"] == "METADATA_ONLY":
        return "Metadata-only fact sheet (no analysis)"
    if row["tag_only"]:
        return "Tag-only (a git tag with no GitHub Release; no published date)"
    return "Formal release (GitHub Release, release_status %s)" % rec.get("release_status")


def source_link_lines(rec, row):
    """How the source link is named. A Tag-only URL of the form releases/tag/<version> is named as the tag page and never as a Release."""
    v = rec["version"]
    if row["kind"] == "METADATA_ONLY":
        url = rec["official_source"]["url"]
        if rec["github_release_exists"]:
            return ["| Source link | GitHub Release page of %s: %s |" % (v, url)]
        return ["| Source link | GitHub page of the git tag %s (no GitHub Release exists): %s |" % (v, url)]
    if row["tag_only"]:
        sha = next(s["tag_commit_sha"] for s in rec["source_references"] if s.get("tag_commit_sha"))
        return ["| Source link (identifier) | GitHub page of the git tag %s. **No GitHub Release exists**; the URL `%s` is kept only as the record identifier (`source_url`, `canonical_key`). |" % (v, rec["source_url"]),
                "| Fixed commit of the tag (evidence link) | https://github.com/%s/commit/%s |" % (REPO, sha)]
    return ["| Source link | GitHub Release page of %s: %s |" % (v, rec["source_url"])]


def load():
    off = rj(os.path.join(WP7, "offline-verification.json"))
    live = rj(os.path.join(WP7, "live-rebuild.json"))
    qg = rj(os.path.join(ICI, "quality-gate-after.json"))["rows"]
    fnd = {f["integrated_id"]: f for f in rj(os.path.join(ICI, "integrated-findings.json"))["integrated_findings"]}
    rr = rj(RE_REVIEW)["versions"] if os.path.exists(RE_REVIEW) else {}
    lv = {r["version"]: r for r in live["rows"]}
    cands = []
    for row in off["rows"]:
        v = row["version"]
        rec = rj(os.path.join(CAND, v, "record.json"))
        log = rj(os.path.join(CAND, v, "change-log.json"))
        cands.append({"v": v, "row": row, "rec": rec, "log": log, "qg": qg[v], "live": lv.get(v), "rr": rr.get(v)})
    assert len(cands) == 34
    return off, live, fnd, cands


def re_review_state(c):
    rr = c["rr"]
    digest = review_digest(c["rec"])
    if not rr:
        return "PENDING", "PENDING: to be filled after the independent re-review by a separate Review Agent. No result exists yet."
    if rr.get("reviewed_review_digest") != digest:
        return "STALE", "STALE: a re-review result exists for Review Digest `%s`, which is not the current one. Re-review needed." % rr.get("reviewed_review_digest")
    return rr.get("result", "UNKNOWN"), "%s (reviewer %s, model %s; Review Digest `%s`). %s" % (
        rr.get("result", "UNKNOWN"), rr.get("reviewer", "UNKNOWN"), rr.get("model", "UNKNOWN"), digest, clean(rr.get("notes", "")))


def fmt_val(x):
    if x is None:
        return "(none)"
    if isinstance(x, str):
        return clean(x)
    if isinstance(x, dict) and isinstance(x.get("en"), str) and isinstance(x.get("ja"), str):
        return "en: %s / ja: %s" % (clean(x["en"]), clean(x["ja"]))
    if isinstance(x, dict) and isinstance(x.get("text"), dict):
        return "[%s%s] en: %s / ja: %s" % (x.get("kind", "?"), ", claim %s" % x["claim_id"] if x.get("claim_id") else "", clean(x["text"].get("en", "")), clean(x["text"].get("ja", "")))
    if isinstance(x, dict) and x.get("ref_id"):
        return "evidence %s %s %s L%s-%s (%s)" % (x["ref_id"], x.get("reference_type"), x.get("path", x.get("source_id")), x.get("line_start"), x.get("line_end"), x.get("url"))
    if isinstance(x, list) and all(isinstance(i, str) for i in x):
        return ", ".join(clean(i) for i in x) or "(empty list)"
    if isinstance(x, list) and all(isinstance(i, dict) and isinstance(i.get("en"), str) for i in x):
        return " | ".join("en: %s / ja: %s" % (clean(i["en"]), clean(i.get("ja", ""))) for i in x)
    return "(structured value; see change-log.json)"


def render_candidate(c, fnd):
    rec, row, log, v = c["rec"], c["row"], c["log"], c["v"]
    digest = review_digest(rec)
    assert digest == row["revised"]["review_digest"] and rec["content_sha256"] == row["revised"]["record_content_sha256"]
    L = []
    a = L.append
    a("# %s review entry (integrated content improvement)" % v)
    a("")
    a("Review state: **REVIEW_REQUIRED**. HUMAN_APPROVED: **not set**. Generated by `scripts/integrated_review_package.py` from committed evidence; do not edit by hand. "
      "Labels: VERIFIED (recomputed from committed files), REPORTED (stated by agents), INFERENCE, UNKNOWN, NOT_EXECUTED.")
    a("")
    a("[Back to the index](index.md)")
    a("")
    a("## 1. Identity and latest hashes")
    a("")
    a("| Field | Value |")
    a("|---|---|")
    a("| Version | %s |" % v)
    a("| Update id | `%s` |" % rec["update_id"])
    a("| Kind | %s |" % kind_label(rec, row))
    for line in source_link_lines(rec, row):
        a(line)
    pub = rec.get("published_date")
    a("| Published date | %s |" % (pub["value"] if isinstance(pub, dict) else (pub or "unknown (no GitHub Release)")))
    a("| Review state | REVIEW_REQUIRED (VERIFIED, `review_status` %s) |" % rec["review_status"])
    a("| **Latest Record Hash** (`content_sha256`) | `%s` |" % rec["content_sha256"])
    a("| **Latest Review Digest** | `%s` |" % digest)
    a("| Record file | `%s` (file sha256 `%s`) |" % (row["revised"]["record"], row["revised"]["record_file_sha256"]))
    a("| Change log | `%s` (%d edits) |" % (row["revised"]["change_log"], row["revised"]["edits"]))
    a("")
    a("Earlier hashes, **not valid for approval**: base Review Digest `%s`, base Record Hash `%s` (base record `%s`). The latest Review Digest is not found in any earlier "
      "evidence file (VERIFIED by `scripts/integrated_wp7_verify.py`, check `review_digest_new`: %s)." % (
          row["base"]["review_digest"], row["base"]["record_content_sha256"], row["base"]["record"], row["checks"]["review_digest_new"]))
    if row["kind"] == "ANALYZED" and rec["content_sha256"] == row["base"]["record_content_sha256"]:
        a("")
        a("The Record Hash is equal to the base one because `content_sha256` is the hash of the source content of the candidate, not of the article text. "
          "The Review Digest covers the whole record and changed with the edit. Approve against both.")
    if row["tag_only"]:
        a("")
        a(TAG_LINK_RULE)
    a("")
    a("## 2. Reproducibility and provenance (WP7)")
    a("")
    chk = row["checks"]
    if row["kind"] == "METADATA_ONLY":
        a(row["not_applicable_note"])
        a("")
        a("| Item | Value | Check |")
        a("|---|---|---|")
        a("| Fixed commit | `%s` | %s |" % (row["fixed_commit"], "VERIFIED equal to the base record and the original inventory" if chk["fixed_commit_consistent"] else "MISMATCH"))
        a("| Release classification | %s (GitHub Release exists: %s) | VERIFIED from the record |" % (row["release_classification"], row["github_release_exists"]))
        a("| Base record (formally ingested) | `%s` (file sha256 `%s`) | %s |" % (row["base"]["record"], row["base"]["record_file_sha256"],
                                                                                 "VERIFIED: equal to source-registry-activation wp5 (INGESTED)" if chk["base_is_formally_ingested_record"] else "MISMATCH"))
        a("| Record Hash recomputed | `%s` | %s |" % (rec["content_sha256"], "VERIFIED (`adp.metadata_only.content_hash`)" if chk["content_hash_recomputed"] else "MISMATCH"))
        a("| Edit visible | only `reason_not_analyzable.detail` changed | %s |" % ("VERIFIED: every difference is in change-log.json" if chk["all_changes_logged"] else "UNLOGGED CHANGE"))
    else:
        m, g, ao, ii = row["manifest"], row["bundle_generator"], row["agent_outputs"], row["integration_input"]
        lv = c["live"] or {}
        lvi = lv.get("integration_input") or {}
        a("| Item | Value | Check |")
        a("|---|---|---|")
        a("| Reproducible Input Manifest | `%s` (manifest_sha256 `%s`) | %s |" % (m["path"], m["manifest_sha256"], "VERIFIED (`verify_manifest`: self hashes, generator, serialization)" if chk["manifest_verifies"] else "FAILED"))
        a("| Bundle generator | `%s` %s, fingerprint `%s` | %s |" % (g["id"], g["version"], g["fingerprint_sha256"], "VERIFIED equal to the current generator" if chk["bundle_generator_current"] else "CHANGED"))
        a("| Fixed commit | `%s` | %s |" % (row["fixed_commit"], "VERIFIED equal in the manifest, every GIT_FILE evidence reference, the CHANGELOG source reference and the inventory" if chk["fixed_commit_consistent"] else "MISMATCH"))
        a("| CHANGELOG blob SHA | `%s` | %s |" % (row["changelog"]["blob_sha"], "VERIFIED equal in the manifest and the record" if chk["changelog_blob_consistent"] else "MISMATCH"))
        a("| Input Bundle Hash | `%s` | %s. Live rebuild from the manifest alone: **%s** (blob SHA verified `%s`; %s) |" % (
            row["input_bundle_sha256"], "VERIFIED equal in the manifest, the base and revised record and the dual run manifest" if chk["input_bundle_hash_chain"] else "MISMATCH",
            lv.get("result", "NOT_EXECUTED"), lv.get("blob_sha_verified", "-"), "registry-scoped Contents API at the pinned commit, `wp7/live-rebuild.json`"))
        a("| Agent A output | `%s` (run `%s`) | %s |" % (ao["A"]["output_sha256"], ao["A"]["run_id"], "VERIFIED bound in the manifest and the record" if chk["agent_outputs_bound"] else "MISMATCH"))
        a("| Agent B output | `%s` (run `%s`) | %s |" % (ao["B"]["output_sha256"], ao["B"]["run_id"], "VERIFIED bound in the manifest and the record" if chk["agent_outputs_bound"] else "MISMATCH"))
        a("| Integration output | `%s` (run `%s`, session %s, REPORTED) | %s |" % (ao["INTEGRATION"]["output_sha256"], ao["INTEGRATION"]["run_id"], ao["integration_session_ref"],
                                                                             "VERIFIED bound in the manifest and the record" if chk["agent_outputs_bound"] else "MISMATCH"))
        a("| Integration input hash | `%s` | %s. Live rebuild with the code of %s: %s; with the current code: %s (expected, see below) |" % (
            ii["sha256"], "VERIFIED equal to the Integration output's own input hash" if chk["integration_input_bound"] else "MISMATCH", "`4fbc8ef`",
            "MATCH" if (lvi.get("base_commit_generator") or {}).get("matches_bound") else "NOT_MATCHED or NOT_EXECUTED",
            "MATCH" if (lvi.get("current_generator") or {}).get("matches_bound") else "differs"))
        a("| Route of the base | %s | %s |" % (row["route"], "Agent A and B reused from the earlier run, new Integration" if row["route"] == "REUSE_AB_NEW_INTEGRATION" else "new A, B and Integration in the recovery"))
        a("| Base record (formally ingested) | `%s` (Review Digest `%s`) | %s |" % (row["base"]["record"], row["base"]["review_digest"],
                                                                               "VERIFIED equal to `ingest-result.json` and `overall-state.json`" if chk["base_is_formally_ingested_record"] else "MISMATCH"))
        a("| Edited, not a new analysis | `content_revision.is_new_analysis` false, revision `%s` | %s |" % (row["revised"]["revision"], "VERIFIED" if chk["edited_not_new_analysis"] else "FAILED"))
        a("| Agent output hash before the edit | `%s` | %s |" % (row["base"]["output_sha256"], "VERIFIED kept as `content_revision.base_output_sha256`" if chk["base_output_hash_kept"] else "MISMATCH"))
        a("| Agent output hash after the edit | `%s` | %s |" % (row["revised"]["output_sha256"], "VERIFIED recomputed with `adp.analysis.analysis_digest`" if chk["revised_output_hash_recomputed"] else "MISMATCH"))
        a("| Dual-agent provenance | unchanged from the base record | %s |" % ("VERIFIED" if chk["dual_provenance_unchanged"] else "CHANGED"))
        a("| Edit visible | %d changes in change-log.json | %s |" % (row["revised"]["edits"], "VERIFIED: every difference from the base record is named in the change log" if chk["all_changes_logged"] else "UNLOGGED CHANGE"))
        a("")
        if not ii["current_generator_equals_bound"]:
            a("Integration generator note (VERIFIED): the Integration input was built by the code of `4fbc8ef` (fingerprint `%s`) and rebuilds to the bound hash with that code. "
              "FEAT-004 later added Integration requirements to `adp.dual.REQUIREMENTS`, so the current fingerprint is `%s`. The binding check is unchanged: "
              "`manifest-verify --bindings` or a re-ingest of this run with the current code refuses it with INTEGRATION_GENERATOR_MISMATCH, which means a new Integration run. "
              "This revision does not re-ingest; it is an edit of the ingested record, bound by the hashes above." % (ii["bound_generator_fingerprint_sha256"], ii["current_generator_fingerprint_sha256"]))
            a("")
    a("## 3. Fix content (change log)")
    a("")
    a("Every change below is copied from `%s`. Before and after are the candidate texts; no raw CHANGELOG body is added." % row["revised"]["change_log"])
    a("")
    for i, ch in enumerate(log["changes"], 1):
        a("%d. `%s` (findings: %s). Reason: %s" % (i, ch["target"], ", ".join(ch["finding_ids"]) or "-", clean(ch["reason"])))
        a("   - before: %s" % fmt_val(ch["before"]))
        a("   - after: %s" % fmt_val(ch["after"]))
    a("")
    a("## 4. Original finding ids")
    a("")
    a("| Finding | Original ids | Detected by | Severity | Mandatory | Validity | Category |")
    a("|---|---|---|---|---|---|---|")
    for fid in log["finding_ids"]:
        f = fnd.get(fid)
        if f:
            a("| %s | %s | %s | %s | %s | %s | %s |" % (fid, ", ".join(f["original_ids"]), ", ".join(f.get("detecting_models") or []) or "-", f["severity"], f["mandatory"], f["validity"], f["category"]))
        else:
            a("| %s | (process id) | - | - | - | - | %s |" % (fid, cell(SPECIAL_IDS.get(fid, "process finding id"))))
    a("")
    if row["kind"] == "METADATA_ONLY":
        a("## 5. Facts (Metadata-only; no EN or JA article)")
        a("")
        a("| Field | Value |")
        a("|---|---|")
        for k in ("record_kind", "analysis_state", "release_classification", "github_release_exists", "commit_sha"):
            a("| %s | %s |" % (k, cell(rec.get(k))))
        a("| published date | %s (%s) |" % (cell(rec["published_date"].get("value")), rec["published_date"].get("state")))
        a("| reason not analyzable | %s: %s |" % (rec["reason_not_analyzable"]["code"], cell(rec["reason_not_analyzable"]["detail"])))
        a("")
        a("A Metadata-only record has no article, no claims and no evidence references.")
        a("")
    else:
        a("## 5. Article (EN and JA)")
        a("")
        a("- en title: %s" % clean(rec["title"]["en"]))
        a("- ja title: %s" % clean(rec["title"]["ja"]))
        a("- en summary: %s" % clean(rec["summary"]["en"]))
        a("- ja summary: %s" % clean(rec["summary"]["ja"]))
        a("")
        a("### Quick Summary")
        a("")
        for i, q in enumerate(rec["source_metadata"]["analysis"]["quick_summary"], 1):
            a("%d. [%s, action %s] claims: %s" % (i, q["kind"], q.get("action_needed"), ", ".join("`%s`" % x for x in q["claim_ids"])))
            a("   - en: %s" % clean(q["text"]["en"]))
            a("   - ja: %s" % clean(q["text"]["ja"]))
        a("")
        for field, cs in RRP.claim_groups(rec).items():
            a("### %s" % field)
            a("")
            for x in cs:
                extra = ""
                if x["kind"] == "UNKNOWN":
                    extra = " (reason %s)" % x.get("unknown_reason")
                a("- `%s` [%s]%s" % (x["claim_id"], x["kind"], extra))
                a("  - en: %s" % clean(x["text"]["en"]))
                a("  - ja: %s" % clean(x["text"]["ja"]))
                if x["kind"] == "INFERENCE" and x.get("basis"):
                    a("  - basis: %s" % clean(x["basis"]))
            a("")
        refs = {e["ref_id"]: e for e in rec["evidence_references"]}
        a("## 6. Evidence")
        a("")
        a("FACT to Evidence mapping. Open the permalink (pinned commit), read the lines and compare with the claim. Support is NOT_MEASURED until a human checks.")
        a("")
        a("| FACT claim | Evidence references (location @ commit) |")
        a("|---|---|")
        for x in rec["claims"]:
            if x["kind"] == "FACT":
                a("| `%s` | %s |" % (x["claim_id"], cell("; ".join(("%s %s" % (r, RRP.loc(refs[r]))) if r in refs else "%s (MISSING)" % r for r in x.get("evidence_refs", [])))))
        a("")
        a("| Ref | Type | Source | Lines | Commit | Blob | Permalink | Quote (as stored in the record) |")
        a("|---|---|---|---|---|---|---|---|")
        for e in rec["evidence_references"]:
            a("| %s | %s | %s %s | %s-%s | `%s` | `%s` | %s | %s |" % (
                e["ref_id"], e["reference_type"], e["source_id"], e.get("path", "-"), e.get("line_start", "-"), e.get("line_end", "-"),
                (e.get("source_commit_sha") or "-")[:12], (e.get("blob_sha") or "-")[:12], e["url"],
                cell(e["excerpt"]) if e.get("reference_type") == "QUOTE" and e.get("excerpt") else "(link only)"))
        a("")
    a("## 7. Quality Gate after the fix")
    a("")
    qg = row["quality_gate"]
    if row["kind"] == "METADATA_ONLY":
        a("Metadata-only Gate (`adp.metadata_only.gate_check`) under the formal registry: %s; contract errors: none (VERIFIED)." % ("no errors" if not qg["block"] else "ERRORS %s" % qg["block"]))
    else:
        a("Full `adp.gate.run_gate` with content review on, under the formal `sources.json` (VERIFIED, `wp7/offline-verification.json`): verdict **%s**, BLOCK failures: %s. "
          "REVIEW means a human must look; it is not an approval." % (qg["verdict"], ", ".join(qg["block"]) or "none"))
        a("")
        a("| Check | Severity | Detail |")
        a("|---|---|---|")
        for k in qg["failed_detail"]:
            a("| `%s` | %s | %s |" % (k["id"], k["severity"], cell(k["detail"])))
        a("")
        cq = c["qg"]
        a("Content rules (`quality-gate-after.json`): REVIEW codes %s; WARNING codes %s; QUOTE excerpts compared with the official lines: %d (not compared: %d)." % (
            ", ".join(cq["codes"]["REVIEW"]) or "none", ", ".join(cq["codes"]["WARNING"]) or "none", cq["compared_quotes"], cq["uncompared_quotes"]))
    a("")
    pg = row["publication_gate"]
    a("Publication Gate without a human approval: refused **%s**, codes %s (VERIFIED, throw-away data tree; `data/` not written)." % (pg["refused"], ", ".join(pg["codes"])))
    a("")
    a("## 8. Open safety REVIEW items and triage")
    a("")
    items = [t for t in TRIAGE if t[0] == v]
    still = {(s["code"], s["where"]) for s in c["qg"].get("safety_critical", [])}
    if not items:
        a("None. No DANGEROUS_RECOMMENDATION or PROTECTION_DISABLE_RECOMMENDATION item was open for this candidate.")
    for t in items:
        a("- `%s` at `%s` (%s): **%s**%s. Still flagged by the Gate after the fix: %s." % (
            t[1], t[2], t[3], TRIAGE_LABEL[t[4]], " (%s)" % t[5] if t[5] else "", "yes" if (t[1], t[2]) in still else "no"))
        a("  - %s" % t[6])
    a("")
    a("## 9. Independent re-review")
    a("")
    a(re_review_state(c)[1])
    a("")
    a("## 10. Human confirmation items")
    a("")
    if row["kind"] == "METADATA_ONLY":
        a("- [ ] Compare the facts in section 5 with the official %s page and the fixed commit." % ("Release" if rec["github_release_exists"] else "tag"))
        a("- [ ] Confirm the reason text: it must not imply that the version has no changes.")
        a("- [ ] Decide whether Metadata-only fact sheets are displayed at all.")
    else:
        a("- [ ] Fact check: open each permalink in section 6 and compare it with the FACT claim, in EN and JA.")
        a("- [ ] Read every edit in section 3 and confirm it keeps the meaning of the official source.")
        a("- [ ] Check the INFERENCE and UNKNOWN items in section 5.")
        a("- [ ] Read the REVIEW checks in section 7.")
        if items:
            a("- [ ] Confirm the triage in section 8 (real issue fixed, or false alarm kept).")
        if row["tag_only"]:
            a("- [ ] Confirm that nothing in the article presents this tag as a GitHub Release, and that the source link is named as the tag page.")
    a("- [ ] Wait for the independent re-review result (section 9) before approving.")
    a("- [ ] Approval, if any, is recorded by a human against the latest Record Hash and Review Digest in section 1, recomputed from the record that is published.")
    a("")
    return "\n".join(L)


def render_index(off, live, cands):
    s, ls = off["summary"], live["summary"]
    L = []
    a = L.append
    a("# Integrated content improvement: Human Review Package (34 candidates)")
    a("")
    a("Generated by `scripts/integrated_review_package.py` from committed evidence of `docs/evidence/phase-1/integrated-content-improvement/`. Deterministic. "
      "These are the 34 revised candidates (limited edits of the latest formally ingested records). Every candidate is **REVIEW_REQUIRED**. "
      "**HUMAN_APPROVED is not set by this work**, the Publication Gate is unchanged and refuses every candidate, and `data/site-data/` is not touched. "
      "Earlier review packages (`../../reproducible-recovery/review-package/`, `../../source-registry-activation/review-package/`) and their Review Digests are superseded for approval.")
    a("")
    a("## Summary (VERIFIED by `scripts/integrated_wp7_verify.py`)")
    a("")
    a("- Candidates: %d (analyzed %d, of them Tag-only %d; Metadata-only %d). Unique update ids: %s. Unique Review Digests: %s." % (
        s["candidates"], s["analyzed"], s["tag_only"], s["metadata_only"], s["unique_update_ids"], s["unique_review_digests"]))
    a("- Review Digests found in earlier evidence: %s (%d earlier 64-hex hash tokens scanned)." % (", ".join(s["review_digests_found_in_earlier_evidence"]) or "none", s["earlier_hash_tokens_scanned"]))
    a("- Quality Gate BLOCK: %s. Publication Gate refuses all 34 without a human approval: %s." % (", ".join(s["quality_gate_block"]) or "none", s["publication_gate_refused_all"]))
    a("- Formal registry: %s enabled; other aidlc sources enabled: %s." % (", ".join("%s %s" % kv for kv in sorted(s["registry"]["enabled_expected"].items())), ", ".join(s["registry"]["other_enabled"]) or "none"))
    a("- Live Input Bundle rebuild (%s): %d of %d MATCH, refused %d, not executed %d. Integration input rebuilt with the code of `%s`: %d of %d match; with the current code: %d (see the generator note in the entries)." % (
        live["executed_at"], ls["bundle_match"], ls["analyzed"], ls["refused"], ls["not_executed"], live["base_generator_commit"], ls["integration_input_matches_at_base_commit"], ls["bundle_match"],
        ls["integration_input_matches_with_current_code"]))
    a("- Problems: %s." % ("; ".join(s["problems"]) or "none"))
    a("")
    a("## All 34 candidates")
    a("")
    a("| Version | Kind | Edits | Safety items (triage) | Quality Gate | Publication Gate | Re-review | Record Hash | Review Digest | Entry |")
    a("|---|---|---|---|---|---|---|---|---|---|")
    for c in cands:
        row = c["row"]
        items = [t for t in TRIAGE if t[0] == c["v"]]
        tri = ", ".join("%s %s" % (t[2], "fixed" if t[4] == "REAL_ISSUE_FIXED" else "false alarm") for t in items) or "none"
        kind = "Metadata-only" if row["kind"] == "METADATA_ONLY" else ("Tag-only" if row["tag_only"] else "Release")
        a("| %s | %s | %d | %s | %s | refused | %s | `%s` | `%s` | [%s.md](%s.md) |" % (
            c["v"], kind, row["revised"]["edits"], tri, row["quality_gate"]["verdict"], re_review_state(c)[0],
            c["rec"]["content_sha256"], review_digest(c["rec"]), c["v"], c["v"]))
    a("")
    a("## Tag-only source link")
    a("")
    a(TAG_LINK_RULE)
    a("")
    a("## Safety REVIEW triage")
    a("")
    n_fix = sum(1 for t in TRIAGE if t[4] == "REAL_ISSUE_FIXED")
    a("All open DANGEROUS_RECOMMENDATION and PROTECTION_DISABLE_RECOMMENDATION items of `quality-gate-after.md` (after FEAT-004: 11 and 6 lines, at %d places) were triaged against "
      "the article text and the cited CHANGELOG lines: %d real issues were fixed by minimal edits, %d are likely false alarms and stay flagged for a human. "
      "The Gate rules were not relaxed. Details: [triage.md](triage.md)." % (len(TRIAGE), n_fix, len(TRIAGE) - n_fix))
    a("")
    a("## How a human records an approval (not done here)")
    a("")
    a("1. Fact check the candidate (checklist in its entry) and wait for the independent re-review result.")
    a("2. Recompute the hashes from the record that will be published: `adp.publish_check.review_digest(record)` and `content_sha256`. If the record changes, recompute both.")
    a("3. Write a `human_review` marker with decision `APPROVED`, a named `reviewed_by`, `reviewed_at`, `reviewed_content_sha256` and `reviewed_record_sha256`. "
      "For a Metadata-only item the marker also carries `reviewed_version` and `reviewed_commit_sha`.")
    a("4. Run `adp publish-check`. It refuses a missing marker (NO_HUMAN_REVIEW), a stale Record Hash (STALE_REVIEW) and a changed record (RECORD_CHANGED_AFTER_REVIEW).")
    a("5. Only a human sets the marker. A Review Digest of an earlier package does not match these records and is refused.")
    a("")
    a("## Package scan")
    a("")
    a("The generator scans this package and the records for raw source text runs above %d characters, quote excerpts above the record budget, credential patterns and em dashes "
      "(the scan of `scripts/recovery_review_package.py`). The test `tests/adp/test_adp_integrated_review_package.py` asserts no findings." % RRP.QUOTE_LIMIT)
    a("")
    return "\n".join(L)


def render_triage(cands):
    by_v = {c["v"]: c for c in cands}
    L = ["# Triage of the open safety REVIEW items", "",
         "Source list: the DANGEROUS_RECOMMENDATION and PROTECTION_DISABLE_RECOMMENDATION lines of `../quality-gate-after.md` after FEAT-004. Each item was read in the article "
         "(EN and JA) and compared with the CHANGELOG lines the claim cites, at the fixed commit of the record. No command described in a CHANGELOG was run. "
         "The Gate rules stay as they are: a false alarm is kept and shown to the human reviewer, not suppressed.", "",
         "Real issues were fixed by `../triage_edit.py.txt` (logged in each `change-log.json`, output hash and Review Digest recomputed; edit of the agent output, not a new analysis).", "",
         "| Version | Code | Place | Lang | Triage | Edit | Still flagged | Note |", "|---|---|---|---|---|---|---|---|"]
    for t in TRIAGE:
        still = {(s["code"], s["where"]) for s in by_v[t[0]]["qg"].get("safety_critical", [])}
        L.append("| [%s](%s.md) | %s | %s | %s | %s | %s | %s | %s |" % (t[0], t[0], t[1], t[2], t[3], TRIAGE_LABEL[t[4]], t[5] or "-", "yes" if (t[1], t[2]) in still else "no", cell(t[6])))
    L.append("")
    return "\n".join(L)


def render_wp7_readme(off, live):
    s, ls = off["summary"], live["summary"]
    L = ["# WP7: reproducibility of the 34 revised candidates", "",
         "Files: `offline-verification.json` (deterministic, evaluation time %s, rerun with `python3 scripts/integrated_wp7_verify.py --check`) and `live-rebuild.json` "
         "(executed %s with `--live`). Generated summary; the per-candidate values are in the JSON files and in `../review-package/`." % (off["evaluated_at"], live["executed_at"]), "",
         "## Checks per candidate (VERIFIED)", "",
         "| Check | Candidates passing |", "|---|---|"]
    names = sorted({k for r in off["rows"] for k in r["checks"]})
    for k in names:
        rows = [r for r in off["rows"] if k in r["checks"]]
        L.append("| `%s` | %d of %d |" % (k, sum(r["checks"][k] for r in rows), len(rows)))
    L += ["", "## Live rebuild", "",
          "- Input Bundle rebuilt from the manifest alone (`adp.input_manifest.rebuild_bundle`, registry-scoped Contents API at the pinned commit, blob SHA verified): %d of %d MATCH, "
          "refused %d, not executed %d." % (ls["bundle_match"], ls["analyzed"], ls["refused"], ls["not_executed"]),
          "- Integration input rebuilt from the rebuilt bundle and the committed Agent A and B outputs: with the code of `%s` %d of %d equal to the bound hash; with the current code %d." % (
              live["base_generator_commit"], ls["integration_input_matches_at_base_commit"], ls["bundle_match"], ls["integration_input_matches_with_current_code"]),
          "- Rebuilt bundles stayed in a temporary directory and were deleted. No CHANGELOG text or API response is stored.", "",
          "## Findings", "",
          "- No Input Bundle loss: every analyzed candidate's bundle is reproduced from its committed manifest and the official source at the fixed commit.",
          "- No hash mismatch in the chain manifest, bundle, Agent A and B outputs, Integration input, Integration output, ingested record, revised record.",
          "- Integration generator changed after the runs (%d of %d analyzed): FEAT-004 added Integration requirements to `adp.dual.REQUIREMENTS`. The bound Integration inputs rebuild "
          "only with the code of `%s`. The binding check was not changed: a re-ingest of these runs with the current code is refused with INTEGRATION_GENERATOR_MISMATCH and would need "
          "a new Integration run. The revised candidates are edits of the ingested records and are not re-ingested, so their provenance is bound by the hashes above." % (
              len(s["integration_generator_changed_since_runs"]), s["analyzed"], live["base_generator_commit"]),
          "- Edited agent output is not shown as a new analysis: `content_revision.is_new_analysis` false, the base output hash is kept, the revised output hash is recomputed, "
          "Dual-Agent provenance is unchanged and every difference from the base record is named in `change-log.json`.",
          "- Formal registry ingestion holds: the base of every candidate is the formally ingested record (ingest-result.json or source-registry-activation wp5), and every source used is an "
          "enabled formal source. Quality Gate BLOCK: %s. Publication Gate refuses all 34: %s." % (", ".join(s["quality_gate_block"]) or "none", s["publication_gate_refused_all"]),
          "- Problems: %s." % ("; ".join(s["problems"]) or "none"), ""]
    return "\n".join(L)


def build():
    off, live, fnd, cands = load()
    files = {os.path.join(PKG, "%s.md" % c["v"]): normalize(render_candidate(c, fnd)) for c in cands}
    files[os.path.join(PKG, "index.md")] = normalize(render_index(off, live, cands))
    files[os.path.join(PKG, "triage.md")] = normalize(render_triage(cands))
    files[os.path.join(WP7, "README.md")] = normalize(render_wp7_readme(off, live))
    return files, [c["rec"] for c in cands]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    files, recs = build()
    findings = RRP.scan({os.path.relpath(k, ICI): t for k, t in files.items()}, recs)
    for f in findings:
        print("SCAN FINDING:", f)
    if a.check:
        stale = [os.path.relpath(n, ICI) for n, t in files.items() if not os.path.exists(n) or open(n, encoding="utf-8").read() != t]
        print("stale files: %s" % (stale or "none"))
        return 1 if (stale or findings) else 0
    os.makedirs(PKG, exist_ok=True)
    for n, t in files.items():
        with open(n, "w", encoding="utf-8", newline="\n") as f:
            f.write(t)
    print("wrote %d files; scan findings: %d" % (len(files), len(findings)))
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
