"""Human Review Package handoff (WP-OPS-05.5): one archive from Stage 1 (the gateway sandbox) to Stage 2 (the human Mac).

What the archive is. A plain, uncompressed, deterministic POSIX tar with the artifacts of one dual-agent run that reached the Quality Gate,
the Human Review Package (review/review-package.md: per update the Record Hash, the Review Digest, the gate result and the fixed notes), the
Trust Provenance (adp-trust-provenance/v1, unchanged) and the delivery candidate files exactly as `deliver` would put them in the PR.

Delivery sets. Delivery is one PR per update, so the archive holds one delivery set per update under delivery/<update_id>/<repo path>, and the
manifest `delivery` entries are {update_id, repo_path, archive_path}. Each set is built as delivery_run.run_delivery builds the PR of that update
alone (the same main index for every update, so every set has the main index plus only its own item). The schema name adp-handoff-manifest/v1 is
kept on purpose: nothing was released with the earlier flat delivery/<repo path> layout.

Who runs what.
  Stage 1 (the gateway sandbox, a gateway clone, no write access): `handoff-pack` reads local files only and writes the archive. It reads no remote.
  Stage 2 (the human Mac): `handoff-verify` inspects the archive in memory first, verifies it deterministically and only then extracts the
  verified bytes to a new directory outside any git work tree. The verification report is a separate file. The original
  trust-provenance.json is never rewritten and a Mac-side result is never merged into it.

Reuse of the existing contract. The per-file SHA-256 values live ONLY in the provenance `artifacts` list (adp-trust-provenance/v1,
trust.build_provenance_manifest and trust.verify_provenance_manifest, the output schema is unchanged). The Handoff Manifest
(`handoff-manifest.json`, adp-handoff-manifest/v1) adds only what the provenance does not carry: update ids, plan and decision hashes, the
quality gate result, file kinds and visibility, and the exact delivery target set. Its `files` path set must equal the provenance
artifact path set. Trust Provenance is bound to the real artifacts here: this is the first pipeline caller of build_provenance_manifest.

Visibility. INPUT_BUNDLE and INTEGRATION_INPUT hold CHANGELOG excerpts and TRUST_RECORD holds gateway facts: PRIVATE_AUDIT, never committed
(input_manifest.py, run-prompt RUN STATE rule). Everything else is PUBLIC_CANDIDATE only in the sense that it may become part of a reviewed
PR; nothing is public just because of its path. Treat the whole archive as private audit material. It may be encrypted with the existing
public key by streaming (the tar written by handoff-pack piped to gpg); the operator does that, not Python.

What handoff-verify proves: the archive is consistent with itself and with the values the human pins on the command line (repository ID,
commit, run id, update ids, package): hashes, file set, delivery targets, gate result, trust state. What it does not prove: the authenticity
of the primary sources or of the gateway. A consistent archive can be produced by a dishonest gateway, which is why the independent refetch
on the Mac (handoff-refetch) is required before delivery. HANDOFF_CONSISTENT is not a publication approval and not a Write Gate pass:
the report always says write_gate BLOCKED and publication_approval NONE. Nothing here writes a human_review marker.

The main index used for the delivery candidate is the gateway-side view of main at the target commit (read from the clone work tree).
delivery-check rechecks it against the human's own clone. No network calls in this module.
"""
import hashlib
import io
import json
import os
import posixpath
import re
import shutil
import stat
import tarfile
import tempfile
import unicodedata

from . import delivery as D
from . import delivery_run as DR
from . import publish_check as PC
from . import run_state as RS
from . import trust as TR
from .util import is_inside_git_repo, parse_iso, read_json

MANIFEST_SCHEMA = "adp-handoff-manifest/v1"
REPORT_SCHEMA = "adp-handoff-verify/v1"
MANIFEST_FILE = "handoff-manifest.json"
PROVENANCE_FILE = "trust-provenance.json"
MANIFEST_FILES = (MANIFEST_FILE, PROVENANCE_FILE)
KINDS = ("PLAN", "RUN_DECISION", "INPUT_BUNDLE", "INPUT_MANIFEST", "AGENT_A_OUTPUT", "AGENT_B_OUTPUT", "INTEGRATION_INPUT",
         "INTEGRATION_OUTPUT", "DUAL_RUN_MANIFEST", "RECORD", "GATE_RESULT", "INGEST_SUMMARY", "REVIEW_DIGEST", "RUN_STATE",
         "REVIEW_PACKAGE", "TRUST_RECORD", "DELIVERY_FILE")
PRIVATE_KINDS = ("INPUT_BUNDLE", "INTEGRATION_INPUT", "TRUST_RECORD")
VISIBILITIES = ("PUBLIC_CANDIDATE", "PRIVATE_AUDIT")
MANIFEST_KEYS = ("schema", "repository", "repo_numeric_id", "target_commit", "run_id", "package", "trust_state", "updates", "plan_sha256",
                 "decision_sha256", "quality_gate", "files", "delivery", "provenance_path", "provenance_manifest_sha256",
                 "authenticity_note", "manifest_sha256")
