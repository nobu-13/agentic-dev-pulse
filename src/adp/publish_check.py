"""Publication check. Decides publishability by positive evidence, never by the absence of a preview flag.

The only canonical published tree is the repository `data/` directory on `main`. Its site data lives in
`data/site-data/` (adp-site-data/v1). Validation and evidence output (docs/evidence/..., run directories) is never
published. Nothing in this module writes a human review marker: only a human sets `human_review` on an item.

Positive evidence required for every published item:
  - the index carries `published: true`, `preview_not_published: false`, `data_origin: REAL`
  - the index item and its detail carry a publishable `review_status` (APPROVED or PUBLISHED, see "Publishable states") and a
    human review marker (`human_review` with decision APPROVED, reviewed_by and reviewed_at)
  - the detail record passes the v2 schema, is not synthetic, not removed, not corrected
  - the human_review marker of the index item and of the detail are identical and carry the digests of the reviewed
    record (`reviewed_content_sha256` = record.content_sha256, `reviewed_record_sha256` = review_digest(record)), so an
    updated or edited record is rejected until a human reviews it again. The marker is a claim in a file: it does not
    prove that a human approved anything. main branch protection and the Human Gate are the authority.
  - every source of the record is registered, ELIGIBLE and has publication_permission GRANTED
  - when data/updates/<id>/<hash8>/data.json exists (the delivery PR writes it) it equals the detail record

Three different states look like "nothing to show" and are kept apart:
  1. NO_PUBLISHED_INDEX: data/site-data/index.json does not exist (before the first publication). Rejected (fail closed).
  2. A reviewed withdrawal of every published item: `items` is empty AND the index carries `withdrawn_all: true` with a
     `withdrawal` block (reason, the previous published ids, one record per withdrawn id, and a human_review marker bound to
     the digest of this index). Accepted, so the deploy replaces the stale pages with the empty state. No detail files remain.
  3. Anything else with zero items, or a malformed index or withdrawal: rejected (EMPTY_INDEX, WITHDRAWAL_*).
The marker is a claim in a file like every other human_review marker: it proves binding, not who wrote it.

Publishable states (publication contract v2). Human approval, registration in data/, merge and deployment are separate facts.
  - APPROVED: a human approved this exact record; nothing is said about merge or deployment. On top of every PUBLISHED rule it
    needs: record.approval (schema), no record.publication (APPROVED_WITH_PUBLICATION), a marker whose reviewed_by, reviewed_at and
    approval_ref equal record.approval (APPROVAL_MARKER_MISMATCH), and a marker approved_review_digest equal to
    approved_review_digest(record) (APPROVAL_TARGET_MISMATCH): the Review Digest of the record as the human reviewed it, i.e. the same
    record with review_status REVIEW_REQUIRED and without approval and publication. So only the approval metadata may differ from the
    reviewed form. Like every marker field this is a claim in a file: a writer who edits the record and recomputes all marker digests
    passes this check. Binding to the package the human approved is the approval manifest cross-check (tests/adp/
    test_adp_approved_content_registration.py, run by CI on every PR) plus review of the PR under branch protection.
  - PUBLISHED: the earlier contract, unchanged (record.publication required by the schema). approved_review_digest is optional there
    and verified when present.
  - Merge and deployment are never written into a record; they live in git, the Actions run and the GitHub deployment
    (adp.deployment_record), so they do not change any approval digest.

Metadata-only records (record_kind METADATA_ONLY, adp.metadata_only) are checked by their own rules (`_check_metadata_only`) and
never by the analyzed-record rules, which are unchanged. Any item or detail that looks like a Metadata-only record is routed there
and cannot be admitted through the analyzed path. A Metadata-only item is publishable only with: the dedicated contract (schema, no
analysis content), a registered source that is ELIGIBLE with publication_permission GRANTED and belongs to the package, an https
official URL inside the source's repository that names the commit or the version, the reason the version is not analyzable, an
APPROVED human_review marker that carries the record's content hash, reviewed_version and reviewed_commit_sha, and a site index and
detail equal to what the record produces. Whether the version and commit are true is attested by that marker; it is cross-checked
against an inventory snapshot when one is given (`inventory_snapshot`, CLI `--inventory-snapshot`).
"""
import json
import os
import re

