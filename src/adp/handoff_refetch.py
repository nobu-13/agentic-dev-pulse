"""Independent refetch of the primary sources on the human Mac (WP-OPS-05.5, Stage 2).

Input: the directory written by a successful `handoff-verify --out-dir` (verified bytes of the Human Review Package). The gateway that
produced the package is NOT trusted here. Every primary source named by the package is read again through the existing read-only adapters
(adapters.GhApiClient is GET only, adapters.EndpointGuard allows registry endpoints only) and compared with what the package claims.

Per update the checks are:
  CHANGELOG_REBUILD   input_manifest.rebuild_bundle: pinned file, blob SHA, extraction, generator, bundle hash; the rebuilt bundle hash must
                      equal both the manifest value and the hash of run/analysis-input/<uid>.json in the archive.
  TAG_COMMIT          the tag of identity.version points to analysis_target.changelog.commit_sha.
  RELEASE_METADATA    the Release (or tag) metadata hash recomputed by the collection adapter equals analysis_target.release_metadata.content_sha256.
  EVIDENCE_REFS       pinning.verify_detail with the file read at the pinned commit: line, line hash, quote, blob SHA and range hash.
  REFERENCE_URLS      every git evidence permalink parses (pinning.parse_permalink, offline) to the repo, commit and path of its reference.
  CONTENT_SHA256      record content_sha256 equals the handoff manifest entry, the input manifest and the bundle candidate.
  EVIDENCE_ASSOCIATION every claim evidence ref id exists in evidence_references (dual.final_claim_refs is the final-claim form of this).

Result classes. MATCH. NON_ESSENTIAL differences (fetch time, transport hash, HTTP status) are reported as info and never fail a check.
CONTENT_MISMATCH is a real difference (blob SHA, hash, range, tag commit, quote, permalink, claim link) and needs a human decision.
FETCH_FAILED and NOT_CHECKED mean the check could not be done. Overall INDEPENDENTLY_MATCHED needs every check of every update to MATCH.

Guarantee scope of the report. The report is unsigned JSON. Its hash binding (handoff_manifest_sha256) detects an accidental mismatch of files
only. Someone who can write the verified directory and the reports can forge all of them, and nothing in this module can tell. Independent
verification means re-running handoff-verify and handoff-refetch yourself on the trusted Mac and confirming the result as a human.
report_problems() recomputes everything it can from the report body (never the 'overall' field) and compares it with the manifest; that
catches wrong, partial, duplicated or hand-edited reports, not a consistent forgery.

What this does not do: it never re-analyzes, never replaces evidence, never rewrites an archived file or the original trust provenance
and never promotes trust_state. The report is a separate file. A match shows that two fetch paths agree. It does not prove that the human
environment is authentic: the API endpoint stays NOT_VERIFIABLE and the Write Gate is not touched by anything here.
"""
import hashlib
import json
import os
import re
import stat

from . import adapters as A
from . import dual as DU
from . import agentic as AG
from . import delivery as D
from . import handoff as HO
from . import input_manifest as IM
from . import pinning as PIN
from . import trust as TR
from .util import iso, utc_now

REPORT_SCHEMA = "adp-independent-verification/v1"
MATCH, CONTENT_MISMATCH, FETCH_FAILED, NOT_CHECKED = "MATCH", "CONTENT_MISMATCH", "FETCH_FAILED", "NOT_CHECKED"
OVERALL_MATCHED, OVERALL_DECISION, OVERALL_NOT_VERIFIED = "INDEPENDENTLY_MATCHED", "HUMAN_DECISION_REQUIRED", "NOT_VERIFIED"
OVERALL_PARTIAL = "PARTIAL"  # every covered check matched, but not every update of the manifest was refetched
CHECKS = ("CHANGELOG_REBUILD", "TAG_COMMIT", "RELEASE_METADATA", "EVIDENCE_REFS", "REFERENCE_URLS", "CONTENT_SHA256", "EVIDENCE_ASSOCIATION")
API_ENDPOINT = "NOT_VERIFIABLE (operator environment, not proven by code)"
MATCH_NOTE = ("A match shows agreement between two fetch paths. It does not show that the human environment is authentic, and it is not a "
              "publication approval or a Write Gate pass.")
