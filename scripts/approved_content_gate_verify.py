#!/usr/bin/env python3
"""Approved content registration WP3: Publication Gate verification of the registered data/ (read only for data/).

1. Runs adp.publish_check.check_published on the repository data/ (must be empty: PASSED).
2. Cross-checks data/ against approval-manifest.json: exactly the 34 approved items, approved_review_digest equal to the
   approved Review Digest, no other item that names the PR #16 approval.
3. Counts: unapproved, duplicates, STALE, record-store mismatches, Tag-only problems, record-level Quality Gate BLOCK, and the
   safety REVIEW findings (DANGEROUS_RECOMMENDATION, PROTECTION_DISABLE_RECOMMENDATION), compared with quality-gate-after.json.
4. Negative cases: each mutates a copy of data/ in a fresh temp directory (deleted afterwards) and must be refused with the
   expected code. The repository data/ is never written.
Output: docs/evidence/phase-1/approved-content-registration/publication-gate-results.json
Usage: python3 scripts/approved_content_gate_verify.py [--check]
"""
import argparse
import json
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))

from adp import metadata_only as MO  # noqa: E402
from adp import publish_check as PC  # noqa: E402
from adp import quality as Q  # noqa: E402
from adp.util import write_json  # noqa: E402

EVD = os.path.join(ROOT, "docs/evidence/phase-1/approved-content-registration")
OUT = os.path.join(EVD, "publication-gate-results.json")
REPO_DATA = DATA = os.path.join(ROOT, "data")
QG_AFTER = os.path.join(ROOT, "docs/evidence/phase-1/integrated-content-improvement/quality-gate-after.json")
SAFETY = ("DANGEROUS_RECOMMENDATION", "PROTECTION_DISABLE_RECOMMENDATION")