from . import metadata_only as MO
from . import record as Rec
from . import urlcheck as U
from .registry import Registry
from .util import REPO_ROOT, canonical_json, sha256_text

SITE_SUBDIR = "site-data"
SCHEMA = "adp-site-data/v1"
CANONICAL_DATA_DIR = REPO_ROOT / "data"


def _load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _under_evidence(path):
    parts = os.path.normpath(os.path.realpath(path)).split(os.sep)
    return any(parts[i] == "docs" and parts[i + 1] == "evidence" for i in range(len(parts) - 1))


def _human_marker_ok(m):
    return (isinstance(m, dict) and m.get("decision") == "APPROVED" and isinstance(m.get("reviewed_by"), str)
            and bool(m["reviewed_by"].strip()) and isinstance(m.get("reviewed_at"), str) and bool(m["reviewed_at"].strip()))


PUBLISHABLE_STATES = ("APPROVED", "PUBLISHED")

# Merge-gated approval (Option B). An item introduced by a reviewed PR carries a marker with approval_mode PR_MERGE. The marker is a claim
# written before review; the approval is the human merge into main. So it is accepted only in the explicit context "main" (deploy job,
# push to main), never by default and never as approved on a PR branch ("pr" validates every content rule and reports the item as
# pending). The 34 earlier approved items keep their registered approvals and never use this mode.
MERGE_MODE = "PR_MERGE"
MERGE_ACTOR = "github-pr-merge"
MERGE_REF = "pr-merge"
MERGE_CONTEXTS = ("main", "pr")


def is_merge_marker(m):
    return isinstance(m, dict) and m.get("approval_mode") == MERGE_MODE


def merge_context_problem(context, env=None):
    """None when PR_MERGE items may count as approved in this context. On GitHub Actions the ref must really be refs/heads/main."""
    env = os.environ if env is None else env
    if context not in MERGE_CONTEXTS:
        return "merge-gated items need an explicit context (main or pr); none was given"
    if context == "main" and env.get("GITHUB_ACTIONS") == "true" and env.get("GITHUB_REF") != "refs/heads/main":
        return "context main was requested but GITHUB_REF is %r, not refs/heads/main" % (env.get("GITHUB_REF"),)
    return None


def pending_merge_ids(data_dir):
    """Update ids whose approval is the merge itself (used to report 'pending merge' on a PR)."""
    try:
        idx = _load(os.path.join(data_dir, SITE_SUBDIR, "index.json"))
    except (OSError, ValueError):
        return []
    return sorted(it["update_id"] for it in idx.get("items", []) if isinstance(it, dict) and is_merge_marker(it.get("human_review")))


def review_digest(rec):
    """sha256 over the canonical JSON of the whole record (existing canonical_json). A reviewer records it in the marker."""
    return sha256_text(canonical_json(rec))


def approval_target(rec):
    """The record as the human reviewed it: review_status REVIEW_REQUIRED, no approval and no publication (approval and publication
    management metadata). Everything else, the article body and its evidence included, is unchanged."""
    doc = json.loads(json.dumps(rec))
    doc.pop("approval", None)
    doc.pop("publication", None)
    doc["review_status"] = "REVIEW_REQUIRED"
    return doc


def approved_review_digest(rec):
    """Review Digest of approval_target(rec). Equals the Review Digest of the Human Review Package entry the human approved."""
    return review_digest(approval_target(rec))


def _check_approval_binding(m, rec, bad, label, required):
    """APPROVED contract: the marker names the reviewed record (approved_review_digest) and the same approval as record.approval."""
    if not _human_marker_ok(m):
        return
    got = m.get("approved_review_digest")
    if got is None and not required:
        return
    if got != approved_review_digest(rec):
        bad("APPROVAL_TARGET_MISMATCH", "%s marker approved_review_digest does not match the reviewed form of the record" % label)
    if required:
        ap = rec.get("approval") if isinstance(rec.get("approval"), dict) else {}
        if (m.get("reviewed_by"), m.get("reviewed_at"), m.get("approval_ref")) != (ap.get("approved_by"), ap.get("approved_at"), ap.get("approval_ref")):
            bad("APPROVAL_MARKER_MISMATCH", "%s marker reviewed_by, reviewed_at and approval_ref must equal record.approval" % label)