NON_ESSENTIAL = "NON_ESSENTIAL"
EVIDENCE_MATCHED = ("MATCH", "NON_GIT")
# ManifestError codes that mean the check itself could not run in this environment (not a difference in the primary source).
_NOT_CHECKABLE = ("GENERATOR_VERSION_MISMATCH", "SERIALIZATION_MISMATCH")
_FETCH_ERRORS = (A.AdapterError, PIN.PinError, OSError, ValueError, KeyError, TypeError)
_CANONICAL_API = ("https://api.github.com", "https://api.github.com/")


class RefetchError(Exception):
    def __init__(self, code, detail=""):
        super().__init__(code + (": " + detail if detail else ""))
        self.code, self.detail = code, detail


def environment_problems(env=None):
    """Fail-closed heuristics, not proof. Only presence and equality are examined, values are never returned or printed."""
    env = os.environ if env is None else env
    probs = []
    host = env.get("GH_HOST")
    if host is not None and host.strip() != "github.com":
        probs.append("GH_HOST")
    if env.get("GH_ENTERPRISE_TOKEN"):
        probs.append("GH_ENTERPRISE_TOKEN")
    for name in ("GITHUB_API_URL", "GH_API_URL"):
        v = env.get(name)
        if v is not None and v.strip() not in _CANONICAL_API:
            probs.append(name)
    if env.get(D.WRITE_ENV) == "1":
        probs.append(D.WRITE_ENV)
    return probs


# ------------------------------------------------------------------------------------------------- verified directory
def load_verified(verified_dir):
    """({archive path: bytes}, manifest, problems). Reads the files of a handoff-verify extraction (symlinks refused) and re-runs the offline
    consistency check over exactly these bytes, pinned to the values the manifest itself names. problems is a sorted list of codes."""
    files, root = {}, os.path.abspath(verified_dir)
    if not os.path.isdir(root) or os.path.islink(root):
        raise RefetchError("VERIFIED_DIR_UNREADABLE")
    for d, dirs, fs in os.walk(root, followlinks=False):
        for n in dirs + fs:
            if stat.S_ISLNK(os.lstat(os.path.join(d, n)).st_mode):
                raise RefetchError("VERIFIED_DIR_UNSAFE", "symbolic link")
        for n in fs:
            full = os.path.join(d, n)
            rel = os.path.relpath(full, root).replace(os.sep, "/")
            try:
                with open(full, "rb") as f:
                    files[rel] = f.read()
            except OSError:
                raise RefetchError("VERIFIED_DIR_UNREADABLE", rel)
    try:
        man = json.loads(files[HO.MANIFEST_FILE].decode("utf-8"))
        if not isinstance(man, dict) or not isinstance(man.get("manifest_sha256"), str):
            raise ValueError
    except (KeyError, ValueError, UnicodeDecodeError):
        raise RefetchError("VERIFIED_DIR_NO_MANIFEST")
    probs = set()
    report = {}
    try:
        HO._verify_files(files, man.get("repo_numeric_id"), str(man.get("target_commit", "")).lower(), None, None, None, probs, report)
    except (KeyError, TypeError, ValueError, AttributeError):
        probs.add("MISSING_FIELD")
    return files, man, sorted(probs)


# ------------------------------------------------------------------------------------------------- helpers
def _res(status, code=None, detail="", info=None, items=None):
    out = {"status": status, "code": code, "detail": detail[:200], "info": info or []}
    if items is not None:
        out["items"] = items
    return out


def _info(field, detail):
    return {"class": NON_ESSENTIAL, "field": field, "detail": detail[:160]}