PACK_TRUST_STATES = ("CANONICAL_GITHUB", "UNATTESTED_GATEWAY_APPROVED")
GATE_OK = ("PASS", "REVIEW")
VERDICT_CONSISTENT, VERDICT_REJECTED = "HANDOFF_CONSISTENT", "HANDOFF_REJECTED"
CONSISTENCY_NOTE = ("Consistency is not authenticity: this checks the archive against itself and the values pinned on the command line. "
                    "It does not prove the primary sources or the gateway, and it is not a publication approval or a Write Gate pass.")
REVIEW_NOTE = ("Nothing here is approved. The agent analysis is an unreviewed draft: the human must check every FACT quote against the "
               "upstream source before approving anything.")
DEFAULT_MAX_ENTRIES = 200
DEFAULT_MAX_FILE_BYTES = 8 * 1024 * 1024
DEFAULT_MAX_TOTAL_BYTES = 64 * 1024 * 1024
MARKER_KEYS = ("human_review", "approval", "publication")
FORBIDDEN_TARGETS = ("docs/approvals/", "docs/evidence/", "src/", ".github/")

_UID = r"[a-z0-9][a-z0-9._-]{2,119}"
_FIXED = {"run/plan.json": "PLAN", "run/run-decision.json": "RUN_DECISION", "run/dual-run-manifest.json": "DUAL_RUN_MANIFEST",
          "run/ingest-summary.json": "INGEST_SUMMARY", "run/gate-result.json": "GATE_RESULT", "trust/trust-record.json": "TRUST_RECORD",
          "review/review-package.md": "REVIEW_PACKAGE"}
_PATTERNS = ((re.compile(r"^run/analysis-input/%s\.json$" % _UID), "INPUT_BUNDLE"),
             (re.compile(r"^run/analysis-output-a/%s\.json$" % _UID), "AGENT_A_OUTPUT"),
             (re.compile(r"^run/analysis-output-b/%s\.json$" % _UID), "AGENT_B_OUTPUT"),
             (re.compile(r"^run/integration-input/%s\.json$" % _UID), "INTEGRATION_INPUT"),
             (re.compile(r"^run/integration-output/%s\.json$" % _UID), "INTEGRATION_OUTPUT"),
             (re.compile(r"^run/records/%s\.json$" % _UID), "RECORD"),
             (re.compile(r"^run/input-manifests/%s\.input-manifest\.json$" % _UID), "INPUT_MANIFEST"),
             (re.compile(r"^delivery/%s(/[A-Za-z0-9._-]+)+$" % _UID), "DELIVERY_FILE"))
_PER_UPDATE = (("run/analysis-input/%s.json", "INPUT_BUNDLE"), ("run/analysis-output-a/%s.json", "AGENT_A_OUTPUT"),
               ("run/analysis-output-b/%s.json", "AGENT_B_OUTPUT"), ("run/integration-input/%s.json", "INTEGRATION_INPUT"),
               ("run/integration-output/%s.json", "INTEGRATION_OUTPUT"), ("run/records/%s.json", "RECORD"))
_DELIVERY_RE = [re.compile(r"^data/updates/(%s)/([0-9a-f]{8})/data\.json$" % _UID),
                re.compile(r"^data/site-data/updates/(%s)\.json$" % _UID),
                re.compile(r"^evidence/runs/([a-z0-9][a-z0-9_-]*)/(%s)/([0-9a-f]{8})/[A-Za-z0-9._-]+$" % _UID)]


class HandoffError(Exception):
    def __init__(self, code, detail=""):
        super().__init__(code + (": " + detail if detail else ""))
        self.code, self.detail = code, detail


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _dpath(uid, repo_path):
    return "delivery/%s/%s" % (uid, repo_path)


def kind_of(path):
    """Kind of an archive path, or None when the path is not in the allowlisted layout. REVIEW_DIGEST and RUN_STATE are delivered run state files."""
    if path in _FIXED:
        return _FIXED[path]
    for rx, kind in _PATTERNS:
        if rx.match(path):
            if kind == "DELIVERY_FILE":
                base = path.rsplit("/", 1)[-1]
                if re.match(r"^delivery/%s/evidence/runs/" % _UID, path) and base in ("review-digest.json", "state.json"):
                    return "REVIEW_DIGEST" if base == "review-digest.json" else "RUN_STATE"
            return kind
    return None


def visibility_of(kind):
    return "PRIVATE_AUDIT" if kind in PRIVATE_KINDS else "PUBLIC_CANDIDATE"


def _find_marker(obj):
    """True when a human_review, approval or publication key with a value is found anywhere in obj."""
    if isinstance(obj, dict):
        return any((k in MARKER_KEYS and v not in (None, "", {}, [])) or _find_marker(v) for k, v in obj.items())
    if isinstance(obj, list):
        return any(_find_marker(v) for v in obj)
    return False


def _marker_codes(obj):
    codes = set()
    if _find_marker(obj):
        codes.add("HUMAN_REVIEW_MARKER_PRESENT")
    if isinstance(obj, dict) and (obj.get("review_status", "REVIEW_REQUIRED") != "REVIEW_REQUIRED" or obj.get("published") is True):
        codes.add("NOT_REVIEW_REQUIRED")
    return codes


def _jbytes(path):
    with open(path, "rb") as f:
        return f.read()


