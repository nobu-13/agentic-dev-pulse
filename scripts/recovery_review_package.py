#!/usr/bin/env python3
"""Reproducible recovery WP10: the Human Review Package for the 34 candidates, built from the LATEST formally ingested records.

Inputs (all committed evidence, read only): batches/overall-state.json (27 analyzed records, ingested through the Reproducible Input
Manifest), source-registry-activation wp5 (7 Metadata-only records, reused unchanged) and wp6 (the OLD candidate hashes and record
locations used for the old-versus-new comparison). Deterministic: no model, no network, no clock. Nothing is approved and
HUMAN_APPROVED is never written. `data/site-data/` is not touched. Only text that is already in the records is copied: the claim
texts and the evidence quotes the records already carry within their budget. No raw source body is read.
Usage: python3 scripts/recovery_review_package.py [--out DIR] [--check]
"""
import argparse
import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))

from adp import coverage as COV  # noqa: E402
from adp.agentic import RECORD_QUOTE_BUDGET  # noqa: E402
from adp.publish_check import review_digest  # noqa: E402

REC = os.path.join(ROOT, "docs", "evidence", "phase-1", "reproducible-recovery")
ACT = os.path.join(ROOT, "docs", "evidence", "phase-1", "source-registry-activation")
DEFAULT_OUT = os.path.join(REC, "review-package")
OLD_PACKAGE = "docs/evidence/phase-1/source-registry-activation/review-package"
QUOTE_LIMIT = 200  # per-claim consecutive source characters (bundle quote_limit_chars default)
EM_DASH = "\u2014"
CRED_PATTERNS = [r"ghp_[A-Za-z0-9]{20,}", r"github_pat_[A-Za-z0-9_]{20,}", r"gh[ousr]_[A-Za-z0-9]{20,}", r"AKIA[0-9A-Z]{16}",
                 r"-----BEGIN [A-Z ]*PRIVATE KEY-----", r"(?i)bearer\s+[A-Za-z0-9._\-]{20,}", r"(?i)authorization:\s*\S+", r"access_token"]
ROUTE_NOTE = {
    "REUSE_AB_NEW_INTEGRATION": "Agent A and Agent B outputs of the earlier run were REUSED (their input is bound to the rebuilt Input Bundle and the validator accepts them). "
                                "The Integration output is NEW, written by an independent fresh sub-agent session.",
    "NEW_ANALYSIS": "A NEW analysis: Agent A, Agent B and Integration were all run again in separate fresh sub-agent sessions on a new bundle. "
                    "This analysis is new and is not the old one.",
    "METADATA_ONLY": "Metadata-only: no analysis exists or was run. The record is the facts-only record of the earlier registry activation, reused unchanged.",
}