def _load_json(files, name):
    try:
        return json.loads(files[name].decode("utf-8"))
    except (KeyError, ValueError, UnicodeDecodeError):
        return None


def _changelog_source(reg, cfg, manifest=None):
    if manifest:
        try:
            return reg.get(manifest["analysis_target"]["changelog"]["source_id"])
        except (KeyError, TypeError, ValueError):
            pass
    repo, path = cfg["repository"], cfg.get("changelog_file", "CHANGELOG.md")
    want = "repos/%s/contents/%s" % (repo, path)
    return next((s for s in reg.sources(cfg.get("id")) if want in s["endpoints"]), None)


class _Cache:
    """One adapter fetch per source id per run."""

    def __init__(self, client, reg):
        self.client, self.reg, self.done = client, reg, {}

    def candidates(self, source_id):
        if source_id not in self.done:
            res = A.GitHubAdapter(self.client).fetch(self.reg.get(source_id))
            self.done[source_id] = res
        return self.done[source_id]


def _check_rebuild(uid, files, inp_man, client, reg, cfg, gate_cfg, now):
    if inp_man is None:
        return _res(NOT_CHECKED, "INPUT_MANIFEST_MISSING", "no input manifest in the archive: the bundle basis cannot be rebuilt")
    if (inp_man.get("identity") or {}).get("update_id") != uid:
        return _res(CONTENT_MISMATCH, "MANIFEST_IDENTITY", "input manifest names another update")
    bundle_bytes = files.get("run/analysis-input/%s.json" % uid)
    try:
        archived = AG.input_sha256(json.loads(bundle_bytes.decode("utf-8")))
    except (AttributeError, ValueError, UnicodeDecodeError, KeyError, TypeError):
        return _res(CONTENT_MISMATCH, "INPUT_BUNDLE_UNREADABLE", "analysis input bundle in the archive is unreadable")
    try:
        _bundle, rep = IM.rebuild_bundle(inp_man, client, reg, cfg, gate_cfg, now)
    except IM.ManifestError as e:
        if e.code == "PINNED_FETCH_REFUSED":
            return _res(FETCH_FAILED, e.code, str(e))
        if e.code in _NOT_CHECKABLE:
            return _res(NOT_CHECKED, e.code, str(e))
        return _res(CONTENT_MISMATCH, e.code, str(e))
    except _FETCH_ERRORS as e:
        return _res(FETCH_FAILED, getattr(e, "message_code", None) or type(e).__name__, "pinned file could not be read")
    got = rep["rebuilt_input_bundle_sha256"]
    info = []
    of = inp_man["original_fetch"]["fetched_at"]
    info.append(_info("fetched_at", "original %s, rebuild %s" % (of, rep["rebuild"]["rebuilt_at"])))
    if rep["rebuild"]["rebuild_fetch_http_status"] != inp_man["analysis_target"]["changelog"]["original_http_status"]:
        info.append(_info("http_status", "original %s, rebuild %s" % (inp_man["analysis_target"]["changelog"]["original_http_status"],
                                                                      rep["rebuild"]["rebuild_fetch_http_status"])))
    if got != archived or got != inp_man["input_bundle_sha256"]:
        return _res(CONTENT_MISMATCH, "INPUT_BUNDLE_HASH_MISMATCH", "rebuilt bundle hash differs from the archived bundle or the manifest", info)
    return _res(MATCH, None, "bundle hash %s reproduced from the pinned commit" % got[:12], info)