def withdrawal_digest(index):
    """sha256 over the canonical JSON of the index without the digest field of its withdrawal marker. A reviewer records it in
    index.withdrawal.human_review.reviewed_index_sha256 after the last edit, so any later change of the index is detected."""
    doc = json.loads(json.dumps(index))
    ((doc.get("withdrawal") or {}).get("human_review") or {}).pop("reviewed_index_sha256", None)
    return sha256_text(canonical_json(doc))


def prepare_withdrawal(previous_index, reason, now_iso, withdrawals=None):
    """Draft of a withdrawal index from the previously published index (a helper for the reviewer, no marker is written).
    withdrawals: {update_id: reason} overrides the per-item reason. The reviewer adds human_review and its digest by hand."""
    ids = sorted(it["update_id"] for it in previous_index.get("items", []))
    return {"schema_version": SCHEMA, "generated_at": now_iso, "published": True, "preview_not_published": False,
            "local_dry_run": False, "registry_overrides": [], "data_origin": "REAL", "unofficial": True, "whole_product_coverage": False,
            "items": [], "warnings": [], "withdrawn_all": True,
            "withdrawal": {"reason": reason, "withdrawn_at": now_iso, "previous_published_ids": ids,
                           "withdrawals": [{"update_id": i, "reason": (withdrawals or {}).get(i, reason), "withdrawn_at": now_iso} for i in ids]}}


def _check_withdrawal(index, site, previous_index=None):
    """Positive evidence that an empty index is a reviewed withdrawal of what was published, not a fresh or forged state."""
    errs = []
    w = index.get("withdrawal")
    if not isinstance(w, dict):
        return [("WITHDRAWAL_SHAPE", "withdrawn_all is true but the withdrawal block is missing")]
    if not (isinstance(w.get("reason"), str) and w["reason"].strip()) or not (isinstance(w.get("withdrawn_at"), str) and w["withdrawn_at"].strip()):
        errs.append(("WITHDRAWAL_REASON", "withdrawal needs a reason and withdrawn_at"))
    prev = w.get("previous_published_ids")
    ok_ids = isinstance(prev, list) and bool(prev) and all(isinstance(i, str) and i and "/" not in i and not i.startswith(".") for i in prev)
    if not ok_ids or len(set(prev)) != len(prev):
        errs.append(("WITHDRAWAL_PREVIOUS_IDS", "previous_published_ids must list the withdrawn update ids (non-empty, unique)"))
        prev = []
    recs = w.get("withdrawals")
    if not isinstance(recs, list) or sorted(r.get("update_id") for r in recs if isinstance(r, dict)) != sorted(prev) or not all(
            isinstance(r, dict) and isinstance(r.get("reason"), str) and r["reason"].strip() and r.get("withdrawn_at") for r in recs):
        errs.append(("WITHDRAWAL_RECORDS", "withdrawals must hold one record (update_id, reason, withdrawn_at) per previous_published_id"))
    m = w.get("human_review")
    if not _human_marker_ok(m):
        errs.append(("WITHDRAWAL_NO_HUMAN_REVIEW", "withdrawal lacks an APPROVED human_review marker"))
    elif m.get("reviewed_index_sha256") != withdrawal_digest(index):
        errs.append(("WITHDRAWAL_STALE_REVIEW", "reviewed_index_sha256 does not match this index (re-review needed)"))
    if previous_index is not None:
        before = sorted(it.get("update_id") for it in previous_index.get("items", []) if isinstance(it, dict))
        if before != sorted(prev):
            errs.append(("WITHDRAWAL_PREVIOUS_MISMATCH", "previous_published_ids differ from the items of the previous index"))
    upd = os.path.join(site, "updates")
    if os.path.isdir(upd) and any(n.endswith(".json") for n in os.listdir(upd)):
        errs.append(("WITHDRAWN_DETAIL_PRESENT", "updates/*.json remain; a withdrawal publishes no detail pages"))
    return errs