def _review_package(run_id, package, target_commit, trust_state, gate, records):
    lines = ["# Human Review Package", "", "run_id: %s" % run_id, "package: %s" % package,
             "repository: %s (numeric ID %d)" % (TR.TRACKER_SLUG, TR.TRACKER_REPO_ID), "target_commit: %s" % target_commit,
             "trust_state: %s" % trust_state,
             "quality_gate: %s (%s)" % (gate["verdict"], ", ".join(gate["reason_codes"]) or "no reason codes"), ""]
    for uid in sorted(records):
        rec, rbytes = records[uid]
        lines += ["## %s" % uid, "- version: %s" % rec.get("version"), "- content_sha256: %s" % rec["content_sha256"],
                  "- Record Hash: %s" % _sha(rbytes), "- Review Digest: %s" % PC.review_digest(rec), ""]
    lines += [REVIEW_NOTE, ""]
    return "\n".join(lines).encode("utf-8")


def build_handoff(run_dir, plan_path, trust_record_path, package, target_commit, repo_numeric_id, created_at, decision_path=None,
                  manifest_dir=None, state_dir=None, main_index=None, head_after=None, profile_sha256=None, profile_id=None,
                  expected_profile_sha256=None, partial=False):
    """Returns (files, manifest, provenance): files is {archive path: bytes} including handoff-manifest.json and trust-provenance.json.
    head_after: HEAD of the clone read again by the caller after the files were read. Raises HandoffError(code) on every refusal."""
    commit = str(target_commit or "").lower()
    if not TR.SHA_RE.match(commit):
        raise HandoffError("BAD_COMMIT")
    if repo_numeric_id != TR.TRACKER_REPO_ID:
        raise HandoffError("REPO_ID_MISMATCH")
    trust = read_json(trust_record_path)
    if not isinstance(trust, dict) or trust.get("verdict") not in TR.READ_PASS or trust.get("trust_state") not in PACK_TRUST_STATES:
        raise HandoffError("TRUST_NOT_PASSED")
    if trust.get("id_state") != "ID_MATCH":
        raise HandoffError("TRUST_ID_NOT_MATCH")
    head = ((trust.get("integrity") or {}).get("head") or "").lower()
    if head != commit:
        raise HandoffError("TRUST_HEAD_MISMATCH")
    if str(head_after or "").lower() != commit:
        raise HandoffError("HEAD_CHANGED")
    if trust["trust_state"] == "UNATTESTED_GATEWAY_APPROVED" and not profile_sha256:
        raise HandoffError("PROFILE_REQUIRED")
    if trust["trust_state"] == "UNATTESTED_GATEWAY_APPROVED":
        recorded = trust.get("profile_sha256")
        if recorded != profile_sha256 or (expected_profile_sha256 is not None and str(expected_profile_sha256).lower() != profile_sha256):
            raise HandoffError("PROFILE_SHA256_MISMATCH")
    elif expected_profile_sha256 is not None:
        raise HandoffError("PROFILE_SHA256_MISMATCH")
    gate_bytes = _jbytes(os.path.join(run_dir, "gate-result.json"))
    gate = json.loads(gate_bytes)
    if not isinstance(gate, dict) or gate.get("verdict") not in GATE_OK:
        raise HandoffError("QUALITY_GATE_NOT_PASSED")
    gate_q = {"verdict": gate["verdict"], "reason_codes": list(gate.get("reason_codes") or [])}
    run_id = read_json(os.path.join(run_dir, "dual-run-manifest.json")).get("dual_run_id")
    if not isinstance(run_id, str) or not run_id:
        raise HandoffError("RUN_ID_MISSING")
    summ, loaded = DR.load_accepted(run_dir)
    if not loaded:
        raise HandoffError("NOTHING_TO_HAND_OFF")
    if summ.get("package") != package:
        raise HandoffError("PACKAGE_MISMATCH")
    plan = read_json(plan_path)
    if not isinstance(plan, dict) or plan.get("package") != package:
        raise HandoffError("PACKAGE_MISMATCH")
    now = parse_iso(created_at)

    files = {"run/plan.json": _jbytes(plan_path), "run/dual-run-manifest.json": _jbytes(os.path.join(run_dir, "dual-run-manifest.json")),
             "run/ingest-summary.json": _jbytes(os.path.join(run_dir, "ingest-summary.json")), "run/gate-result.json": gate_bytes,
             "trust/trust-record.json": _jbytes(trust_record_path)}
    if decision_path:
        files["run/run-decision.json"] = _jbytes(decision_path)
    if decision_path:
        dec_ids = (read_json(decision_path) or {}).get("analyze_or_resume")
        got_ids = [uid for uid, _r in loaded]
        if not isinstance(dec_ids, list) or len(set(got_ids)) != len(got_ids) \
                or (set(got_ids) != set(dec_ids) if not partial else not set(got_ids) <= set(dec_ids)):
            raise HandoffError("UPDATE_SET_MISMATCH")
    records, updates, dsets = {}, [], {}
    for uid, rec in loaded:
        probs = DR.record_problems(rec, uid, False, run_dir, True)
        if probs:
            raise HandoffError("RECORD_REFUSED", "%s:%s" % (uid, probs[0]))
        if _marker_codes(rec):
            raise HandoffError("HUMAN_REVIEW_MARKER_PRESENT", uid)
        rbytes = DR._bytes(rec)
        records[uid] = (rec, rbytes)
        updates.append({"update_id": uid, "content_sha256": rec["content_sha256"]})
        files["run/records/%s.json" % uid] = rbytes
        for tmpl, _kind in _PER_UPDATE[:5]:
            src = os.path.join(run_dir, *(tmpl % uid).split("/")[1:])
            if not os.path.isfile(src):
                raise HandoffError("RUN_FILE_MISSING", tmpl % uid)
            files[tmpl % uid] = _jbytes(src)
        if manifest_dir:
            mp = os.path.join(manifest_dir, uid + ".input-manifest.json")
            if os.path.isfile(mp):
                files["run/input-manifests/%s.input-manifest.json" % uid] = _jbytes(mp)
        try:
            dfiles = DR.build_files(rec, main_index, now)
            if state_dir:
                dfiles.update(RS.delivery_files(state_dir, package, uid, rec["content_sha256"]))
            D._check_files(dfiles)
        except (D.DeliveryError, RS.RunStateError) as e:
            raise HandoffError("DELIVERY_REFUSED", "%s:%s" % (uid, getattr(e, "code", "BAD_INPUT")))
        dsets[uid] = sorted(dfiles)
        for rp, data in dfiles.items():
            files[_dpath(uid, rp)] = data
    files["review/review-package.md"] = _review_package(run_id, package, commit, trust["trust_state"], gate_q, records)

    prov = TR.build_provenance_manifest(trust, dict(files), run_id, created_at, TR.TRACKER_SLUG, repo_numeric_id, commit, head, head_after,
                                        profile_sha256=profile_sha256, profile_id=profile_id)
    delivery = sorted(({"update_id": uid, "repo_path": rp, "archive_path": _dpath(uid, rp)}
                       for uid, (_r, _b) in records.items() for rp in dsets[uid]), key=lambda d: (d["update_id"], d["repo_path"]))
    entries = []
    for p in sorted(files):
        k = kind_of(p)
        if k is None:
            raise HandoffError("PATH_NOT_ALLOWED", p)
        entries.append({"path": p, "kind": k, "visibility": visibility_of(k)})
    man = {"schema": MANIFEST_SCHEMA, "repository": TR.TRACKER_SLUG, "repo_numeric_id": repo_numeric_id, "target_commit": commit,
           "run_id": run_id, "package": package, "trust_state": trust["trust_state"], "updates": sorted(updates, key=lambda u: u["update_id"]),
           "plan_sha256": RS.plan_sha256(plan), "decision_sha256": _sha(files["run/run-decision.json"]) if decision_path else None,
           "quality_gate": gate_q, "files": entries, "delivery": delivery, "provenance_path": PROVENANCE_FILE,
           "provenance_manifest_sha256": prov["manifest_sha256"], "authenticity_note": TR.AUTHENTICITY_NOTE}
    man["manifest_sha256"] = TR._manifest_hash(man)
    out = dict(files)
    out[PROVENANCE_FILE] = _dumps(prov)
    out[MANIFEST_FILE] = _dumps(man)
    return out, man, prov