def _check_tag(inp_man, cfg, reg, cache):
    if inp_man is None:
        return _res(NOT_CHECKED, "INPUT_MANIFEST_MISSING", "the pinned commit is not known without the input manifest")
    version, want = inp_man["identity"]["version"], inp_man["analysis_target"]["changelog"]["commit_sha"]
    tag_sources = [s for s in reg.sources(cfg.get("id")) if any(A._path_only(e).endswith("/tags") for e in s["endpoints"])]
    if not tag_sources:
        return _res(NOT_CHECKED, "TAG_SOURCE_MISSING", "the registry has no tags source for the package")
    complete, found = True, []
    try:
        for s in tag_sources:
            res = cache.candidates(s["source_id"])
            complete = complete and res.scope == "COMPLETE_HISTORY"
            found += [c for c in res.candidates if c.kind == "tag" and c.version == version]
    except _FETCH_ERRORS as e:
        return _res(FETCH_FAILED, getattr(e, "message_code", None) or type(e).__name__, "tags could not be read")
    if not found:
        return _res(CONTENT_MISMATCH if complete else NOT_CHECKED, "TAG_NOT_FOUND" if complete else "TAG_LIST_INCOMPLETE",
                    "tag %s not found in the tags source" % version)
    if any(c.commit_sha != want for c in found):
        return _res(CONTENT_MISMATCH, "TAG_COMMIT_MISMATCH", "tag %s does not point to the commit the analysis used" % version)
    return _res(MATCH, None, "tag %s points to %s" % (version, want[:12]))


def _check_release_meta(uid, inp_man, reg, cache):
    if inp_man is None:
        return _res(NOT_CHECKED, "INPUT_MANIFEST_MISSING", "no input manifest in the archive")
    rm = inp_man["analysis_target"]["release_metadata"]
    cands, info = [], []
    try:
        for sid in rm["source_ids"]:
            cands += [c for c in cache.candidates(sid).candidates if c.update_id == uid]
    except _FETCH_ERRORS as e:
        return _res(FETCH_FAILED, getattr(e, "message_code", None) or type(e).__name__, "release metadata could not be read")
    if not cands:
        return _res(CONTENT_MISMATCH, "RELEASE_NOT_FOUND", "no Release or tag metadata for %s in its source" % uid)
    if any(c.content_sha256 != rm["content_sha256"] for c in cands):
        return _res(CONTENT_MISMATCH, "RELEASE_METADATA_HASH_MISMATCH", "metadata hash differs from the manifest")
    if any(c.raw_sha256 != inp_man["bundle_inputs"]["transport"]["transport_response_sha256"] for c in cands):
        info.append(_info("transport_response_sha256", "list page bytes differ (other entries on the page); not an analysis target hash"))
    return _res(MATCH, None, "metadata hash %s reproduced" % rm["content_sha256"][:12], info)


def _check_evidence(rec, inp_man, client, reg, cfg):
    src = _changelog_source(reg, cfg, inp_man)
    if src is None:
        return _res(NOT_CHECKED, "NO_SOURCE", "no eligible git-files source for the package")
    repo = (inp_man or {}).get("identity", {}).get("repository") or cfg["repository"]
    default_pin = ((inp_man or {}).get("analysis_target", {}).get("changelog") or {}).get("commit_sha")
    cache = {}

    def read_file(commit, path):
        if (commit, path) not in cache:
            pf = PIN.fetch_pinned_file(client, src, repo, path, commit, cfg.get("supplement_path_prefixes", []), cfg.get("supplement_paths", []))
            cache[(commit, path)] = (pf.lines, pf.blob_sha)
        return cache[(commit, path)]

    try:
        results = PIN.verify_detail(rec, lambda _uid, _ref: default_pin, read_file, repo)
    except _FETCH_ERRORS as e:
        return _res(FETCH_FAILED, type(e).__name__, "evidence verification could not run")
    items = [{"ref_id": r.get("ref_id"), "status": r["status"]} for r in results]
    bad = [r for r in results if r["status"] not in EVIDENCE_MATCHED]
    if not bad:
        return _res(MATCH, None, "%d reference(s) match at the pinned commit" % len(results), items=items)
    content = [r for r in bad if r["status"] not in ("FETCH_FAILED", "NO_PIN")]
    if content:
        return _res(CONTENT_MISMATCH, content[0]["status"], "%d reference(s) differ from the source (first: %s %s)" % (
            len(content), content[0].get("ref_id"), content[0]["status"]), items=items)
    first = bad[0]
    return _res(FETCH_FAILED if first["status"] == "FETCH_FAILED" else NOT_CHECKED, first["status"], "reference %s: %s" % (
        first.get("ref_id"), first["status"]), items=items)