def check_published(data_dir, registry=None, allow_any_dir=False, previous_index=None, inventory_snapshot=None, merge_context=None):
    """Returns a list of (code, detail). Empty means the tree is publishable.
    previous_index: optional dict of the index that is currently deployed; a withdrawal must list exactly its items.
    inventory_snapshot: optional inventory snapshot dict; Metadata-only facts are cross-checked against it."""
    errs = []
    real = os.path.realpath(data_dir)
    if _under_evidence(data_dir):
        return [("EVIDENCE_PATH", "path is under docs/evidence and can never be published")]
    if not allow_any_dir and real != os.path.realpath(CANONICAL_DATA_DIR):
        return [("NOT_CANONICAL_DIR", "only the repository data/ directory can be published")]
    site = os.path.join(data_dir, SITE_SUBDIR)
    if os.path.islink(site) or os.path.islink(os.path.join(site, "index.json")):
        return [("SYMLINK", "site data must not be a symbolic link")]
    idx_path = os.path.join(site, "index.json")
    if not os.path.isfile(idx_path):
        return [("NO_PUBLISHED_INDEX", "%s/index.json is missing (nothing is published)" % SITE_SUBDIR)]
    try:
        index = _load(idx_path)
    except ValueError as e:
        return [("INDEX_UNREADABLE", str(e)[:120])]
    if not isinstance(index, dict) or index.get("schema_version") != SCHEMA:
        return [("INDEX_SCHEMA", "schema_version must be %s" % SCHEMA)]
    if index.get("published") is not True:
        errs.append(("NOT_MARKED_PUBLISHED", "index.published is not true"))
    if index.get("preview_not_published") is not False:
        errs.append(("PREVIEW", "index.preview_not_published must be false"))
    if index.get("data_origin") != "REAL":
        errs.append(("DATA_ORIGIN", "index.data_origin is %r, must be REAL" % (index.get("data_origin"),)))
    if index.get("local_dry_run") or index.get("registry_overrides"):
        errs.append(("LOCAL_DRY_RUN", "index comes from a local dry run (sources enabled in memory); it is never published"))
    items = index.get("items")
    if not isinstance(items, list):
        return errs + [("INDEX_ITEMS", "items must be an array")]
    if registry is None:
        registry = Registry.load()
    if not items:
        if index.get("withdrawn_all") is True:
            errs.extend(_check_withdrawal(index, site, previous_index))
        else:
            errs.append(("EMPTY_INDEX", "index.items is empty and the index is not a reviewed withdrawal (withdrawn_all); an empty site is never published"))
    elif index.get("withdrawn_all") or index.get("withdrawal"):
        errs.append(("WITHDRAWAL_WITH_ITEMS", "withdrawn_all/withdrawal is set but items are listed"))
    seen = set()
    for pos, it in enumerate(items):
        errs.extend(_check_item(site, it, pos, registry, seen, inventory_snapshot, merge_context))
    errs.extend(_check_secrets(site))
    return errs


# Personal data pattern for published text: an e-mail address. git@host (ssh remotes) and noreply addresses are not personal data.
EMAIL_RE = re.compile(r"(?<![\w.+-])(?!git@)[A-Za-z0-9._%+-]+@(?!users\.noreply\.github\.com)[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")


def secret_or_pii_hits(text):
    """Labels of the secret and personal data patterns found in text. The secret patterns are those of the Quality Gate raw-text check."""
    from . import gate as G
    hits = ["secret" for r in G.SECRET_RES if r.search(text)]
    if EMAIL_RE.search(text):
        hits.append("email")
    return hits


def _check_secrets(site):
    """Mandatory secret and personal data scan over every published site-data file (same patterns as the Quality Gate raw-text check)."""
    errs = []
    for root, _dirs, files in os.walk(site):
        for fn in sorted(files):
            if not fn.endswith(".json"):
                continue
            p = os.path.join(root, fn)
            try:
                with open(p, encoding="utf-8") as f:
                    hits = secret_or_pii_hits(f.read())
            except (OSError, UnicodeDecodeError):
                continue
            for h in sorted(set(hits)):
                errs.append(("SECRET_OR_PII", "%s: %s-like string in published data" % (os.path.relpath(p, site), h)))
    return errs