def _dumps(obj):
    return (json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")


def write_archive(files):
    """Deterministic plain tar bytes: sorted regular files, mtime 0, uid and gid 0, mode 0644, no directory entries."""
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w", format=tarfile.PAX_FORMAT) as tf:
        for name in sorted(files):
            ti = tarfile.TarInfo(name)
            ti.size, ti.mtime, ti.mode, ti.uid, ti.gid, ti.uname, ti.gname, ti.type = len(files[name]), 0, 0o644, 0, 0, "", "", tarfile.REGTYPE
            tf.addfile(ti, io.BytesIO(files[name]))
    return buf.getvalue()


# ------------------------------------------------------------------ safe reading
def make_limits(max_entries=None, max_file_bytes=None, max_total_bytes=None):
    """Limits may only be lowered from the defaults, never raised."""
    def low(v, d):
        return d if v is None else max(0, min(int(v), d))
    return {"max_entries": low(max_entries, DEFAULT_MAX_ENTRIES), "max_file_bytes": low(max_file_bytes, DEFAULT_MAX_FILE_BYTES),
            "max_total_bytes": low(max_total_bytes, DEFAULT_MAX_TOTAL_BYTES)}


def path_problem(name):
    """Problem code for an archive member name, or None. Names are checked as text, never as a file system path."""
    if not isinstance(name, str) or not name or any(ord(c) < 32 or ord(c) == 127 for c in name):
        return "PATH_TRAVERSAL"
    if name.startswith("/") or re.match(r"^[A-Za-z]:", name):
        return "ABSOLUTE_PATH"
    if "\\" in name:
        return "PATH_TRAVERSAL"
    if any(s in ("", ".", "..") for s in name.split("/")) or posixpath.normpath(name) != name:
        return "PATH_TRAVERSAL"
    return None


def inspect_archive(path, limits=None):
    """Read an archive WITHOUT extracting. Returns ({archive path: bytes}, sorted problem codes). Files are returned only when no problem was
    found. tarfile is used to iterate headers and to read member bytes into memory; extract and extractall are never called."""
    lim = limits or make_limits()
    probs = set()
    try:
        size = os.path.getsize(path)
        with open(path, "rb") as f:
            head = f.read(6)
    except OSError:
        return {}, ["ARCHIVE_UNREADABLE"]
    if head[:2] == b"\x1f\x8b" or head[:3] == b"BZh" or head[:6] == b"\xfd7zXZ\x00":
        return {}, ["COMPRESSED_OR_UNKNOWN_FORMAT"]
    if size > lim["max_total_bytes"] + (lim["max_entries"] + 2) * 1536 + 10240:
        return {}, ["ARCHIVE_TOO_LARGE"]
    files, seen, total, count = {}, set(), 0, 0
    try:
        with tarfile.open(path, mode="r:") as tf:
            for m in tf:
                count += 1
                if count > lim["max_entries"]:
                    probs.add("TOO_MANY_ENTRIES")
                    break
                name = m.name
                if m.type not in (tarfile.REGTYPE, tarfile.AREGTYPE, tarfile.DIRTYPE):
                    probs.add("ENTRY_NOT_REGULAR")
                    continue
                if set(m.pax_headers) - {"path"}:
                    probs.add("PAX_OR_GNU_HEADER_ABUSE")
                pp = path_problem(name)
                if pp:
                    probs.add(pp)
                    continue
                key = unicodedata.normalize("NFC", name).casefold()
                if key in seen:
                    probs.add("DUPLICATE_PATH")
                    continue
                seen.add(key)
                if m.isdir():
                    probs.add("PATH_NOT_ALLOWED")  # the packer writes no directory entries; none is accepted
                    continue
                if kind_of(name) is None and name not in MANIFEST_FILES:
                    probs.add("PATH_NOT_ALLOWED")
                    continue
                if m.size > lim["max_file_bytes"]:
                    probs.add("ENTRY_TOO_LARGE")
                    continue
                total += m.size
                if total > lim["max_total_bytes"]:
                    probs.add("ARCHIVE_TOO_LARGE")
                    break
                data = tf.extractfile(m).read(lim["max_file_bytes"] + 1)
                if len(data) != m.size:
                    probs.add("ARCHIVE_UNREADABLE")
                    continue
                files[name] = data
    except (tarfile.TarError, OSError, EOFError, ValueError):
        probs.add("ARCHIVE_UNREADABLE")
    return ({} if probs else files), sorted(probs)


# ------------------------------------------------------------------ verification
def _load(files, name):
    try:
        return json.loads(files[name].decode("utf-8"))
    except (KeyError, ValueError, UnicodeDecodeError):
        return None


def _structure_ok(m):
    def strs(d, keys):
        return isinstance(d, dict) and set(d) == set(keys) and all(isinstance(d[k], str) for k in keys)
    q = m.get("quality_gate")
    return (isinstance(m.get("updates"), list) and all(strs(u, ("update_id", "content_sha256")) for u in m["updates"])
            and isinstance(m.get("files"), list) and all(strs(f, ("path", "kind", "visibility")) for f in m["files"])
            and isinstance(m.get("delivery"), list) and all(strs(d, ("update_id", "repo_path", "archive_path")) for d in m["delivery"])
            and isinstance(q, dict) and isinstance(q.get("verdict"), str) and isinstance(q.get("reason_codes"), list)
            and all(isinstance(m.get(k), str) for k in ("repository", "target_commit", "run_id", "package", "trust_state",
                                                          "plan_sha256", "provenance_path", "provenance_manifest_sha256"))
            and (m.get("decision_sha256") is None or isinstance(m.get("decision_sha256"), str)))


def _allowed_shapes(uid, h8, package):
    """The repo paths a delivery set of one update may contain: its record, its site detail file, the shared index and its run state."""
    return (re.compile(r"^data/updates/%s/%s/data\.json$" % (re.escape(uid), h8)), re.compile(r"^data/site-data/updates/%s\.json$" % re.escape(uid)),
            re.compile(r"^evidence/runs/%s/%s/%s/[A-Za-z0-9._-]+$" % (re.escape(package), re.escape(uid), h8)))


def _delivery_problems(man, files, records, probs):
    """One delivery set per update. Each set is exactly the allowed shapes for that update_id and content_sha256, nothing of another update."""
    uids = {u["update_id"] for u in man["updates"]}
    listed = man["delivery"]
    keys = [(d["update_id"], d["repo_path"]) for d in listed]
    if len(set(keys)) != len(keys) or any(u not in uids for u, _ in keys):
        probs.add("DELIVERY_TARGET_MISMATCH")
    archived = {p for p in files if p.startswith("delivery/")}
    if {d["archive_path"] for d in listed} != archived or any(d["archive_path"] != _dpath(d["update_id"], d["repo_path"]) for d in listed):
        probs.add("DELIVERY_TARGET_MISMATCH")
    sets = {u: set() for u in uids}
    for u, rp in keys:
        if u in sets:
            sets[u].add(rp)
    bad = False
    for u, rps in sets.items():
        rec = records.get(u)
        h8 = (rec.get("content_sha256", "") if isinstance(rec, dict) else "")[:8]
        shapes = _allowed_shapes(u, h8, man["package"])
        for rp in rps:
            low = rp.lower()
            try:
                D._check_files({rp: b""})
            except D.DeliveryError:
                bad = True
                continue
            if any(low.startswith(f) for f in FORBIDDEN_TARGETS) or (rp != DR.SITE_INDEX_PATH and not any(rx.match(rp) for rx in shapes)):
                bad = True
    if bad:
        probs.add("DELIVERY_TARGET_MISMATCH")
    for uid, rec in records.items():
        h8 = rec.get("content_sha256", "")[:8]
        mine = sets.get(uid, set())
        want = {"data/updates/%s/%s/data.json" % (uid, h8), "data/site-data/updates/%s.json" % uid, DR.SITE_INDEX_PATH}
        if not want <= mine:
            probs.add("DELIVERY_TARGET_MISMATCH")
            continue
        delivered = _load(files, _dpath(uid, "data/updates/%s/%s/data.json" % (uid, h8)))
        expected = _merge_gated_files(rec, delivered)
        if expected is None or files.get(_dpath(uid, "data/updates/%s/%s/data.json" % (uid, h8))) != expected[0] \
                or files.get("run/records/%s.json" % uid) != DR._bytes(rec):
            probs.add("DELIVERY_TARGET_MISMATCH")
        detail = _load(files, _dpath(uid, "data/site-data/updates/%s.json" % uid))
        index = _load(files, _dpath(uid, DR.SITE_INDEX_PATH))
        items = [i for i in (index or {}).get("items", []) if isinstance(i, dict) and i.get("update_id") == uid] if isinstance(index, dict) else None
        if not isinstance(detail, dict) or not items or len(items) != 1 or (detail.get("record") or {}).get("update_id") != uid:
            probs.add("DELIVERY_TARGET_MISMATCH")
            continue
        # Option B: the PR_MERGE marker and the APPROVED / published state are written by delivery_run.build_files, never by the AI. Only
        # that exact deterministic output is accepted; any other marker or state in a delivered file is a human gate problem.
        for obj, want in ((detail, expected and expected[1]), (items[0], expected and expected[2])):
            if obj != want:
                probs.update(_marker_codes(obj) or {"DELIVERY_TARGET_MISMATCH"})


def _merge_gated_files(rec, delivered):
    """(record bytes, detail dict, index item) exactly as delivery_run.build_files writes them for the AI record rec, at the approval time
    that the delivered record names. None when that time is unreadable or the delivery code refuses rec."""
    try:
        at = parse_iso(delivered["approval"]["approved_at"])
        built = DR.build_files(rec, None, at)
        detail = json.loads(built["data/site-data/updates/%s.json" % rec["update_id"]].decode("utf-8"))
        item = json.loads(built[DR.SITE_INDEX_PATH].decode("utf-8"))["items"][0]
        return built[DR.record_path(rec)], detail, item
    except (KeyError, TypeError, ValueError, IndexError, D.DeliveryError):
        return None


def verify_handoff(archive_path, expect_repo_id, expect_commit, expect_run_id=None, expect_update_ids=None, expect_package=None,
                   out_dir=None, limits=None, expect_profile_sha256=None):
    """Deterministic verification. Returns a report dict; problems are sorted codes and expected failures never raise. With out_dir, the verified
    bytes are written there only when there is no problem (see extract_verified)."""
    probs = set()
    report = {"schema": REPORT_SCHEMA, "verdict": VERDICT_REJECTED, "problems": [], "write_gate": "BLOCKED", "publication_approval": "NONE",
              "note": CONSISTENCY_NOTE, "archive_sha256": None, "extracted": False}
    try:
        report["archive_sha256"] = _sha(_jbytes(archive_path))
    except OSError:
        pass
    commit = str(expect_commit or "").lower()
    if not TR.SHA_RE.match(commit) or not isinstance(expect_repo_id, int) or isinstance(expect_repo_id, bool):
        probs.add("BAD_PIN")
    if out_dir:
        if os.path.lexists(out_dir):
            probs.add("OUT_DIR_EXISTS")
        elif is_inside_git_repo(os.path.abspath(out_dir)):
            probs.add("OUT_DIR_IN_WORK_TREE")
    files, iprobs = inspect_archive(archive_path, limits)
    probs.update(iprobs)
    if not iprobs and "BAD_PIN" not in probs:
        _verify_files(files, expect_repo_id, commit, expect_run_id, expect_update_ids, expect_package, probs, report)
        if expect_profile_sha256 is not None:
            _profile_sha_problems(files, expect_profile_sha256, probs)
    report["problems"] = sorted(probs)
    if not probs:
        report["verdict"] = VERDICT_CONSISTENT
        report["file_count"] = len(files)
        if out_dir:
            try:
                extract_verified(files, out_dir)
                report["extracted"] = True
            except OSError:
                report["problems"], report["verdict"] = ["EXTRACT_FAILED"], VERDICT_REJECTED
    return report


def _profile_sha_problems(files, expected, probs):
    """The profile sha256 in the provenance manifest and in the trust record must both equal the value the human expects."""
    exp = str(expected).lower()
    prov, tr = _load(files, PROVENANCE_FILE), _load(files, "trust/trust-record.json")
    if not TR.SHA256_RE.match(exp) or not isinstance(prov, dict) or prov.get("profile_sha256") != exp \
            or (isinstance(tr, dict) and tr.get("profile_sha256") not in (None, exp)):
        probs.add("PROFILE_SHA256_MISMATCH")


def _verify_files(files, repo_id, commit, run_id, update_ids, package, probs, report):
    if MANIFEST_FILE not in files:
        probs.add("MANIFEST_MISSING")
        return
    man = _load(files, MANIFEST_FILE)
    if not isinstance(man, dict):
        probs.add("MANIFEST_UNREADABLE")
        return
    for k in MANIFEST_KEYS:
        if k not in man:
            probs.add("MISSING_FIELD")
    if set(man) - set(MANIFEST_KEYS):
        probs.add("UNKNOWN_FIELD")
    if man.get("schema") != MANIFEST_SCHEMA:
        probs.add("BAD_SCHEMA")
    if isinstance(man.get("manifest_sha256"), str):
        report["handoff_manifest_sha256"] = man["manifest_sha256"]  # binds later reports to this exact archive
    if isinstance(man.get("provenance_manifest_sha256"), str):
        report["provenance_manifest_sha256"] = man["provenance_manifest_sha256"]
    if "manifest_sha256" in man and man["manifest_sha256"] != TR._manifest_hash(man):
        probs.add("MANIFEST_HASH_MISMATCH")
    if "MISSING_FIELD" in probs or not _structure_ok(man):
        probs.add("MISSING_FIELD")
        return
    state = man["trust_state"]
    if state not in TR.TRUST_STATES or state not in PACK_TRUST_STATES:
        probs.add("UNKNOWN_TRUST_STATE")
    if man["repository"] != TR.TRACKER_SLUG or man["repo_numeric_id"] != repo_id or repo_id != TR.TRACKER_REPO_ID:
        probs.add("REPO_MISMATCH")
    if str(man["target_commit"]).lower() != commit:
        probs.add("COMMIT_MISMATCH")
    dual = _load(files, "run/dual-run-manifest.json") or {}
    prov = _load(files, PROVENANCE_FILE)
    if man["run_id"] != dual.get("dual_run_id") or (run_id is not None and man["run_id"] != run_id) \
            or (isinstance(prov, dict) and prov.get("run_id") != man["run_id"]):
        probs.add("RUN_ID_MISMATCH")
    summ = _load(files, "run/ingest-summary.json") or {}
    plan = _load(files, "run/plan.json")
    if (package is not None and man["package"] != package) or summ.get("package") != man["package"] \
            or not isinstance(plan, dict) or plan.get("package") != man["package"]:
        probs.add("PACKAGE_MISMATCH")
    # provenance: the existing contract, verified over the in-memory bytes
    arts = {p: b for p, b in files.items() if p not in MANIFEST_FILES}
    if not isinstance(prov, dict):
        probs.add("PROVENANCE_MISSING" if PROVENANCE_FILE not in files else "PROVENANCE_UNREADABLE")
    else:
        for c in TR.verify_provenance_manifest(prov, arts, commit, repo_id):
            probs.add("PROVENANCE_" + c)
        if prov.get("manifest_sha256") != man["provenance_manifest_sha256"]:
            probs.add("PROVENANCE_HASH_MISMATCH")
        if prov.get("trust_state") != state:
            probs.add("TRUST_STATE_MISMATCH")
        prov_paths = {a.get("path") for a in prov.get("artifacts", []) if isinstance(a, dict)}
        if prov_paths != set(arts):
            probs.add("UNREGISTERED_FILE" if set(arts) - prov_paths else "MISSING_FILE")
    tr = _load(files, "trust/trust-record.json")
    if not isinstance(tr, dict) or tr.get("trust_state") != state or tr.get("verdict") not in TR.READ_PASS \
            or (isinstance(prov, dict) and tr.get("verdict") != prov.get("read_verdict")):
        probs.add("TRUST_STATE_MISMATCH")
    # file registry
    paths = [f["path"] for f in man["files"]]
    if len(set(paths)) != len(paths):
        probs.add("DUPLICATE_PATH")
    if set(arts) - set(paths):
        probs.add("UNREGISTERED_FILE")
    if set(paths) - set(arts):
        probs.add("MISSING_FILE")
    for f in man["files"]:
        k = kind_of(f["path"])
        if k != f["kind"] or f["visibility"] != visibility_of(k):
            probs.add("KIND_MISMATCH")
    # updates and records
    ids = [u["update_id"] for u in man["updates"]]
    if len(set(ids)) != len(ids) or (update_ids is not None and set(ids) != set(update_ids)):
        probs.add("UPDATE_ID_MISMATCH")
    rec_ids = {p[len("run/records/"):-len(".json")] for p in files if p.startswith("run/records/")}
    if rec_ids != set(ids):
        probs.add("UPDATE_ID_MISMATCH")
    records = {}
    for u in man["updates"]:
        uid = u["update_id"]
        rec = _load(files, "run/records/%s.json" % uid)
        if not isinstance(rec, dict) or rec.get("update_id") != uid or rec.get("content_sha256") != u["content_sha256"]:
            probs.add("UPDATE_ID_MISMATCH")
            continue
        records[uid] = rec
        for tmpl, _k in _PER_UPDATE:
            if tmpl % uid not in files:
                probs.add("MISSING_FILE")
        probs.update(_marker_codes(rec))
    # plan, decision, gate
    if not isinstance(plan, dict) or RS.plan_sha256(plan) != man["plan_sha256"]:
        probs.add("PLAN_HASH_MISMATCH")
    dec = files.get("run/run-decision.json")
    if (dec is None) != (man["decision_sha256"] is None) or (dec is not None and _sha(dec) != man["decision_sha256"]):
        probs.add("DECISION_HASH_MISMATCH")
    gate = _load(files, "run/gate-result.json")
    q = man["quality_gate"]
    if not isinstance(gate, dict) or q != {"verdict": gate.get("verdict"), "reason_codes": list(gate.get("reason_codes") or [])}:
        probs.add("QUALITY_GATE_MISMATCH")
    if q["verdict"] not in GATE_OK or (isinstance(gate, dict) and gate.get("verdict") not in GATE_OK):
        probs.add("QUALITY_GATE_NOT_PASSED")
    _delivery_problems(man, files, records, probs)
    text = files.get("review/review-package.md", b"").decode("utf-8", "replace")
    for uid, rec in records.items():
        if PC.review_digest(rec) not in text or _sha(DR._bytes(rec)) not in text:
            probs.add("REVIEW_DIGEST_MISMATCH")


# ------------------------------------------------------------------ writing results
def _fsync_dir(path):
    fd = os.open(path, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def extract_verified(files, out_dir):
    """Write verified in-memory bytes to a NEW directory (mode 0700) outside any git work tree. Raises OSError (also for refusals).
    All-or-nothing: the files are written into a private temp directory next to out_dir (same parent, mode 0700, O_EXCL|O_NOFOLLOW, fsync) and
    only then renamed to out_dir, which is claimed with an exclusive mkdir first, so an out_dir created meanwhile is refused and never
    replaced. On any failure the temp directory (and an empty claimed out_dir) is removed; out_dir content that existed before is never touched.
    The parent is resolved once; every later step uses the resolved path. Limit: POSIX has no no-replace directory rename, so the claim
    by mkdir is what keeps the final rename from replacing someone else's directory."""
    out_dir = os.path.abspath(out_dir)
    if os.path.lexists(out_dir):
        raise FileExistsError("OUT_DIR_EXISTS")
    if is_inside_git_repo(out_dir):
        raise PermissionError("OUT_DIR_IN_WORK_TREE")
    seen = set()
    for rel in files:  # defence in depth: the same name rules as inspect_archive
        if path_problem(rel):
            raise OSError("UNSAFE_NAME")
        key = unicodedata.normalize("NFC", rel).casefold()
        if key in seen:
            raise OSError("DUPLICATE_PATH")
        seen.add(key)
    os.makedirs(os.path.dirname(out_dir), exist_ok=True)
    parent = os.path.realpath(os.path.dirname(out_dir))
    if is_inside_git_repo(parent):
        raise PermissionError("OUT_DIR_IN_WORK_TREE")
    final = os.path.join(parent, os.path.basename(out_dir))
    tmp = tempfile.mkdtemp(prefix=".%s.tmp-" % os.path.basename(out_dir), dir=parent)
    claimed = False
    try:
        flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_NOFOLLOW", 0)
        dirs = {tmp}
        for rel in sorted(files):
            cur = tmp
            parts = rel.split("/")
            for part in parts[:-1]:
                cur = os.path.join(cur, part)
                if not os.path.lexists(cur):
                    os.mkdir(cur, 0o700)
                if stat.S_ISLNK(os.lstat(cur).st_mode) or not os.path.isdir(cur):
                    raise OSError("UNSAFE_COMPONENT")
                dirs.add(cur)
            fd = os.open(os.path.join(cur, parts[-1]), flags, 0o600)
            with os.fdopen(fd, "wb") as f:
                f.write(files[rel])
                f.flush()
                os.fsync(f.fileno())
        for d in sorted(dirs, key=len, reverse=True):
            _fsync_dir(d)
        os.mkdir(final, 0o700)  # exclusive claim: FileExistsError when out_dir appeared meanwhile
        claimed = True
        os.rename(tmp, final)
        claimed = False
        _fsync_dir(parent)
    except BaseException:
        if claimed:
            try:
                os.rmdir(final)  # only ever our own, still empty claim
            except OSError:
                pass
        if os.path.isdir(tmp) and not os.path.islink(tmp):
            shutil.rmtree(tmp, ignore_errors=True)  # the temp directory only; rmtree does not follow symlinks
        raise


def write_new_file(path, data, mode=0o600):
    """Create a new file; refuse an existing one and any location inside a git work tree. Atomic: temp file in the same directory, then link."""
    path = os.path.abspath(path)
    if os.path.lexists(path):
        raise FileExistsError("EXISTS")
    d = os.path.dirname(path)
    os.makedirs(d, exist_ok=True)
    tmp = os.path.join(d, ".tmp-%d-%s" % (os.getpid(), _sha(data)[:12]))
    fd = os.open(tmp, os.O_CREAT | os.O_EXCL | os.O_WRONLY, mode)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.link(tmp, path)  # fails when path appeared meanwhile: never overwrites
    finally:
        os.unlink(tmp)