def _check_urls(rec, inp_man):
    default_pin = ((inp_man or {}).get("analysis_target", {}).get("changelog") or {}).get("commit_sha")
    bad = []
    for ref in rec.get("evidence_references") or []:
        path = PIN.reference_path(ref)
        if path is None:
            continue
        got = PIN.parse_permalink(ref.get("url"))
        repo = ref.get("repo")
        commit = ref.get("source_commit_sha") or default_pin
        if got is None or (repo and got[0] != repo) or got[1] != commit or got[2] != path:
            bad.append(ref.get("ref_id"))
    if bad:
        return _res(CONTENT_MISMATCH, "PERMALINK_MISMATCH", "permalink differs from repo, commit or path of reference(s) %s" % ",".join(map(str, bad[:5])))
    return _res(MATCH, None, "permalinks agree with their references")


def _check_content_hash(uid, rec, man, inp_man, files):
    want = next((u["content_sha256"] for u in man["updates"] if u["update_id"] == uid), None)
    values = {"record": rec.get("content_sha256"), "handoff_manifest": want}
    if inp_man is not None:
        values["input_manifest_release_metadata"] = inp_man["analysis_target"]["release_metadata"]["content_sha256"]
        values["input_manifest_candidate"] = inp_man["bundle_inputs"]["candidate"]["content_sha256"]
    bundle = _load_json(files, "run/analysis-input/%s.json" % uid)
    if isinstance(bundle, dict) and isinstance(bundle.get("candidate"), dict):
        values["bundle_candidate"] = bundle["candidate"].get("content_sha256")
    if len({str(v) for v in values.values()}) != 1 or not rec.get("content_sha256"):
        return _res(CONTENT_MISMATCH, "CONTENT_SHA256_MISMATCH", "content_sha256 differs between %s" % ", ".join(
            k for k, v in values.items() if v != values["record"]) or "record and manifest")
    return _res(MATCH, None, "content_sha256 %s agrees" % rec["content_sha256"][:12])


def _check_association(uid, rec, files):
    ids = [r.get("ref_id") for r in rec.get("evidence_references") or []]
    known, bad = set(ids), []
    if len(known) != len(ids):
        bad.append("duplicate ref_id")
    for c in rec.get("claims") or []:
        for rid in c.get("evidence_refs") or []:
            if rid not in known:
                bad.append("%s:%s" % (c.get("claim_id"), rid))
    for r in rec.get("evidence_references") or []:
        if r.get("update_id") not in (None, uid):
            bad.append("%s:update_id" % r.get("ref_id"))
    final = _load_json(files, "run/integration-output/%s.json" % uid)
    if isinstance(final, dict) and isinstance(final.get("final_output"), dict):
        try:
            for fld, lst in final["final_output"].get("fields", {}).items():
                for i in range(len(lst)):
                    for rid in DU.final_claim_refs(final["final_output"], "%s-%d" % (fld.replace("_", "-"), i + 1)):
                        if rid not in known:
                            bad.append("final:%s-%d:%s" % (fld, i + 1, rid))
        except (KeyError, TypeError, ValueError, IndexError):
            pass  # the final form is validated by the Quality Gate; the record claims above are authoritative here
    if bad:
        return _res(CONTENT_MISMATCH, "EVIDENCE_LINK_MISMATCH", "claim evidence not found in evidence_references: %s" % ", ".join(bad[:5]))
    return _res(MATCH, None, "every claim evidence ref id exists")