def _check_item(site, it, pos, registry, seen, snapshot=None, merge_context=None):
    if not isinstance(it, dict) or not isinstance(it.get("update_id"), str):
        return [("ITEM_SHAPE", "items[%d]" % pos)]
    uid = it["update_id"]
    errs = []

    def bad(code, detail):
        errs.append((code, "%s: %s" % (uid, detail)))

    if uid in seen:
        bad("DUPLICATE_UPDATE_ID", "listed twice")
    seen.add(uid)
    if os.sep in uid or uid.startswith(".") or "/" in uid:
        return errs + [("ITEM_ID", "unsafe update_id")]
    if it.get("review_status") not in PUBLISHABLE_STATES:
        bad("REVIEW_STATUS", "index review_status is %r, must be APPROVED or PUBLISHED" % (it.get("review_status"),))
    if it.get("data_origin") != "REAL":
        bad("DATA_ORIGIN", "item data_origin is %r" % (it.get("data_origin"),))
    if it.get("removed") or it.get("corrected"):
        bad("REMOVED_OR_CORRECTED", "removed or corrected items are not published")
    if not _human_marker_ok(it.get("human_review")):
        bad("NO_HUMAN_REVIEW", "index item lacks an APPROVED human_review marker")
    f = os.path.join(site, "updates", uid + ".json")
    if os.path.islink(os.path.join(site, "updates")):
        return errs + [("SYMLINK", "updates directory must not be a symbolic link")]
    if not os.path.isfile(f) or os.path.islink(f):
        return errs + [("NO_DETAIL", "%s: updates/%s.json is missing" % (uid, uid))]
    try:
        d = _load(f)
    except ValueError:
        return errs + [("DETAIL_UNREADABLE", uid)]
    if is_merge_marker(it.get("human_review")) or is_merge_marker(d.get("human_review") if isinstance(d, dict) else None):
        if _looks_metadata_only(it, d):
            bad("MERGE_MODE_UNSUPPORTED", "merge-gated approval is defined for analyzed records only")
        problem = merge_context_problem(merge_context)
        if problem:
            bad("MERGE_APPROVAL_CONTEXT", problem)
        _check_merge_marker(it, d, bad)
    if _looks_metadata_only(it, d):
        _check_metadata_only(it, d, registry, seen, bad, snapshot, site)
        return errs
    rec = d.get("record") if isinstance(d, dict) else None
    labels = d.get("labels") if isinstance(d, dict) else None
    if not isinstance(rec, dict) or not isinstance(labels, dict):
        return errs + [("DETAIL_SHAPE", uid)]
    problems = Rec.validate_record(rec)
    if problems:
        bad("RECORD_SCHEMA", problems[0])
        return errs
    for prob in U.external_url_problems(rec)[:3]:
        bad("EXTERNAL_URL_NOT_HTTPS", prob)
    if rec.get("update_id") != uid:
        bad("ID_MISMATCH", "detail record update_id differs")
    key = ("version", rec.get("package"), rec.get("version"))
    if key in seen:
        bad("DUPLICATE_VERSION", "another published item covers %s %s" % (rec.get("package"), rec.get("version")))
    seen.add(key)
    _check_tag_only(it, d, rec, bad)
    if rec.get("synthetic"):
        bad("SYNTHETIC", "synthetic record")
    if rec.get("removed"):
        bad("REMOVED", "record is removed")
    if rec.get("corrected") or rec.get("correction"):
        bad("CORRECTED", "record is marked corrected")
    if rec.get("review_status") not in PUBLISHABLE_STATES:
        bad("REVIEW_STATUS", "record review_status is %r, must be APPROVED or PUBLISHED" % (rec.get("review_status"),))
    if rec.get("review_status") == "APPROVED" and "publication" in rec:
        bad("APPROVED_WITH_PUBLICATION", "an APPROVED record must not carry publication facts; deployment is recorded outside the record")
    if labels.get("preview_not_published") is not False:
        bad("PREVIEW", "detail labels.preview_not_published must be false")
    if labels.get("data_origin") != "REAL":
        bad("DATA_ORIGIN", "detail data_origin is %r" % (labels.get("data_origin"),))
    if labels.get("local_dry_run"):
        bad("LOCAL_DRY_RUN", "detail comes from a local dry run")
    if not _human_marker_ok(d.get("human_review")):
        bad("NO_HUMAN_REVIEW", "detail lacks an APPROVED human_review marker")
    _check_binding(it, d, rec, bad)
    _check_record_store(site, rec, bad)
    _check_phase11(rec, approved_review_digest(rec), registry, bad)
    refs = rec.get("source_references") or []
    if not refs:
        bad("NO_SOURCES", "record has no source_references")
    for ref in refs:
        sid = ref.get("source_id")
        if not registry.has(sid):
            bad("UNKNOWN_SOURCE", str(sid))
            continue
        s = registry.get(sid)
        if s["eligibility_status"] != "ELIGIBLE":
            bad("SOURCE_NOT_ELIGIBLE", sid)
        if s["publication_permission"]["state"] != "GRANTED":
            bad("PUBLICATION_NOT_GRANTED", sid)
    return errs