def rj(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def sha_file(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def vkey(v):
    return tuple(int(x) for x in v[1:].split("."))


def rel(p):
    return os.path.relpath(p, ROOT).replace(os.sep, "/")


def cell(s):
    return str(s).replace(EM_DASH, "-").replace("|", "\\|").replace("\n", " ")


def clean(s):
    return str(s).replace(EM_DASH, "-")


def normalize(text):
    return "\n".join(l.rstrip() for l in text.split("\n")).rstrip("\n") + "\n"


def load_candidates():
    """All 34 candidates in version order: the latest ingested record, its route and the OLD candidate used for comparison."""
    overall = rj(os.path.join(REC, "batches", "overall-state.json"))
    wp5 = {v["version"]: v for v in rj(os.path.join(ACT, "wp5", "wp5-metadata-only.json"))["versions"]}
    wp6 = {h["version"]: h for h in rj(os.path.join(ACT, "wp6", "wp6-completeness.json"))["hashes"]}
    out = {}
    for s in overall["versions"]:
        ev = os.path.join(ROOT, s["evidence_dir"])
        out[s["version"]] = {"version": s["version"], "route": s["route"], "batch": s["batch"], "state": s,
                             "record_path": os.path.join(ev, "record.json"), "ingest": rj(os.path.join(ev, "ingest-result.json")),
                             "old": wp6[s["version"]]}
    for v, w in wp5.items():
        out[v] = {"version": v, "route": "METADATA_ONLY", "batch": "wp5 (source registry activation)", "state": None,
                  "record_path": os.path.join(ROOT, w["hashes"]["location"]), "ingest": None, "old": wp6[v], "wp5": w}
    assert len(out) == 34, len(out)
    return [out[v] for v in sorted(out, key=vkey)]


def display_class(rec, route):
    if route == "METADATA_ONLY":
        return "Metadata-only fact sheet (no analysis)"
    if rec.get("source_type") == "github_tag" and rec.get("release_status") == "unknown" and not rec.get("published_date"):
        return "Tag-only exact (a tag with no GitHub Release; no published date)"
    return "Formal release (GitHub Release, release_status %s)" % rec.get("release_status")


def is_tag_only(rec):
    return rec.get("source_type") == "github_tag" and rec.get("release_status") == "unknown" and not rec.get("published_date")


def loc(e):
    if e.get("path"):
        return "%s L%s-%s @ %s" % (e["path"], e.get("line_start"), e.get("line_end"), (e.get("source_commit_sha") or "-")[:12])
    return "%s (release metadata, no file location)" % e.get("source_id")


def claim_groups(rec):
    groups = {}
    for c in rec["claims"]:
        groups.setdefault(c["claim_id"].rsplit("-", 1)[0], []).append(c)
    return groups


def old_new_diff(c, rec):
    """Text lines describing how the old candidate differs from the new one (all VERIFIED from the committed files)."""
    old = c["old"]
    L = []
    new_hash = rec["content_sha256"]
    new_digest = review_digest(rec)
    if c["route"] == "METADATA_ONLY":
        same = sha_file(c["record_path"]) == old["record_file_sha256"]
        L.append("The record file is the same committed file as the old candidate (file sha256 %s). Differences: %s." % (
            "recomputed and equal" if same else "MISMATCH", "none" if same else "investigate"))
        L.append("Record Hash old and new: `%s` (equal: %s)." % (old["content_sha256"], old["content_sha256"] == new_hash))
        return L
    old_rec = rj(os.path.join(ROOT, old["location"]))
    if "claims" not in old_rec and isinstance(old_rec.get("record"), dict):
        old_rec = old_rec["record"]  # the old v2.12.0 candidate is stored as an adp-site-data/v1 wrapper
    oc, nc = {x["claim_id"]: x for x in old_rec["claims"]}, {x["claim_id"]: x for x in rec["claims"]}
    kinds = lambda cs: ", ".join("%s %d" % (k, n) for k, n in sorted(((k, sum(1 for x in cs.values() if x["kind"] == k)) for k in {x["kind"] for x in cs.values()})))
    same_en = sum(1 for k in nc if k in oc and oc[k]["text"]["en"] == nc[k]["text"]["en"])
    L.append(route_diff_line(c["route"]))
    L.append("")
    L.append("| Field | OLD candidate (source registry activation) | NEW candidate (this recovery) |")
    L.append("|---|---|---|")
    L.append("| Record Hash (content_sha256) | `%s` | `%s` |" % (old["content_sha256"], new_hash))
    L.append("| Review Digest | `%s` | `%s` |" % (old["review_digest"], new_digest))
    L.append("| Claims | %d (%s) | %d (%s) |" % (len(oc), kinds(oc), len(nc), kinds(nc)))
    L.append("| Claim ids present in both with identical en text | %d | %d |" % (same_en, same_en))
    L.append("")
    L.append("Article summary (en) identical to the old one: %s." % ("yes" if old_rec["summary"]["en"] == rec["summary"]["en"] else "no"))
    L.append("")
    L.append("Record Hash equal to the old one: **%s**. Review Digest equal to the old one: **%s**. The old candidate was never formally re-ingested "
             "(REINGEST_BLOCKED), so its hashes are ORIGINAL candidate hashes and are not approval targets. No old approval hash is reused."
             % ("yes" if old["content_sha256"] == new_hash else "no", "yes" if old["review_digest"] == new_digest else "no"))
    if old["content_sha256"] == new_hash:
        L.append("")
        L.append("Why the Record Hash can be equal while the claims differ (VERIFIED: it equals `content_sha256` of the record's source reference; see `src/adp/agentic.py`): `content_sha256` is the content hash of the "
                 "candidate source content that the plan carries (it is also the `content_sha256` of the record's source reference), not a hash over the claims. "
                 "The Review Digest (`adp.publish_check.review_digest`) is the hash over the whole canonical record and changes with any claim. "
                 "Approve against the Review Digest as well as the Record Hash.")
    return L


def route_diff_line(route):
    if route == "NEW_ANALYSIS":
        return ("**Route NEW_ANALYSIS:** the analysis is new and is not the old one. Agent A, Agent B and Integration were all run again; the old "
                "candidate's claims were not reused.")
    return ("**Route REUSE_AB_NEW_INTEGRATION:** Agent A and Agent B were reused from the old candidate; the Integration is new (the integration input "
            "changed because the semantic checklist changed after the old run, so the old Integration output cannot be bound).")


def render_candidate(c):
    rec = rj(c["record_path"])
    v, route = c["version"], c["route"]
    digest = review_digest(rec)
    L = []
    a = L.append
    a("# %s review entry (recovery package)" % v)
    a("")
    a("Review state: **REVIEW_REQUIRED**. HUMAN_APPROVED: **not set** (nothing is approved by this work). This file is generated by `scripts/recovery_review_package.py` "
      "from committed evidence; do not edit by hand. Labels: VERIFIED (computed from the committed files), REPORTED (stated by agents), INFERENCE, UNKNOWN.")
    a("")
    a("[Back to the index](index.md)")
    a("")
    a("## 1. Identity, route and hashes")
    a("")
    a("| Field | Value |")
    a("|---|---|")
    a("| Version | %s |" % v)
    a("| Update id | `%s` |" % rec["update_id"])
    a("| Route | **%s** |" % route)
    a("| Display class | %s |" % display_class(rec, route))
    a("| Batch | %s |" % c["batch"])
    pub = rec.get("published_date")
    a("| Published date | %s |" % (pub["value"] if isinstance(pub, dict) else (pub or "unknown (no GitHub Release)")))
    a("| Review state | REVIEW_REQUIRED (VERIFIED, record `review_status` %s) |" % rec.get("review_status"))
    a("| **Latest Record Hash** (`content_sha256`) | `%s` |" % rec["content_sha256"])
    a("| **Latest Review Digest** | `%s` |" % digest)
    a("| Record file | [%s](%s) (file sha256 `%s`) |" % (rel(c["record_path"]), os.path.relpath(c["record_path"], DEFAULT_OUT).replace(os.sep, "/"), sha_file(c["record_path"])))
    if c["state"]:
        s = c["state"]
        mp = os.path.join(ROOT, s["manifest_path"])
        a("| Input manifest | [%s](%s) (file sha256 `%s`) |" % (s["manifest_path"], os.path.relpath(mp, DEFAULT_OUT).replace(os.sep, "/"), sha_file(mp)))
        a("| Input bundle sha256 (record) | `%s` |" % rec["source_metadata"]["analysis"]["input_sha256"])
        a("| Evidence directory | `%s` |" % s["evidence_dir"])
        a("| Dual run id | `%s` |" % rec["source_metadata"]["dual_analysis"]["dual_run_id"])
        a("| Integration session ref | `%s` (REPORTED; a fresh sub-agent session on the same machine, not a Kiro Web session) |" % s["integration_session_ref"])
        a("| Models | A, B, Integration: UNKNOWN (not reported by the platform) |")
        if route == "REUSE_AB_NEW_INTEGRATION":
            pp = os.path.join(ROOT, s["evidence_dir"], "reuse-provenance.json")
            pv = rj(pp)
            a("| **Reuse provenance** | [%s](%s) (file sha256 `%s`). Agent A and Agent B were **not run in this recovery**: their outputs come from the earlier dual run `%s` "
              "(session labels `%s` and `%s`), listed in [ab-outputs-index.json](../batches/ab-outputs-index.json). The run ids and session labels in `record.json` and "
              "`dual-run-manifest.json` are those of that earlier run, and their `registered_at` is the reuse registration time. The process attestation covers only the new "
              "Integration run. |" % (rel(pp), os.path.relpath(pp, DEFAULT_OUT).replace(os.sep, "/"), sha_file(pp), pv["original_dual_run"]["dual_run_id"],
                                      pv["reused"]["A"]["original_session_ref"], pv["reused"]["B"]["original_session_ref"]))
    else:
        a("| Input manifest | none (Metadata-only record; no analysis input) |")
    a("")
    a("Hash note (VERIFIED): the Record Hash is `content_sha256`; the Review Digest is `adp.publish_check.review_digest` over the whole record. "
      "Both are recomputed from the committed record file when this package is generated.")
    a("")
    a("## 2. What changed compared with the old candidate")
    a("")
    a("Route note: %s" % ROUTE_NOTE[route])
    a("")
    for line in old_new_diff(c, rec):
        a(line)
    a("")
    if route == "METADATA_ONLY":
        a("## 3. Facts (Metadata-only)")
        a("")
        a("| Field | Value |")
        a("|---|---|")
        for k in ("record_kind", "analysis_state", "release_classification", "github_release_exists", "commit_sha"):
            a("| %s | %s |" % (k, cell(rec.get(k))))
        a("| official source | %s %s |" % (rec["official_source"]["source_id"], cell(rec["official_source"]["url"])))
        a("| published date | %s (%s) |" % (cell(rec["published_date"].get("value")), rec["published_date"].get("state")))
        a("| reason not analyzable | %s: %s |" % (rec["reason_not_analyzable"]["code"], cell(rec["reason_not_analyzable"]["detail"])))
        a("")
        a("## 4. Articles, FACT-to-Evidence mapping, INFERENCE and UNKNOWN")
        a("")
        a("None. A Metadata-only record has no ja or en article, no claims and no evidence references. There is nothing to fact-check beyond the facts above "
          "(compare them with the official release page).")
        a("")
        a("## 5. Quality Gate result")
        a("")
        a("Metadata-only Gate: no contract or gate errors (VERIFIED, `%s/wp5/wp5-metadata-only.json`). The Review Digest is computed over the record file here; the "
          "approval marker for a Metadata-only item carries `reviewed_content_sha256` (the Record Hash), `reviewed_version` and `reviewed_commit_sha`." % rel(ACT))
        a("The Publication Gate refuses it without a human approval: %s (VERIFIED)." % ", ".join(c["wp5"]["publication_without_human_review"]))
        a("")
        return "\n".join(L)
    a("## 3. Title and summary")
    a("")
    a("- ja title: %s" % clean(rec["title"]["ja"]))
    a("- en title: %s" % clean(rec["title"]["en"]))
    a("- ja summary: %s" % clean(rec["summary"]["ja"]))
    a("- en summary: %s" % clean(rec["summary"]["en"]))
    a("")
    a("## 4. Quick Summary (ja and en)")
    a("")
    for i, q in enumerate(rec["source_metadata"]["analysis"]["quick_summary"], 1):
        a("%d. [%s, action %s] claims: %s" % (i, q["kind"], q.get("action_needed"), ", ".join("`%s`" % x for x in q["claim_ids"])))
        a("   - ja: %s" % clean(q["text"]["ja"]))
        a("   - en: %s" % clean(q["text"]["en"]))
    a("")
    a("## 5. Article by section (ja and en), every claim")
    a("")
    for field, cs in claim_groups(rec).items():
        a("### %s" % field)
        a("")
        for x in cs:
            a("- `%s` [%s]" % (x["claim_id"], x["kind"]))
            a("  - ja: %s" % clean(x["text"]["ja"]))
            a("  - en: %s" % clean(x["text"]["en"]))
        a("")
    refs = {e["ref_id"]: e for e in rec["evidence_references"]}
    a("## 6. FACT to Evidence mapping")
    a("")
    a("Reference ids `rN` are line-range links without a quote; `eN` carry the short quote the record already stores. Open the permalink (pinned commit), read the lines and "
      "compare with the claim. Whether a reference supports its claim is NOT_MEASURED until a human checks. The live check that every reference still matches the pinned "
      "commit and blob (`verify-refs`) is in `wp7/README.md` (27 of 27 MATCH, VERIFIED there).")
    a("")
    a("| FACT claim | Scope | Evidence references (location @ commit) |")
    a("|---|---|---|")
    for x in rec["claims"]:
        if x["kind"] != "FACT":
            continue
        locs = []
        for r in x.get("evidence_refs", []):
            e = refs.get(r)
            locs.append(("%s %s" % (r, loc(e))) if e else "%s (MISSING)" % r)
        a("| `%s` | %s | %s |" % (x["claim_id"], x.get("scope", "-"), cell("; ".join(locs))))
    a("")
    a("### Evidence references (pinned permalinks)")
    a("")
    a("| Ref | Type | Source | Lines | Commit | Blob | Permalink | Quote (as stored in the record) |")
    a("|---|---|---|---|---|---|---|---|")
    for e in rec["evidence_references"]:
        a("| %s | %s | %s %s | %s-%s | `%s` | `%s` | %s | %s |" % (
            e["ref_id"], e["reference_type"], e["source_id"], e.get("path", "-"), e.get("line_start", "-"), e.get("line_end", "-"),
            (e.get("source_commit_sha") or "-")[:12], (e.get("blob_sha") or "-")[:12], e["url"],
            cell(e["excerpt"]) if e.get("reference_type") == "QUOTE" and e.get("excerpt") else "(link only)"))
    a("")
    inf = [x for x in rec["claims"] if x["kind"] == "INFERENCE"]
    unk = [x for x in rec["claims"] if x["kind"] == "UNKNOWN"]
    a("## 7. INFERENCE items")
    a("")
    if not inf:
        a("(none)")
    for x in inf:
        a("- `%s` (INFERENCE, a human judges it)" % x["claim_id"])
        a("  - ja: %s" % clean(x["text"]["ja"]))
        a("  - en: %s" % clean(x["text"]["en"]))
    a("")
    a("## 8. UNKNOWN items")
    a("")
    if not unk:
        a("(none)")
    for x in unk:
        a("- `%s` (UNKNOWN, reason %s; checked sources: %s)" % (x["claim_id"], x.get("unknown_reason"), ", ".join(x.get("checked_sources", [])) or "-"))
        a("  - ja: %s" % clean(x["text"]["ja"]))
        a("  - en: %s" % clean(x["text"]["en"]))
    a("")
    g = c["ingest"]["gate"]
    a("## 9. Quality Gate result")
    a("")
    failed = [k for k in g["checks"] if k["result"] != "PASSED"]
    a("Verdict: **%s** (gate version `%s`; VERIFIED from `ingest-result.json`). A REVIEW verdict means a human must look; it is not an approval. "
      "Passed checks: %d. BLOCK failures: %d." % (g["verdict"], g["gate_version"], len(g["checks"]) - len(failed), sum(1 for k in failed if k["severity"] == "BLOCK")))
    a("")
    a("| Check | Severity | Result | Detail |")
    a("|---|---|---|---|")
    for k in failed:
        a("| `%s` | %s | %s | %s |" % (k["id"], k["severity"], k["result"], cell(k["detail"][:300])))
    a("")
    a("Dual-agent ingest (VERIFIED): input manifest required %s; bindings problems %d; manifest problems %d." % (
        c["ingest"]["dual"]["input_manifest_required"], len(c["ingest"]["binding_problems"]), len(c["ingest"]["manifest_problems"])))
    a("")
    a("## 10. Reviewer checklist")
    a("")
    a("- [ ] Fact check: open each permalink in section 6 and compare it with the FACT claim (ja and en).")
    a("- [ ] Check the INFERENCE and UNKNOWN items (sections 7 and 8).")
    a("- [ ] Read the REVIEW checks in section 9.")
    a("- [ ] Approval, if any, is recorded by a human for the hashes in section 1 (see the index).")
    a("")
    return "\n".join(L)


def render_index(cands, recs):
    cnt = {}
    for c in cands:
        cnt[c["route"]] = cnt.get(c["route"], 0) + 1
    L = []
    a = L.append
    a("# Reproducible Recovery: Human Review Package (34 candidates)")
    a("")
    a("Generated by `scripts/recovery_review_package.py` from committed evidence for the LATEST formally ingested candidates only. Deterministic: no model, no network, no clock. "
      "Every candidate is **REVIEW_REQUIRED**. **HUMAN_APPROVED is not set by this work** and the Publication Gate stays strict. `data/site-data/` is not touched. "
      "No raw source body and no credentials are in this package.")
    a("")
    a("Labels: VERIFIED (computed from committed files), REPORTED (stated by agents), INFERENCE, UNKNOWN, NOT_EXECUTED. These are draft candidates for a human fact check, not published content.")
    a("")
    a("## Counts per route")
    a("")
    a("| Route | Candidates | Meaning |")
    a("|---|---|---|")
    for r in ("REUSE_AB_NEW_INTEGRATION", "NEW_ANALYSIS", "METADATA_ONLY"):
        a("| %s | %d | %s |" % (r, cnt.get(r, 0), ROUTE_NOTE[r]))
    a("| **Total** | **%d** | |" % len(cands))
    a("")
    a("## All 34 candidates")
    a("")
    a("| Version | Route | Display class | Gate | Review state | Record Hash | Review Digest | Entry |")
    a("|---|---|---|---|---|---|---|---|")
    for c, rec in zip(cands, recs):
        gate = c["ingest"]["gate_verdict"] if c["ingest"] else "Metadata-only gate (no errors)"
        a("| %s | %s | %s | %s | REVIEW_REQUIRED | `%s` | `%s` | [%s.md](%s.md) |" % (
            c["version"], c["route"], display_class(rec, c["route"]).split(" (")[0], gate, rec["content_sha256"], review_digest(rec), c["version"], c["version"]))
    a("")
    a("The same hashes are in `../batches/overall-state.json` (27 analyzed) and `../wp7/wp7-finalization.json` (34).")
    a("")
    a("## How a human records an approval (not done here)")
    a("")
    a("1. Fact check the candidate (checklist in its entry). Decide whether it may be published.")
    a("2. Compute the hashes from the candidate that will actually be published, not from this package: `adp.publish_check.review_digest(record)` for the Review Digest, "
      "and read `content_sha256` from the same record. If the record changes afterwards, recompute both.")
    a("3. Write an `human_review` marker with decision `APPROVED`, a named `reviewed_by`, `reviewed_at`, `reviewed_content_sha256` (the Record Hash) and "
      "`reviewed_record_sha256` (the Review Digest) in both the index item and the detail. For a Metadata-only item the marker also carries `reviewed_version` and `reviewed_commit_sha`.")
    a("4. Run `adp publish-check`. It refuses a missing marker (NO_HUMAN_REVIEW), a stale Record Hash (STALE_REVIEW) and a changed record (RECORD_CHANGED_AFTER_REVIEW).")
    a("5. Only a human sets the marker. **This work sets none, and no HUMAN_APPROVED value exists anywhere in the 34 candidates.** The marker proves binding to a hash, not who wrote it; "
      "identity is a human process.")
    a("")
    a("## Human items still open")
    a("")
    a("- **Source enablement approver.** `aidlc-git-files`, `aidlc-release-meta` and `aidlc-tags` are enabled with a ROLE label as verifier and enabler. A named human approver is NOT confirmed (open).")
    a("- **Fact check** of all 34 candidates (27 analyzed articles in ja and en, 7 Metadata-only fact sheets) is open. No claim is human-verified.")
    a("- Decide whether Tag-only entries and Metadata-only fact sheets are displayed at all.")
    a("- Publication approval for every candidate (none exists).")
    a("")
    a("## Package scan")
    a("")
    a("The generator scans this package for: raw source text runs above the per-claim limit (%d characters, measured claim against its quote excerpts), quote excerpts above "
      "the record budget (%d characters per record), credential patterns and em dashes. The result is printed by the script and asserted by `tests/adp/test_adp_recovery_review_package.py` "
      "(no findings in the committed package)." % (QUOTE_LIMIT, RECORD_QUOTE_BUDGET))
    a("")
    return "\n".join(L)


def scan(files, recs=None):
    """Findings (list of strings) over generated text and, if given, the records the package was built from."""
    out = []
    for name, text in sorted(files.items()):
        if EM_DASH in text:
            out.append("%s: em dash" % name)
        for p in CRED_PATTERNS:
            if re.search(p, text):
                out.append("%s: credential pattern %s" % (name, p))
    for rec in recs or []:
        refs = {e["ref_id"]: e for e in rec.get("evidence_references", [])}
        total = 0
        for e in refs.values():
            q = e.get("excerpt") or ""
            total += len(q) if e.get("reference_type") == "QUOTE" else 0
            if len(q) > QUOTE_LIMIT:
                out.append("%s %s: quote of %d chars over %d" % (rec["version"], e["ref_id"], len(q), QUOTE_LIMIT))
        if total > RECORD_QUOTE_BUDGET:
            out.append("%s: quotes total %d over record budget %d" % (rec["version"], total, RECORD_QUOTE_BUDGET))
        for x in rec.get("claims", []):
            if x["kind"] != "FACT":
                continue
            src = " ".join((refs.get(r) or {}).get("excerpt") or "" for r in x.get("evidence_refs", []))
            for lang in ("en", "ja"):
                n = COV.longest_verbatim_run(x["text"][lang], src)
                if n > QUOTE_LIMIT:
                    out.append("%s %s %s: verbatim run %d over %d" % (rec["version"], x["claim_id"], lang, n, QUOTE_LIMIT))
    return out


def build():
    cands = load_candidates()
    recs = [rj(c["record_path"]) for c in cands]
    files = {"%s.md" % c["version"]: normalize(render_candidate(c)) for c in cands}
    files["index.md"] = normalize(render_index(cands, recs))
    return files, recs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=DEFAULT_OUT)
    ap.add_argument("--check", action="store_true", help="fail if the files in --out differ from a fresh build")
    a = ap.parse_args()
    files, recs = build()
    findings = scan(files, recs)
    for f in findings:
        print("SCAN FINDING:", f)
    if a.check:
        stale = [n for n, t in files.items() if not os.path.exists(os.path.join(a.out, n)) or open(os.path.join(a.out, n), encoding="utf-8").read() != t]
        print("stale files: %s" % (stale or "none"))
        return 1 if (stale or findings) else 0
    os.makedirs(a.out, exist_ok=True)
    for n, t in files.items():
        with open(os.path.join(a.out, n), "w", encoding="utf-8", newline="\n") as f:
            f.write(t)
    print("wrote %d files to %s; scan findings: %d" % (len(files), a.out, len(findings)))
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
