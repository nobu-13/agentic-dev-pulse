#!/usr/bin/env python3
"""Approved content registration WP2: write the 34 human-approved candidates into data/ (one-off, deterministic).

This script does not decide approval. It refuses to run unless
  - approval-manifest.json is BOUND (34 records fixed at the approval target HEAD, scripts/approved_content_bind.py), and
  - approval-comment.json is CONFIRMED (the human approval comment on PR #16, scripts/approved_content_approval.py),
and then transcribes exactly the manifest items, all of them, with the approval values of that comment. It cannot select,
skip or add a record, and it has no input for a future record.

Per record the only changes are approval metadata (publication contract v2, docs/ops/publication-boundary.md):
  analyzed:       review_status REVIEW_REQUIRED -> APPROVED, + approval {approved_by, approved_at, approval_ref}
  Metadata-only:  the same, + content_sha256 recomputed (the Metadata-only publication hash covers review_status and approval)
No publication field is written: no merge or deployment has happened.

Writes:
  data/updates/<update_id>/<content_sha256[:8]>/data.json   the record (record store)
  data/site-data/index.json, data/site-data/updates/<id>.json   site data with the human_review marker on index item and detail
  docs/evidence/phase-1/approved-content-registration/registration-results.json   per-record proof (before/after digests)

Usage:
  python3 scripts/approved_content_register.py --now 2026-12-11T23:15:00Z   write data/ (the time is the registration time)
  python3 scripts/approved_content_register.py --check                       rebuild in a temp dir and compare byte for byte
"""
import argparse
import importlib.machinery
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))

from adp import metadata_only as MO  # noqa: E402
from adp import publish_check as PC  # noqa: E402
from adp import quality as Q  # noqa: E402
from adp import sitedata as SD  # noqa: E402
from adp.util import sha256_text, write_json  # noqa: E402

EVD = os.path.join(ROOT, "docs/evidence/phase-1/approved-content-registration")
MANIFEST = os.path.join(EVD, "approval-manifest.json")
COMMENT = os.path.join(EVD, "approval-comment.json")
DELTA = os.path.join(EVD, "pre-launch-delta.json")
RESULTS = os.path.join(EVD, "registration-results.json")
DATA = os.path.join(ROOT, "data")
ICI = "docs/evidence/phase-1/integrated-content-improvement"
APPROVAL_FIELDS = {"review_status", "approval"}
MO_APPROVAL_FIELDS = {"review_status", "approval", "content_sha256"}