def _check_merge_marker(it, d, bad):
    """Shape of a merge-gated marker: the same marker in index and detail, the fixed actor and reference, an APPROVED record whose
    approval block names the same actor. Digest binding is the ordinary check; nothing here is a signature or a registry."""
    rec = d.get("record") if isinstance(d, dict) and isinstance(d.get("record"), dict) else {}
    ap = rec.get("approval") if isinstance(rec.get("approval"), dict) else {}
    for label, m in (("index", it.get("human_review")), ("detail", d.get("human_review") if isinstance(d, dict) else None)):
        if not (is_merge_marker(m) and m.get("reviewed_by") == MERGE_ACTOR and m.get("approval_ref") == MERGE_REF):
            bad("MERGE_MARKER_SHAPE", "%s marker must be approval_mode %s, reviewed_by %s and approval_ref %s" % (label, MERGE_MODE, MERGE_ACTOR, MERGE_REF))
    if rec.get("review_status") != "APPROVED" or ap.get("approved_by") != MERGE_ACTOR or ap.get("approval_ref") != MERGE_REF:
        bad("MERGE_MARKER_SHAPE", "a merge-gated record is APPROVED with approval.approved_by %s and approval_ref %s" % (MERGE_ACTOR, MERGE_REF))


def _looks_metadata_only(it, d):
    """True when the index item or the detail claims or carries the Metadata-only kind. Such an item is never judged by the
    analyzed-record rules."""
    if not isinstance(d, dict):
        return False
    labels = d.get("labels") if isinstance(d.get("labels"), dict) else {}
    return (it.get("record_kind") == "METADATA_ONLY" or "metadata_only_record" in d or labels.get("record_kind") == "METADATA_ONLY"
            or "analysis_state" in it and it.get("analysis_state") == "NOT_ANALYZED" and "record_kind" in it)