def rj(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


# ------------------------------------------------------------------------------------------------ a mutable copy of data/

class Tree:
    def __init__(self, root):
        self.root = root
        self.site = os.path.join(root, "site-data")

    def index(self):
        return rj(os.path.join(self.site, "index.json"))

    def save_index(self, idx):
        write_json(os.path.join(self.site, "index.json"), idx)

    def detail(self, uid):
        return rj(os.path.join(self.site, "updates", uid + ".json"))

    def save_detail(self, uid, d):
        write_json(os.path.join(self.site, "updates", uid + ".json"), d)

    def store_path(self, rec):
        return os.path.join(self.root, "updates", rec["update_id"], rec["content_sha256"][:8], "data.json")

    def pick(self, kind):
        """First update_id of a kind: ANALYZED, TAG_ONLY or METADATA_ONLY."""
        for it in self.index()["items"]:
            if kind == "METADATA_ONLY" and it.get("record_kind") == "METADATA_ONLY":
                return it["update_id"]
            if kind == "TAG_ONLY" and it.get("release_classification") == "TAG_ONLY" and it.get("record_kind") != "METADATA_ONLY":
                return it["update_id"]
            if kind == "ANALYZED" and it.get("record_kind") != "METADATA_ONLY" and not it.get("release_classification"):
                return it["update_id"]
        raise LookupError(kind)

    def edit_record(self, uid, fn, keep_store_path=True):
        """Apply fn to the analyzed record in the detail and in the record store (both, so only the intended rule fires)."""
        d = self.detail(uid)
        old_store = self.store_path(d["record"])
        fn(d["record"])
        self.save_detail(uid, d)
        new_store = old_store if keep_store_path else self.store_path(d["record"])
        if new_store != old_store:
            os.remove(old_store)
            os.makedirs(os.path.dirname(new_store), exist_ok=True)
        write_json(new_store, d["record"])

    def edit_marker(self, uid, fn):
        idx = self.index()
        for it in idx["items"]:
            if it["update_id"] == uid:
                fn(it["human_review"])
        self.save_index(idx)
        d = self.detail(uid)
        fn(d["human_review"])
        self.save_detail(uid, d)


def codes(root):
    # This past evidence records the Gate as it was under publication-contract/1. Contract 2 adds PHASE11_* codes for revisions that are not
    # pinned legacy revisions (an edited record is one); they are excluded here so the stored evidence stays reproducible and unchanged.
    return sorted({c for c, _ in PC.check_published(root, allow_any_dir=True) if not c.startswith("PHASE11_")})


# ------------------------------------------------------------------------------------------------ negative cases

def _summary_edit(r):
    r["summary"]["en"] = r["summary"]["en"] + " Edited after approval."


def _relink(t, uid):
    """Recompute the marker digests after an edit, as a writer who wants the edit to pass would do."""
    d = t.detail(uid)
    t.edit_marker(uid, lambda m: m.update(reviewed_record_sha256=PC.review_digest(d["record"]), reviewed_content_sha256=d["record"]["content_sha256"]))


def c_marker_removed(t):
    uid = t.pick("ANALYZED")
    idx = t.index()
    for it in idx["items"]:
        if it["update_id"] == uid:
            del it["human_review"]
    t.save_index(idx)


def c_approved_without_approval(t):
    t.edit_record(t.pick("ANALYZED"), lambda r: r.pop("approval"))


def c_body_changed(t):
    t.edit_record(t.pick("ANALYZED"), _summary_edit)


def c_body_changed_marker_relinked(t):
    uid = t.pick("ANALYZED")
    t.edit_record(uid, _summary_edit)
    _relink(t, uid)


def c_evidence_changed_relinked(t):
    uid = t.pick("ANALYZED")
    t.edit_record(uid, lambda r: r["evidence_references"][0].update(excerpt="changed after approval"))
    _relink(t, uid)


def c_record_hash_changed(t):
    uid = t.pick("ANALYZED")
    t.edit_record(uid, lambda r: r.update(content_sha256="0" * 64), keep_store_path=False)


def c_stale_review_digest(t):
    base = rj(os.path.join(ROOT, "docs/evidence/phase-1/integrated-content-improvement/wp7/offline-verification.json"))
    uid = t.pick("ANALYZED")
    ver = t.detail(uid)["record"]["version"]
    old = next(r["base"]["review_digest"] for r in base["rows"] if r["version"] == ver)
    t.edit_marker(uid, lambda m: m.update(approved_review_digest=old))


def c_record_store_mismatch(t):
    uid = t.pick("ANALYZED")
    d = t.detail(uid)
    p = t.store_path(d["record"])
    rec = rj(p)
    _summary_edit(rec)
    write_json(p, rec)


def c_unapproved_added(t):
    """A REVIEW_REQUIRED record (the approved one reverted, under a new id) added to the index and the details."""
    uid = t.pick("ANALYZED")
    d = t.detail(uid)
    rec = PC.approval_target(d["record"])
    rec["update_id"] = uid + "-unapproved"
    rec["version"] = rec["version"] + "-x"
    d["record"] = rec
    d.pop("human_review")
    t.save_detail(rec["update_id"], d)
    idx = t.index()
    it = dict(next(i for i in idx["items"] if i["update_id"] == uid))
    it.update(update_id=rec["update_id"], version=rec["version"], review_status="REVIEW_REQUIRED")
    it.pop("human_review")
    idx["items"].append(it)
    t.save_index(idx)


def c_approval_marker_mismatch(t):
    t.edit_marker(t.pick("ANALYZED"), lambda m: m.update(approval_ref="https://example.invalid/other-approval"))


def c_approved_with_publication(t):
    uid = t.pick("ANALYZED")
    t.edit_record(uid, lambda r: r.update(publication={"published_at": "2026-12-12T00:00:00Z", "deployment_ref": "invented"}))
    _relink(t, uid)


def c_mo_missing_approval(t):
    uid = t.pick("METADATA_ONLY")
    d = t.detail(uid)
    d["metadata_only_record"].pop("approval")
    t.save_detail(uid, d)


def c_mo_missing_approved_digest(t):
    t.edit_marker(t.pick("METADATA_ONLY"), lambda m: m.pop("approved_review_digest"))


def c_mo_commit_not_attested(t):
    t.edit_marker(t.pick("METADATA_ONLY"), lambda m: m.update(reviewed_commit_sha="0" * 40))


def c_mo_store_mismatch(t):
    uid = t.pick("METADATA_ONLY")
    mo = t.detail(uid)["metadata_only_record"]
    p = t.store_path(mo)
    rec = rj(p)
    rec["approval"]["approved_by"] = "someone-else"
    write_json(p, rec)


def c_synthetic(t):
    uid = t.pick("ANALYZED")
    t.edit_record(uid, lambda r: r.update(synthetic=True))
    _relink(t, uid)


def c_preview_index(t):
    idx = t.index()
    idx["preview_not_published"] = True
    t.save_index(idx)


def c_preview_detail(t):
    uid = t.pick("ANALYZED")
    d = t.detail(uid)
    d["labels"]["preview_not_published"] = True
    t.save_detail(uid, d)


def c_tag_only_reader_source(t):
    uid = t.pick("TAG_ONLY")
    idx = t.index()
    for it in idx["items"]:
        if it["update_id"] == uid:
            it.pop("reader_source")
    t.save_index(idx)


def c_duplicate(t):
    idx = t.index()
    idx["items"].append(dict(idx["items"][0]))
    t.save_index(idx)


def c_review_required_status(t):
    """An item reverted to REVIEW_REQUIRED keeps its marker: still refused (REVIEW_REQUIRED is never publishable)."""
    uid = t.pick("ANALYZED")
    t.edit_record(uid, lambda r: (r.update(review_status="REVIEW_REQUIRED"), r.pop("approval")))
    idx = t.index()
    for it in idx["items"]:
        if it["update_id"] == uid:
            it["review_status"] = "REVIEW_REQUIRED"
    t.save_index(idx)
    _relink(t, uid)


CASES = [
    ("marker removed from the index item", c_marker_removed, "NO_HUMAN_REVIEW"),
    ("APPROVED record without approval", c_approved_without_approval, "RECORD_SCHEMA"),
    ("article body changed after approval", c_body_changed, "RECORD_CHANGED_AFTER_REVIEW"),
    ("body changed and reviewed_record_sha256 recomputed", c_body_changed_marker_relinked, "APPROVAL_TARGET_MISMATCH"),
    ("evidence reference changed and reviewed_record_sha256 recomputed", c_evidence_changed_relinked, "APPROVAL_TARGET_MISMATCH"),
    ("Record Hash changed", c_record_hash_changed, "STALE_REVIEW"),
    ("stale approved Review Digest (earlier package)", c_stale_review_digest, "APPROVAL_TARGET_MISMATCH"),
    ("record store differs from site data", c_record_store_mismatch, "RECORD_STORE_MISMATCH"),
    ("unapproved record added", c_unapproved_added, "NO_HUMAN_REVIEW"),
    ("marker approval_ref differs from record.approval", c_approval_marker_mismatch, "APPROVAL_MARKER_MISMATCH"),
    ("APPROVED record with invented publication facts", c_approved_with_publication, "APPROVED_WITH_PUBLICATION"),
    ("Metadata-only without approval", c_mo_missing_approval, "MO_SCHEMA"),
    ("Metadata-only marker without approved_review_digest", c_mo_missing_approved_digest, "MO_APPROVAL_TARGET_MISMATCH"),
    ("Metadata-only marker names another commit", c_mo_commit_not_attested, "MO_COMMIT_NOT_ATTESTED"),
    ("Metadata-only record store differs", c_mo_store_mismatch, "RECORD_STORE_MISMATCH"),
    ("synthetic record", c_synthetic, "SYNTHETIC"),
    ("preview index", c_preview_index, "PREVIEW"),
    ("preview detail", c_preview_detail, "PREVIEW"),
    ("Tag-only reader_source removed", c_tag_only_reader_source, "TAG_ONLY_SOURCE_INVALID"),
    ("duplicate item", c_duplicate, "DUPLICATE_UPDATE_ID"),
    ("REVIEW_REQUIRED with a marker", c_review_required_status, "REVIEW_STATUS"),
]


def run_case(fn, data_dir=None):
    data_dir = data_dir or DATA
    tmp = tempfile.mkdtemp()
    try:
        root = os.path.join(tmp, "data")
        shutil.copytree(data_dir, root)
        fn(Tree(root))
        return codes(root)
    finally:
        shutil.rmtree(tmp)


# ------------------------------------------------------------------------------------------------ positive checks

def approval_set_problems(data_dir=None, manifest=None):
    """data/ against the approval manifest: exactly its items, bound by approved_review_digest, and no other PR #16 approval."""
    data_dir = data_dir or DATA
    man = manifest or rj(os.path.join(EVD, "approval-manifest.json"))
    ref = rj(os.path.join(EVD, "approval-comment.json"))["html_url"]
    want = {i["update_id"]: i for i in man["items"]}
    t = Tree(data_dir)
    probs = []
    seen = set()
    for it in t.index()["items"]:
        uid = it["update_id"]
        hr = it.get("human_review") or {}
        if hr.get("approval_ref") != ref:
            continue
        seen.add(uid)
        if uid not in want:
            probs.append(("NOT_IN_APPROVAL_SET", uid))
            continue
        d = t.detail(uid)
        rec = d.get("metadata_only_record") or d["record"]
        mod = MO if "metadata_only_record" in d else PC
        if mod.approved_review_digest(rec) != want[uid]["review_digest"] or hr.get("approved_review_digest") != want[uid]["review_digest"]:
            probs.append(("APPROVED_DIGEST_NOT_IN_MANIFEST", uid))
    for uid in sorted(set(want) - seen):
        probs.append(("APPROVED_ITEM_MISSING", uid))
    return probs


def safety_findings(rec):
    return sorted((f["code"], f["where"]) for f in Q.content_findings(rec, source_lines=None, include_conditions=False) if f["code"] in SAFETY)


def _vs_qa(per, qa):
    now = {(r["version"], c, w) for r in per for c, w in r["findings"]}
    was = {(v, f["code"], f["where"]) for v, r in qa.items() for f in r.get("findings", []) if f["code"] in SAFETY}
    return {"places_now": len(now), "places_in_quality_gate_after": len(was),
            "only_in_quality_gate_after": [list(x) for x in sorted(was - now)], "only_now": [list(x) for x in sorted(now - was)],
            "explanation": ("quality-gate-after.json predates the final-publication-readiness WP3 Summary edits of v2.1.4 (FEAT003-FPR-01) "
                            "and v2.1.6 (FEAT003-FPR-02), which are part of the approved records. The approved and registered text is "
                            "identical (findings_before_registration equals findings_now).")}


def build():
    errs = PC.check_published(DATA, allow_any_dir=os.path.realpath(DATA) != os.path.realpath(REPO_DATA))
    t = Tree(DATA)
    idx = t.index()
    reg = rj(os.path.join(EVD, "registration-results.json"))
    qa = rj(QG_AFTER)["rows"]
    safety_now, safety_before, per = 0, 0, []
    for it in idx["items"]:
        d = t.detail(it["update_id"])
        if "metadata_only_record" in d:
            continue
        rec = d["record"]
        now = safety_findings(rec)
        before = safety_findings(PC.approval_target(rec))
        listed = sorted((f["code"], f["where"]) for f in qa[rec["version"]]["findings"] if f["code"] in SAFETY)
        safety_now += len(now)
        safety_before += len(before)
        if now:
            per.append({"version": rec["version"], "findings": [list(x) for x in now], "equal_before_registration": now == before,
                        "in_quality_gate_after": all(x in listed for x in now)})
    statuses = sorted({i["review_status"] for i in idx["items"]})
    cases = []
    for name, fn, want in CASES:
        got = run_case(fn)
        cases.append({"case": name, "expected": want, "codes": got, "refused": want in got})
    gate_codes = sorted({c for c, _ in errs})
    return {
        "schema": "adp-publication-gate-results/v1",
        "publish_check": {"result": "PASSED" if not errs else "FAILED", "codes": gate_codes, "items": len(idx["items"])},
        "approval_set": {"problems": [list(p) for p in approval_set_problems()]},
        "counts": {
            "approved_pass": len(idx["items"]) if not errs else 0,
            "review_status": statuses,
            "unapproved": sum(1 for i in idx["items"] if not (i.get("human_review") or {}).get("decision") == "APPROVED"),
            "duplicates": len(idx["items"]) - len({i["update_id"] for i in idx["items"]}),
            "stale": sum(1 for c, _ in errs if c in ("STALE_REVIEW", "MO_STALE_REVIEW", "APPROVAL_TARGET_MISMATCH", "MO_APPROVAL_TARGET_MISMATCH")),
            "quality_gate_block": reg["summary"]["quality_gate_block"],
            "record_store_mismatch": sum(1 for c, _ in errs if c == "RECORD_STORE_MISMATCH"),
            "tag_only_problems": sum(1 for c, _ in errs if c.startswith("TAG_ONLY")),
            "record_store_files": sum(1 for b, _, fs in os.walk(os.path.join(DATA, "updates")) for f in fs if f == "data.json"),
        },
        "safety_review": {
            "note": ("Record-level safety findings (DANGEROUS_RECOMMENDATION, PROTECTION_DISABLE_RECOMMENDATION) of adp.quality, "
                     "offline. They stay as REVIEW warnings; nothing was relaxed. The 13 triaged items of wp3-safety-triage.md are "
                     "13 of the places listed here or in quality-gate-after.json."),
            "findings_now": safety_now, "findings_before_registration": safety_before, "per_record": per,
            "vs_quality_gate_after": _vs_qa(per, qa),
        },
        "negative_cases": {"total": len(cases), "refused": sum(c["refused"] for c in cases), "cases": cases,
                           "isolation": "each case ran on a copy of data/ in a fresh temp directory, deleted afterwards"},
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--data", default=REPO_DATA, help="data/ tree of the registered revision era to verify (default: the repository data/)")
    a = ap.parse_args()
    global DATA
    DATA = a.data
    doc = build()
    ok = (doc["publish_check"]["result"] == "PASSED" and not doc["approval_set"]["problems"]
          and doc["negative_cases"]["refused"] == doc["negative_cases"]["total"])
    if a.check:
        same = rj(OUT) == doc
        print("publication-gate-results.json up to date:", same, "| ok:", ok)
        return 0 if same and ok else 1
    write_json(OUT, doc)
    print(json.dumps({k: doc[k] for k in ("publish_check", "approval_set", "counts")}))
    print("safety", doc["safety_review"]["findings_now"], doc["safety_review"]["findings_before_registration"])
    for c in doc["negative_cases"]["cases"]:
        print("REFUSED" if c["refused"] else "NOT REFUSED", c["case"], c["codes"])
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