def rj(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def git_show(head, path):
    """File at the approval target HEAD; in a shallow clone without it, the working tree file, which must then match the SHA-256
    pinned in the committed approval manifest (record_git_blob_sha256)."""
    if subprocess.run(["git", "cat-file", "-e", head + "^{commit}"], cwd=ROOT, capture_output=True).returncode != 0:
        text = open(os.path.join(ROOT, path), encoding="utf-8").read()
        pinned = {i["record_path"]: i["record_git_blob_sha256"] for i in rj(MANIFEST)["items"]}
        if sha256_text(text) != pinned.get(path):
            raise SystemExit("refusing: %s differs from the approved file pinned in the manifest" % path)
        return text
    return subprocess.run(["git", "show", "%s:%s" % (head, path)], cwd=ROOT, check=True, capture_output=True).stdout.decode("utf-8")


def gate_subset():
    path = os.path.join(ROOT, ICI, "revise_candidates.py.txt")
    loader = importlib.machinery.SourceFileLoader("revise_candidates", path)
    spec = importlib.util.spec_from_loader("revise_candidates", loader)
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod.gate_subset


def preconditions():
    man, com = rj(MANIFEST), rj(COMMENT)
    errs = []
    if man["summary"]["result"] != "BOUND" or man["problems"]:
        errs.append("approval manifest is not BOUND")
    if com["result"] != "CONFIRMED" or not all(com["checks"].values()):
        errs.append("approval comment is not CONFIRMED")
    if "Approved Review Target Commit: " + man["approval_target_head"] not in com["body"]:
        errs.append("approval comment does not name the manifest approval target head")
    if man["summary"]["total"] != 34 or len(man["items"]) != 34:
        errs.append("manifest does not hold 34 items")
    if errs:
        raise SystemExit("refusing to register: " + "; ".join(errs))
    return man, com


def approved_record(rec, kind, approval):
    out = json.loads(json.dumps(rec))
    out["review_status"] = "APPROVED"
    out["approval"] = dict(approval)
    if kind == "METADATA_ONLY":
        out["content_sha256"] = MO.content_hash(out)
    return out


def marker(rec2, kind, approval, approved_digest):
    m = {"decision": "APPROVED", "reviewed_by": approval["approved_by"], "reviewed_at": approval["approved_at"],
         "approval_ref": approval["approval_ref"], "reviewed_content_sha256": rec2["content_sha256"],
         "approved_review_digest": approved_digest}
    if kind == "METADATA_ONLY":
        m.update(reviewed_version=rec2["version"], reviewed_commit_sha=rec2["commit_sha"])
    else:
        m["reviewed_record_sha256"] = PC.review_digest(rec2)
    return m


def build(out_data, now):
    man, com = preconditions()
    head = man["approval_target_head"]
    f = com["derived_fields"]
    approval = {"approved_by": f["approved_by"], "approved_at": f["approved_at"], "approval_ref": f["approval_ref"]}
    if (f["reviewed_by"], f["reviewed_at"]) != (approval["approved_by"], approval["approved_at"]):
        raise SystemExit("refusing to register: reviewed and approved identity differ in the approval comment")
    verified_at = rj(DELTA)["checked_at"]  # live check of version, tag commit, Release and date of all 34 (WP4)
    gs = gate_subset()
    analyzed, mo_items, markers, rows = [], [], {}, []
    for it in man["items"]:
        text = git_show(head, it["record_path"])
        rec = json.loads(text)
        kind = it["kind"]
        rk = "METADATA_ONLY" if kind == "METADATA_ONLY" else "ANALYZED"
        rec2 = approved_record(rec, rk, approval)
        approved_digest = (MO if rk == "METADATA_ONLY" else PC).approved_review_digest(rec2)
        m = marker(rec2, rk, approval, approved_digest)
        allowed = MO_APPROVAL_FIELDS if rk == "METADATA_ONLY" else APPROVAL_FIELDS
        changed = sorted(k for k in set(rec) | set(rec2) if rec.get(k) != rec2.get(k))
        body_same = {k: v for k, v in rec.items() if k not in allowed} == {k: v for k, v in rec2.items() if k not in allowed}
        if rk == "METADATA_ONLY":
            qg = {"contract_errors": [list(e) for e in MO.validate_record(rec2)],
                  "title_findings": Q.metadata_only_title_findings({"en": rec2["version"], "ja": rec2["version"]}, rec2["version"], rec2["release_classification"])}
            block = bool(qg["contract_errors"] or qg["title_findings"])
        else:
            g = gs(rec2)
            fnd = Q.content_findings(rec2, source_lines=None, include_conditions=False)
            gblock = [c["id"] for c in g["checks"] if c["result"] == "FAILED" and c["severity"] == "BLOCK"]
            qg = {"gate_subset_verdict": g["verdict"], "gate_block": gblock, "content_verdict": Q.content_verdict(fnd)["verdict"],
                  "content_counts": Q.content_verdict(fnd)["counts"],
                  "safety_critical": sorted({x["code"] for x in fnd if x["safety_critical"]})}
            block = bool(gblock) or qg["content_counts"].get("BLOCK", 0) > 0
        row = {
            "version": it["version"], "kind": kind, "update_id": rec2["update_id"],
            "before": {"review_status": rec["review_status"], "record_hash": rec["content_sha256"], "review_digest": PC.review_digest(rec)},
            "after": {"review_status": rec2["review_status"], "record_hash": rec2["content_sha256"], "review_digest": PC.review_digest(rec2),
                      "approved_review_digest": approved_digest},
            "manifest": {"record_hash": it["record_hash"], "review_digest": it["review_digest"]},
            "proof": {
                "approved_digest_equals_manifest": approved_digest == it["review_digest"],
                "before_digest_equals_manifest": PC.review_digest(rec) == it["review_digest"] and rec["content_sha256"] == it["record_hash"],
                "changed_fields": changed,
                "changed_fields_limited_to_approval_metadata": set(changed) <= allowed,
                "body_invariant": body_same,
                "approved_evidence_invariant": text == open(os.path.join(ROOT, it["record_path"]), encoding="utf-8").read(),
                "record_hash_unchanged": rec2["content_sha256"] == rec["content_sha256"] if rk == "ANALYZED" else None,
                "no_publication_field": "publication" not in rec2,
            },
            "quality_gate_record_level": dict(qg, block=block),
            "store_path": "data/updates/%s/%s/data.json" % (rec2["update_id"], rec2["content_sha256"][:8]),
        }
        rows.append(row)
        markers[rec2["update_id"]] = m
        (mo_items if rk == "METADATA_ONLY" else analyzed).append(rec2)

    bad = [r["version"] for r in rows if not all(v for k, v in r["proof"].items() if k not in ("changed_fields", "record_hash_unchanged"))
           or r["proof"]["record_hash_unchanged"] is False or r["quality_gate_record_level"]["block"]]
    if bad:
        raise SystemExit("refusing to register, proof failed for: %s" % ", ".join(bad))

    if os.path.exists(out_data):
        raise SystemExit("refusing to overwrite existing %s" % out_data)
    site = os.path.join(out_data, "site-data")
    for r in analyzed + mo_items:
        p = os.path.join(out_data, "updates", r["update_id"], r["content_sha256"][:8], "data.json")
        os.makedirs(os.path.dirname(p), exist_ok=True)
        write_json(p, r)
    index = SD.export_site_data(analyzed, site, datetime.strptime(now, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc),
                                states=("APPROVED",), preview=False)
    for it in index["items"]:
        it["human_review"] = markers[it["update_id"]]
        dp = os.path.join(site, "updates", it["update_id"] + ".json")
        d = rj(dp)
        d["human_review"] = markers[it["update_id"]]
        write_json(dp, d)
    for r in mo_items:
        item = MO.site_item(r, verified_at)
        item["human_review"] = markers[r["update_id"]]
        index["items"].append(item)
        write_json(os.path.join(site, "updates", r["update_id"] + ".json"), MO.publication_detail(r, verified_at, markers[r["update_id"]]))
    index["items"].sort(key=lambda x: x["update_id"])
    index["published"] = True  # existing contract: "cleared for publication by the gate when on main", not "deployed"
    index["preview_not_published"] = False
    write_json(os.path.join(site, "index.json"), index)
    return {"schema": "adp-registration-results/v1", "registered_at": now, "approval": approval,
            "approval_target_head": man["approval_target_head"], "mo_last_verified_at": verified_at,
            "summary": {"registered": len(rows), "analyzed": len(analyzed), "metadata_only": len(mo_items),
                        "approved_digest_matches": sum(r["proof"]["approved_digest_equals_manifest"] for r in rows),
                        "body_invariant": sum(r["proof"]["body_invariant"] for r in rows),
                        "evidence_invariant": sum(r["proof"]["approved_evidence_invariant"] for r in rows),
                        "quality_gate_block": sum(r["quality_gate_record_level"]["block"] for r in rows),
                        "publication_fields_written": 0},
            "note": ("Transcription of the 34 manifest items with the approval of the PR #16 comment. No item was selected or skipped by "
                     "this script. Quality Gate here is the record-level subset (as quality-gate-after.json, without quote comparison "
                     "against the CHANGELOG)."),
            "rows": rows}


def tree_bytes(d):
    out = {}
    for base, _, files in os.walk(d):
        for fn in files:
            p = os.path.join(base, fn)
            with open(p, "rb") as f:
                out[os.path.relpath(p, d)] = f.read()
    return out


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--now", help="registration time (UTC, YYYY-MM-DDTHH:MM:SSZ)")
    g.add_argument("--check", action="store_true")
    ap.add_argument("--data", default=DATA, help="with --check: data/ tree of the registered revision era to compare (default: the repository data/)")
    a = ap.parse_args()
    if a.check:
        prev = rj(RESULTS)
        tmp = tempfile.mkdtemp()
        try:
            res = build(os.path.join(tmp, "data"), prev["registered_at"])
            same_data = tree_bytes(os.path.join(tmp, "data")) == tree_bytes(a.data)
            same_res = res == prev
        finally:
            shutil.rmtree(tmp)
        print("data/ equals a fresh registration:", same_data, "| registration-results.json equal:", same_res)
        return 0 if same_data and same_res else 1
    res = build(DATA, a.now)
    write_json(RESULTS, res)
    print(json.dumps(res["summary"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