def _check_metadata_only(it, d, registry, seen, bad, snapshot=None, site=None):
    """Publication rules of a Metadata-only item. Everything here is positive evidence; a missing piece rejects."""
    uid = it["update_id"]
    labels = d.get("labels") if isinstance(d.get("labels"), dict) else {}
    if it.get("record_kind") != "METADATA_ONLY" or labels.get("record_kind") != "METADATA_ONLY":
        bad("MO_RECORD_KIND", "index item and detail labels must both say record_kind METADATA_ONLY")
    extra = sorted(set(d) - set(MO.DETAIL_KEYS))
    if extra:
        bad("MO_DETAIL_EXTRA_KEYS", "unexpected detail keys: %s" % ", ".join(str(k)[:30] for k in extra[:5]))
    mo = d.get("metadata_only_record")
    if not isinstance(mo, dict):
        bad("MO_NO_RECORD", "detail lacks metadata_only_record (the Metadata-only contract record)")
        return
    if mo.get("update_id") != uid:
        bad("ID_MISMATCH", "metadata_only_record update_id differs")
    hr = d.get("human_review")
    for code, detail in MO.publication_check(mo, hr, registry):
        bad("MO_" + code, detail)
    if _human_marker_ok(it.get("human_review")) and it.get("human_review") != hr:
        bad("MARKER_MISMATCH", "index and detail human_review markers differ")
    if not MO.validate_record(mo):
        lv = it.get("last_verified_at")
        if not isinstance(lv, str) or not lv:
            bad("MO_LAST_VERIFIED", "index item needs last_verified_at")
        else:
            if {k: v for k, v in it.items() if k != "human_review"} != MO.site_item(mo, lv):
                bad("MO_INDEX_DIFFERS_FROM_RECORD", "the index item is not what the record produces (fixed wording only, no analysis)")
            exp = MO.site_detail(mo, lv)
            if d.get("record") != exp["record"] or d.get("labels") != exp["labels"]:
                bad("MO_DETAIL_DIFFERS_FROM_RECORD", "the detail record or labels are not what the record produces")
        key = ("version", mo.get("package"), mo.get("version"))
        if key in seen:
            bad("DUPLICATE_VERSION", "another published item covers %s %s" % (mo.get("package"), mo.get("version")))
        seen.add(key)
    if snapshot is not None:
        for code, detail in MO.verify_against_snapshot(mo, snapshot):
            bad(code, detail)
    if site is not None and isinstance(mo.get("update_id"), str) and mo["update_id"] == uid:
        _check_record_store(site, mo, bad)
    # contract 2 judges the contract record and the reader-facing record that the site renders from it
    _check_phase11(mo, MO.approved_review_digest(mo), registry, bad, also=d.get("record"))


def _approved_source_ids(registry):
    return {s["source_id"] for s in registry.doc["sources"]
            if s.get("eligibility_status") == "ELIGIBLE" and (s.get("publication_permission") or {}).get("state") == "GRANTED"}


def _check_phase11(rec, digest, registry, bad, also=None):
    """Publication contract 2 (adp.generator_contracts): the BLOCK findings of adp.quality.PHASE11_RULES are publication errors.
    A revision pinned in the closed legacy list (publication-contract/1) is judged by the standard it was approved under. The pin binds
    update_id, content_sha256 and the approved_review_digest RECOMPUTED from the record, never the marker's claim, so an edited record, a new
    revision or a reused old approval is not legacy and is judged by contract 2. REVIEW findings (semantic candidates) are not errors here.
    EVIDENCE_MUTATED needs the approved base record and is checked where a candidate is compared with it, not in this tree-only check."""
    from . import generator_contracts as GC
    from . import quality as Q
    GC.require_phase11_rules_unweakened()
    # TDC CR-4: the type contract of claims[].contextual holds for legacy-pinned records too (it cannot change a legacy pin)
    for r in (rec,) + ((also,) if isinstance(also, dict) else ()):
        for f in Q.contextual_type_findings(r):
            bad("PHASE11_" + f["code"], "%s: %s" % (f["where"], f["detail"]))
    if GC.publication_contract_for(rec.get("update_id"), rec.get("content_sha256"), digest) == GC.PUBLICATION_CONTRACT_LEGACY:
        return
    from . import candidate_gate as CG
    approved = _approved_source_ids(registry)
    for r in (rec,) + ((also,) if isinstance(also, dict) else ()):
        # the registry use scope (exact paths, and exact pins where a source declares them) holds at publication too (TDC WP4)
        for f in Q.phase11_findings(r, approved_source_ids=approved) + CG.scope_findings(r, registry):
            if f["severity"] == "BLOCK":
                bad("PHASE11_" + f["code"], "%s: %s" % (f["where"], f["detail"]))


def _check_record_store(site, rec, bad):
    """The delivery PR carries the record under data/updates/<id>/<hash8>/data.json too (the source of the next run's dedupe).
    When it exists it must equal the record the site shows, so the reviewer cannot publish an edit in only one of the two."""
    store = os.path.join(os.path.dirname(site), "updates", rec["update_id"], str(rec.get("content_sha256", ""))[:8], "data.json")
    if not os.path.isfile(store) or os.path.islink(store):
        return
    try:
        stored = _load(store)
    except ValueError:
        bad("RECORD_STORE_MISMATCH", "data/updates record is not valid JSON")
        return
    if stored != rec:
        bad("RECORD_STORE_MISMATCH", "data/updates/%s/%s/data.json differs from the record in site-data (edit both together)" % (rec["update_id"], str(rec.get("content_sha256", ""))[:8]))