def overall_of(updates):
    statuses = [c["status"] for u in updates for c in u["checks"].values()]
    if not statuses:
        return OVERALL_NOT_VERIFIED
    if CONTENT_MISMATCH in statuses:
        return OVERALL_DECISION
    if any(s in (FETCH_FAILED, NOT_CHECKED) for s in statuses):
        return OVERALL_NOT_VERIFIED
    return OVERALL_MATCHED


def _counts_of(updates):
    counts = {}
    for u in updates:
        for c in u["checks"].values():
            counts[c["status"]] = counts.get(c["status"], 0) + 1
    return counts


def report_problems(report, man):
    """[(code, detail)] for a refetch report checked against the manifest of the verified directory. Codes: REPORT_BINDING (the report does not
    describe this archive or contradicts itself) and HUMAN_DECISION_REQUIRED (the report is consistent but not a full match). An empty list means
    only: the report body is well formed, covers exactly the manifest updates, every check is MATCH, and the header fields are as expected.
    The 'overall' and 'counts' fields are never trusted, they are recomputed from the checks. Unsigned reports can still be forged as a whole."""
    out = []

    def bind(detail):
        out.append(("REPORT_BINDING", detail))

    if not isinstance(report, dict):
        return [("REPORT_BINDING", "not an independent verification report")]
    for key, want in (("schema", REPORT_SCHEMA), ("api_endpoint", API_ENDPOINT), ("write_gate", "BLOCKED"), ("publication_approval", "NONE")):
        if report.get(key) != want:
            bind("report field %s is not the expected value" % key)
    for key in ("package", "run_id", "target_commit"):
        if report.get(key) != man.get(key):
            bind("report %s differs from the manifest" % key)
    ups = report.get("updates")
    if not isinstance(ups, list) or not all(isinstance(u, dict) and isinstance(u.get("update_id"), str) and isinstance(u.get("checks"), dict) for u in ups):
        bind("report updates are malformed")
        return out
    ids, want_ids = [u["update_id"] for u in ups], [u["update_id"] for u in man["updates"]]
    if len(set(ids)) != len(ids):
        bind("a report update_id is duplicated")
    if set(ids) - set(want_ids):
        bind("report names %d update_id(s) that are not in the manifest" % len(set(ids) - set(want_ids)))
    well_formed = True
    for u in ups:
        if set(u["checks"]) != set(CHECKS) or not all(isinstance(c, dict) and c.get("status") in (MATCH, CONTENT_MISMATCH, FETCH_FAILED, NOT_CHECKED)
                                                       for c in u["checks"].values()):
            bind("checks of %s are not exactly the expected set with known statuses" % u["update_id"][:60])
            well_formed = False
    if not well_formed:
        return out
    missing = set(want_ids) - set(ids)
    recomputed = overall_of(ups)
    if recomputed == OVERALL_MATCHED and missing:
        recomputed = OVERALL_PARTIAL
    if report.get("counts") != _counts_of(ups):
        bind("report counts do not equal the counts of its checks")
    if report.get("overall") == OVERALL_MATCHED and recomputed != OVERALL_MATCHED:
        bind("report says %s but its checks give %s" % (OVERALL_MATCHED, recomputed))
    if report.get("overall") != OVERALL_MATCHED:
        out.append(("HUMAN_DECISION_REQUIRED", "independent refetch overall is %s" % str(report.get("overall"))[:40]))
    if missing:
        out.append(("HUMAN_DECISION_REQUIRED", "partial refetch: %d update(s) of the manifest are not covered" % len(missing)))
    elif recomputed != OVERALL_MATCHED:
        out.append(("HUMAN_DECISION_REQUIRED", "recomputed overall of the checks is %s" % recomputed))
    return out