def _check_tag_only(it, d, rec, bad):
    """Tag-only consistency of an analyzed record (tightening only). The classification lives in the record
    (source_metadata.release_classification); the index item and the detail labels must carry the same value, and a Tag-only record
    must say that no GitHub Release exists, has no release date and is not presented as a stable, prerelease or draft Release."""
    rc = (rec.get("source_metadata") or {}).get("release_classification")
    cls = rc.get("classification") if isinstance(rc, dict) else None
    labels = d.get("labels") if isinstance(d.get("labels"), dict) else {}
    if it.get("release_classification") != cls or labels.get("release_classification") != cls:
        bad("TAG_ONLY_INCONSISTENT", "release_classification differs between the record, the index item and the detail labels")
    if cls == "TAG_ONLY":
        if rc.get("github_release_exists") is not False:
            bad("TAG_ONLY_INCONSISTENT", "a Tag-only record must state github_release_exists false")
        if rec.get("published_date") is not None:
            bad("TAG_ONLY_INCONSISTENT", "a Tag-only record has no Release date; published_date must be null")
        if rec.get("release_status") in ("stable", "prerelease", "draft") or rec.get("source_type") == "github_release":
            bad("TAG_ONLY_INCONSISTENT", "a Tag-only record must not be presented as a GitHub Release")
        _check_reader_source(it, labels, rec, bad)


def _check_reader_source(it, labels, rec, bad):
    """The reader-facing link of a Tag-only record is a display field (reader_source), separate from the internal source_url
    (releases/tag form). It must exist, be equal in the index item and the detail labels, be the value derived from the record's
    provenance (fixed commit of the tag), be https, and never be a /releases/ URL."""
    from .sitedata import reader_source  # local import: sitedata imports record, this module is imported by the CLI earlier
    want = reader_source(rec)
    if want is None:
        bad("TAG_ONLY_SOURCE_INVALID", "a Tag-only record needs provenance repository, tag and tag_commit_sha to derive its reader-facing source")
        return
    for where, got in (("index item", it.get("reader_source")), ("detail labels", labels.get("reader_source"))):
        if got != want:
            bad("TAG_ONLY_SOURCE_INVALID", "%s reader_source is missing or differs from the fixed commit of the tag" % where)
    prob = U.https_url_problem(want["url"])
    if prob or "/releases/" in want["url"]:
        bad("TAG_ONLY_SOURCE_INVALID", "reader_source url is not a plain https commit URL: %s" % (prob or "contains /releases/"))


def _check_binding(it, d, rec, bad):
    """The reviewed content must be the published content: index item, detail and marker digests must agree."""
    m_item, m_det = it.get("human_review"), d.get("human_review")
    if _human_marker_ok(m_item) and _human_marker_ok(m_det) and m_item != m_det:
        bad("MARKER_MISMATCH", "index and detail human_review markers differ")
    for field in ("title", "summary", "version", "source_url", "review_status"):
        if field in it and it[field] != rec.get(field):
            bad("INDEX_DETAIL_MISMATCH", "index %s differs from the detail record" % field)
    for label, m in (("index", m_item), ("detail", m_det)):
        if not _human_marker_ok(m):
            continue
        if m.get("reviewed_content_sha256") != rec.get("content_sha256"):
            bad("STALE_REVIEW", "%s marker reviewed_content_sha256 does not match record.content_sha256 (re-review needed)" % label)
        if m.get("reviewed_record_sha256") != review_digest(rec):
            bad("RECORD_CHANGED_AFTER_REVIEW", "%s marker reviewed_record_sha256 does not match the record (re-review needed)" % label)
        _check_approval_binding(m, rec, bad, label, required=rec.get("review_status") == "APPROVED")