def independent_refetch(verified_dir, client, reg, cfg, gate_cfg, now=None, environment_label=None, update_ids=None):
    """Report dict (adp-independent-verification/v1). Reads files of the verified directory and the primary sources only. Raises RefetchError
    when the directory is not a consistent handoff extraction (nothing is fetched then)."""
    now = now or utc_now()
    files, man, probs = load_verified(verified_dir)
    if probs:
        raise RefetchError("VERIFIED_DIR_INCONSISTENT", ",".join(probs[:8]))
    if cfg.get("id") != man["package"]:
        raise RefetchError("PACKAGE_MISMATCH")
    prov = _load_json(files, HO.PROVENANCE_FILE) or {}
    cache = _Cache(client, reg)
    updates = []
    for u in man["updates"]:
        uid = u["update_id"]
        if update_ids is not None and uid not in update_ids:
            continue
        rec = _load_json(files, "run/records/%s.json" % uid)
        raw_im = files.get("run/input-manifests/%s.input-manifest.json" % uid)
        inp_man = _load_json(files, "run/input-manifests/%s.input-manifest.json" % uid) if raw_im is not None else None
        if raw_im is not None and not isinstance(inp_man, dict):
            raise RefetchError("VERIFIED_DIR_INCONSISTENT", "input manifest of %s unreadable" % uid)
        checks = {
            "CHANGELOG_REBUILD": _check_rebuild(uid, files, inp_man, client, reg, cfg, gate_cfg, now),
            "TAG_COMMIT": _check_tag(inp_man, cfg, reg, cache),
            "RELEASE_METADATA": _check_release_meta(uid, inp_man, reg, cache),
            "EVIDENCE_REFS": _check_evidence(rec, inp_man, client, reg, cfg),
            "REFERENCE_URLS": _check_urls(rec, inp_man),
            "CONTENT_SHA256": _check_content_hash(uid, rec, man, inp_man, files),
            "EVIDENCE_ASSOCIATION": _check_association(uid, rec, files),
        }
        updates.append({"update_id": uid, "checks": checks})
    counts = _counts_of(updates)
    overall = overall_of(updates)
    if overall == OVERALL_MATCHED and len(updates) < len(man["updates"]):
        overall = OVERALL_PARTIAL  # a partial refetch is never an overall success
    return {"schema": REPORT_SCHEMA, "handoff_manifest_sha256": man["manifest_sha256"],
            "provenance_manifest_sha256": man["provenance_manifest_sha256"], "original_trust_state": man["trust_state"],
            "original_provenance_trust_state": prov.get("trust_state"), "package": man["package"], "run_id": man["run_id"],
            "target_commit": man["target_commit"], "overall": overall, "counts": counts, "updates": updates,
            "refetched_at": iso(now), "api_endpoint": API_ENDPOINT,
            "environment_claim": {"label": environment_label, "status": "REPORTED"},
            "write_gate": "BLOCKED", "publication_approval": "NONE", "note": MATCH_NOTE}


def report_bound_to(report, manifest_sha256):
    return isinstance(report, dict) and report.get("handoff_manifest_sha256") == manifest_sha256


def files_dir_client(files_dir):
    """Offline test seam: contents/<path>?ref=<commit> is read from <DIR>/<commit>/<path>, any other GET from <DIR>/api/<path with / as __>.json."""
    import base64

    class _Client:
        def get(self, endpoint):
            ep, _, q = endpoint.partition("?ref=")
            ep = ep.split("?")[0]
            try:
                if "/contents/" in ep:
                    path = ep.split("/contents/", 1)[1]
                    with open(os.path.join(files_dir, q, path), "rb") as f:
                        raw = f.read()
                    body = json.dumps({"path": path, "html_url": "https://github.com/x/y/blob/main/" + path, "encoding": "base64",
                                       "sha": PIN.git_blob_sha(raw), "content": base64.b64encode(raw).decode()}).encode()
                else:
                    with open(os.path.join(files_dir, "api", ep.replace("/", "__") + ".json"), "rb") as f:
                        body = f.read()
            except OSError:
                raise A.AdapterError("HTTP_ERROR", "HTTP_404", 404)
            return A.Response(200, body)

    return _Client()


def sha256_file(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()
