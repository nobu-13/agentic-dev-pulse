"""Integrity contract checks for POC-07C-2 (PoC only, standard library only).

Implements structure/semantic validation of adp-evidence/v1, adp-manifest/v1, adp-validation-result/v1,
adp-contract/v1 and the structure of adp-anchor/v1, plus overall-result derivation and synthetic data
generation. Everything here works on in-memory bytes: no filesystem inspection of artifacts (C-3),
no GitHub access (C-5), no anchor authenticity verification (C-4).

Every public check returns a Report. Fail closed: a check that was not executed is NOT_VERIFIED, an
unexpected exception becomes FAILED (internal.exception), and only a report with every record PASSED is accepted.
"""
import json
import os
import re
import unicodedata
import urllib.parse
from collections import Counter
from datetime import timedelta

import strict as S

HERE = os.path.dirname(os.path.abspath(__file__))
SCHEMA_DIR = os.path.join(HERE, "schemas")
CONTRACT_PATH = os.path.join(HERE, "contract", "integrity-contract.poc.json")
CLOCK_SKEW = timedelta(seconds=300)
RESULTS = ("PASSED", "FAILED", "NOT_VERIFIED")
STAGES = ("S1", "S2", "S3", "S4", "S5", "S6", "S7")
SAMPLE_RUN_ID = "20000101T000000Z-00000000"

# PoC provisional limits (POC-07C-2-R1). Not production values. Per-file and file-count ceilings are also
# embedded in the schemas (maximum / maxItems) and cap what a contract may declare.
LIMITS = {"json_bytes": S.MAX_JSON_BYTES, "json_depth": S.MAX_JSON_DEPTH, "int_digits": S.MAX_NUMBER_DIGITS,
          "files": 20, "file_bytes": 1048576, "total_bytes": 20971520}

# Check-ID catalogue. S1 and S2 are implemented here. S3..S7 IDs are a structural catalogue only, used to
# validate Validation Result records; the checks themselves are not implemented in POC-07C-2.
STAGE_ADDS = {
    "S1": ["json.strict", "schema.lint", "schema.evidence", "evidence.run_id", "evidence.base_commit",
           "evidence.datetimes", "evidence.semantics"],
    "S2": ["manifest.present", "manifest.json_strict", "schema.manifest", "manifest.run_id",
           "manifest.base_commit", "manifest.contract_hash", "manifest.datetime", "manifest.no_self_reference",
           "manifest.paths", "manifest.no_duplicates", "manifest.limits", "manifest.kind_matches_contract",
           "sets.required_present", "sets.allowed_only", "sets.local_equal", "files.hash_size",
           "files.evidence_bound"],
    "S3": ["main.matches_base", "payload.matches_transport_anchor"],
    "S4": ["github.api_complete", "github.ancestry", "github.changeset", "github.tree_entries",
           "github.blob_hashes", "anchor.transport_head_bound"],
    "S5": ["github.head_unchanged", "main.matches_base_before_pr"],
    "S6": ["verifier.base_pinned", "review.head_bound"],
    "S7": ["merge.head_matches_reviewed", "merge.blobs_match", "merge.changeset"],
}


def required_checks(stage):
    out = []
    for s in STAGES:
        out.extend(STAGE_ADDS[s])
        if s == stage:
            return out
    raise ValueError("unknown stage %r" % (stage,))


# ------------------------------------------------------------------ report

class Rec:
    __slots__ = ("id", "result", "detail", "codes")

    def __init__(self, cid, result, detail, codes):
        self.id, self.result, self.detail, self.codes = cid, result, detail[:300], tuple(codes)


class Report:
    def __init__(self):
        self.records = []
        self._ids = set()

    def _add(self, cid, result, detail, codes):
        if cid in self._ids:
            raise RuntimeError("verifier bug: check id recorded twice: %s" % cid)
        self._ids.add(cid)
        self.records.append(Rec(cid, result, detail, codes))

    def ok(self, cid, detail=""):
        self._add(cid, "PASSED", detail, ())

    def fail(self, cid, codes, detail=""):
        self._add(cid, "FAILED", detail, [codes] if isinstance(codes, str) else list(codes))

    def skip(self, cid, why):
        self._add(cid, "NOT_VERIFIED", "not executed: " + why, ("skipped",))

    def has(self, cid):
        return cid in self._ids

    def complete(self, required):
        for cid in required:
            if cid not in self._ids:
                self.skip(cid, "prerequisite failed or check not reached")

    @property
    def accepted(self):
        return bool(self.records) and all(r.result == "PASSED" for r in self.records)

    def codes(self):
        return {c for r in self.records if r.result == "FAILED" for c in r.codes}

    def failed_ids(self):
        return [r.id for r in self.records if r.result == "FAILED"]

    def checks(self, required):
        by = {r.id: r for r in self.records}
        order = [i for i in required if i in by] + [r.id for r in self.records if r.id not in required]
        return [{"id": i, "result": by[i].result, "detail": by[i].detail} for i in order]


def _fmt_errs(errs):
    return "; ".join("%s %s" % e for e in errs[:4])[:300]


def _load(rep, cid, data):
    try:
        obj = S.load_json_bytes(data)
    except S.StrictError as e:
        rep.fail(cid, e.code, e.detail)
        return None
    rep.ok(cid)
    return obj


_VALIDATORS = {}


def get_validator(name):
    if name not in _VALIDATORS:
        schema = S.load_schema_file(os.path.join(SCHEMA_DIR, "adp-%s-v1.schema.json" % name))
        _VALIDATORS[name] = S.StrictValidator(schema)
    return _VALIDATORS[name]


def _schema_step(rep, cid, name, obj):
    v = get_validator(name)
    if v.lint_errors:
        rep.fail(cid, "schema.lint", "; ".join(v.lint_errors[:3]))
        return False
    errs = v.validate_strict(obj)
    if errs:
        rep.fail(cid, "schema.invalid", _fmt_errs(errs))
        return False
    return True


# ------------------------------------------------------------------ paths and contract

_PATH_RE = re.compile(r"[A-Za-z0-9._-]+(/[A-Za-z0-9._-]+)*")


def path_problem(p):
    if not isinstance(p, str) or not p:
        return "empty or not a string"
    if len(p) > 200:
        return "longer than 200"
    if not _PATH_RE.fullmatch(p):
        return "characters or structure outside the allow-list"
    for comp in p.split("/"):
        if comp in (".", "..") or comp.casefold() == ".git":
            return "forbidden path component %r" % comp
    return None


def norm_key(p):
    return unicodedata.normalize("NFC", p).casefold()


def expand_template(template, run_id):
    S.parse_run_id(run_id)  # raises StrictError(run_id.invalid): never substitute an unvalidated value
    if template.count("{run_id}") != 1:
        raise S.StrictError("contract.template_invalid", "template needs exactly one {run_id}")
    return template.replace("{run_id}", run_id)


_RX_TOKEN = re.compile(r"\{run_id\}|\\\.|[A-Za-z0-9/_-]|\[(?:a-z0-9-|a-z0-9_-|a-z0-9|a-z|0-9)\]\{([1-9][0-9]?),([1-9][0-9]?)\}")
RX_MAX_REPEAT = 64
RX_MAX_QUANTIFIED = 4


def regex_grammar_ok(rx):
    """Restricted path-template grammar: ^ literals | \\. | {run_id} | one of five fixed classes with a mandatory
    bounded {m,n} quantifier (n <= 64, at most 4 per template) | \\Z. No groups, alternation, wildcards, nesting or
    unbounded repetition, so matching is linear."""
    if not (isinstance(rx, str) and rx.startswith("^") and rx.endswith("\\Z")):
        return False
    body, pos, quantified = rx[1:-2], 0, 0
    while pos < len(body):
        m = _RX_TOKEN.match(body, pos)
        if not m:
            return False
        if m.group(1):
            quantified += 1
            if not (int(m.group(1)) <= int(m.group(2)) <= RX_MAX_REPEAT):
                return False
        pos = m.end()
    return quantified <= RX_MAX_QUANTIFIED


def match_optional(contract, run_id, path):
    """Kind of the optional artifact definition that fully matches path for THIS run_id, else None."""
    S.parse_run_id(run_id)
    for o in contract["optional"]:
        if not regex_grammar_ok(o["path_regex"]):
            raise S.StrictError("contract.regex_unsafe", "optional path_regex outside the restricted grammar")
        rx = re.compile(o["path_regex"].replace("{run_id}", re.escape(run_id)))
        if rx.fullmatch(path):
            return o["kind"]
    return None


def validate_contract(data):
    """Returns (Report, contract_obj_or_None)."""
    rep = Report()
    obj = None
    try:
        obj = _load(rep, "json.strict", data)
        if obj is not None:
            v = get_validator("contract")
            if v.lint_errors:
                rep.fail("schema.lint", "schema.lint", "; ".join(v.lint_errors[:3]))
            else:
                rep.ok("schema.lint")
                errs = v.validate_strict(obj)
                if errs:
                    rep.fail("schema.contract", "schema.invalid", _fmt_errs(errs))
                else:
                    rep.ok("schema.contract")
                    _contract_semantics(rep, obj)
    except Exception as e:  # fail closed
        rep.fail("internal.error", "internal.exception", "%s: %s" % (type(e).__name__, str(e)[:100]))
    rep.complete(["json.strict", "schema.lint", "schema.contract", "contract.paths", "contract.optional_regex",
                  "contract.limits"])
    return rep, (obj if rep.accepted else None)


def _contract_semantics(rep, c):
    codes, pr, mp = [], c["publish_root"], c["manifest_path"]
    sample_pr = pr.replace("{run_id}", SAMPLE_RUN_ID)
    if pr.count("{run_id}") != 1 or not pr.startswith("docs/") or not pr.endswith("/") or path_problem(sample_pr.rstrip("/")):
        codes.append("contract.path_invalid")
    if mp.count("{run_id}") != 1 or not mp.startswith(pr) or path_problem(mp.replace("{run_id}", SAMPLE_RUN_ID)):
        codes.append("contract.path_invalid")
    seen, evid = set(), 0
    for r in c["required"]:
        p = r["path"]
        if p.count("{run_id}") != 1 or not p.startswith(pr) or path_problem(p.replace("{run_id}", SAMPLE_RUN_ID)):
            codes.append("contract.path_invalid")
            continue
        k = norm_key(p)
        if k in seen:
            codes.append("contract.duplicate_path")
        seen.add(k)
        if k == norm_key(mp):
            codes.append("contract.path_invalid")
        if r["kind"] == "evidence":
            evid += 1
    if evid != 1:
        codes.append("contract.evidence_count")
    for prot in c["protected_paths"]:
        if not prot.endswith("/") or path_problem(prot.rstrip("/")):
            codes.append("contract.path_invalid")
        elif sample_pr.startswith(prot) or prot.startswith(sample_pr):
            codes.append("contract.protected_overlap")
    if codes:
        rep.fail("contract.paths", sorted(set(codes)))
    else:
        rep.ok("contract.paths")
    ocodes = []
    for o in c["optional"]:
        rx = o["path_regex"]
        if rx.count("{run_id}") != 1:
            ocodes.append("contract.optional_not_run_bound")
            continue
        if not rx.startswith("^") or not rx.endswith("\\Z"):
            ocodes.append("contract.regex_unanchored")
        elif not regex_grammar_ok(rx):
            ocodes.append("contract.regex_unsafe")
        if not rx.startswith("^" + pr):
            ocodes.append("contract.optional_outside_root")
        try:
            re.compile(rx.replace("{run_id}", re.escape(SAMPLE_RUN_ID)))
        except re.error:
            ocodes.append("contract.optional_regex_invalid")
    if ocodes:
        rep.fail("contract.optional_regex", sorted(set(ocodes)))
    else:
        rep.ok("contract.optional_regex")
    if len(c["required"]) > c["max_files"]:
        rep.fail("contract.limits", "contract.limits_inconsistent", "required entries exceed max_files")
    else:
        rep.ok("contract.limits")


def make_ctx(contract_bytes, run_id, base_commit_sha, now, limits=None):
    """limits: optional overrides that may only tighten the PoC ceilings in LIMITS (used to test the boundaries)."""
    rep, c = validate_contract(contract_bytes)
    if not rep.accepted:
        raise ValueError("contract invalid: %s" % sorted(rep.codes()))
    run_dt = S.parse_run_id(run_id)
    if not S.is_commit_sha(base_commit_sha):
        raise ValueError("bad base sha")
    lim = dict(LIMITS)
    for k, v in (limits or {}).items():
        if k not in LIMITS or not isinstance(v, int) or isinstance(v, bool) or not 1 <= v <= LIMITS[k]:
            raise ValueError("limit override %r=%r must be an integer between 1 and the PoC ceiling" % (k, v))
        lim[k] = v
    return {"run_id": run_id, "run_dt": run_dt, "base_commit_sha": base_commit_sha, "contract": c,
            "contract_sha256": S.C.sha256_bytes(contract_bytes), "now": now, "limits": lim}


# ------------------------------------------------------------------ S1: Evidence

def check_s1(evidence_bytes, ctx):
    rep = Report()
    try:
        _s1(rep, evidence_bytes, ctx)
    except Exception as e:
        rep.fail("internal.error", "internal.exception", "%s: %s" % (type(e).__name__, str(e)[:100]))
    rep.complete(required_checks("S1"))
    return rep


def _check_dt(value, ctx, codes, floor_dt=None):
    try:
        dt = S.parse_utc(value)
    except S.StrictError as e:
        codes.append(e.code)
        return None
    if dt < (floor_dt or ctx["run_dt"]):
        codes.append("datetime.before_run")
    if dt > ctx["now"] + CLOCK_SKEW:
        codes.append("datetime.future")
    return dt


def _s1(rep, data, ctx):
    obj = _load(rep, "json.strict", data)
    if obj is None:
        return
    v = get_validator("evidence")
    if v.lint_errors:
        rep.fail("schema.lint", "schema.lint", "; ".join(v.lint_errors[:3]))
        return
    rep.ok("schema.lint")
    if not _schema_step(rep, "schema.evidence", "evidence", obj):
        return
    rep.ok("schema.evidence")
    try:
        S.parse_run_id(obj["run_id"])
        if obj["run_id"] != ctx["run_id"]:
            rep.fail("evidence.run_id", "run_id.mismatch", "evidence run_id differs from this run")
        else:
            rep.ok("evidence.run_id")
    except S.StrictError as e:
        rep.fail("evidence.run_id", e.code, e.detail)
    if obj["base_commit_sha"] != ctx["base_commit_sha"]:
        rep.fail("evidence.base_commit", "base_commit.mismatch", "differs from the Base SHA fixed at run start")
    else:
        rep.ok("evidence.base_commit")
    codes = []
    _check_dt(obj["executed_at_utc"], ctx, codes)
    for s in obj.get("sources", []):
        try:
            dt = S.parse_utc(s["retrieved_at"])
            if dt > ctx["now"] + CLOCK_SKEW:
                codes.append("datetime.future")
        except S.StrictError as e:
            codes.append(e.code)
    if codes:
        rep.fail("evidence.datetimes", sorted(set(codes)))
    else:
        rep.ok("evidence.datetimes")
    codes = []
    c = ctx["contract"]
    if obj["evidence_kind"] not in c["evidence_kinds"]:
        codes.append("evidence.kind_not_allowed")
    if obj["evidence_kind"] == "collected_summary" and not obj.get("sources"):
        codes.append("evidence.sources_required")
    st, fl = obj["collection"]["status"], obj["collection"]["failures"]
    if st != "complete" and not c["allow_incomplete_collection"]:
        codes.append("evidence.incomplete_collection")
    if (st == "complete") != (len(fl) == 0):
        codes.append("evidence.failures_inconsistent")
    for s in obj.get("sources", []):
        u = s["source_url"]
        try:
            parts = urllib.parse.urlsplit(u)
            bad = parts.scheme != "https" or not parts.hostname or any(ord(ch) <= 32 or ord(ch) == 127 for ch in u)
        except ValueError:
            bad = True
        if bad:
            codes.append("evidence.source_url")
    if codes:
        rep.fail("evidence.semantics", sorted(set(codes)))
    else:
        rep.ok("evidence.semantics")


# ------------------------------------------------------------------ S2: Manifest (in-memory local view)

def check_s2(evidence_bytes, manifest_bytes, local_files, ctx):
    """local_files: dict path -> bytes, a caller-supplied stand-in for the local publish directory.
    Real filesystem enumeration and file-type checks belong to C-3."""
    rep = Report()
    try:
        _s1(rep, evidence_bytes, ctx)
        _s2(rep, evidence_bytes, manifest_bytes, local_files, ctx)
    except Exception as e:
        if not rep.has("internal.error"):
            rep.fail("internal.error", "internal.exception", "%s: %s" % (type(e).__name__, str(e)[:100]))
    rep.complete(required_checks("S2"))
    return rep


def _local_limit_codes(local_files, mpath, ctx):
    """Count / per-file / total-size limits for the caller-supplied local view, checked before any hashing.
    The Manifest itself is not part of the artifact count or total; it has its own size limit (json_bytes)."""
    lim, c, codes = ctx["limits"], ctx["contract"], set()
    if not isinstance(local_files, dict):
        return {"files.local_not_bytes"}
    max_files = min(c["max_files"], lim["files"])
    max_file = min(c["max_bytes_per_file"], lim["file_bytes"])
    count = len(local_files) - (1 if mpath in local_files else 0)
    if count > max_files:
        return {"files.local_too_many"}  # do not touch the values of an oversized view
    total = 0
    for pth, b in local_files.items():
        if pth == mpath:
            if isinstance(b, (bytes, bytearray)) and len(b) > lim["json_bytes"]:
                codes.add("files.local_manifest_too_large")
            continue
        if not isinstance(b, (bytes, bytearray)):
            codes.add("files.local_not_bytes")
            continue
        if len(b) > max_file:
            codes.add("files.local_file_too_large")
        total += len(b)
    if total > lim["total_bytes"]:
        codes.add("files.local_total_too_large")
    return codes


def _s2(rep, evidence_bytes, manifest_bytes, local_files, ctx):
    c = ctx["contract"]
    run_id = ctx["run_id"]
    mpath = expand_template(c["manifest_path"], run_id)
    if not isinstance(local_files, dict):
        rep.fail("manifest.present", "files.local_not_mapping", "the local view must be a dict of path -> bytes")
        return
    local_limit = _local_limit_codes(local_files, mpath, ctx)
    if local_files.get(mpath) == manifest_bytes and isinstance(manifest_bytes, bytes):
        rep.ok("manifest.present")
    else:
        rep.fail("manifest.present", "manifest.not_present", "manifest missing locally or differs from the checked bytes")
    obj = _load(rep, "manifest.json_strict", manifest_bytes)
    if obj is None:
        return
    if not _schema_step(rep, "schema.manifest", "manifest", obj):
        return
    rep.ok("schema.manifest")
    if obj["run_id"] != run_id:
        rep.fail("manifest.run_id", "run_id.mismatch", "manifest run_id differs from this run")
    else:
        rep.ok("manifest.run_id")
    if obj["base_commit_sha"] != ctx["base_commit_sha"]:
        rep.fail("manifest.base_commit", "base_commit.mismatch", "differs from the Base SHA fixed at run start")
    else:
        rep.ok("manifest.base_commit")
    if obj["contract_sha256"] != ctx["contract_sha256"]:
        rep.fail("manifest.contract_hash", "manifest.contract_mismatch", "contract_sha256 differs from the Base contract")
    else:
        rep.ok("manifest.contract_hash")
    codes = []
    _check_dt(obj["generated_at_utc"], ctx, codes)
    (rep.fail("manifest.datetime", sorted(set(codes))) if codes else rep.ok("manifest.datetime"))
    files = obj["files"]
    paths = [f["path"] for f in files]
    mkey = norm_key(mpath)
    if any(norm_key(p) == mkey or norm_key(p).rsplit("/", 1)[-1] == "manifest.json" for p in paths):
        rep.fail("manifest.no_self_reference", "manifest.self_reference", "the manifest must not list itself")
    else:
        rep.ok("manifest.no_self_reference")
    root = expand_template(c["publish_root"], run_id)
    codes = []
    for p in paths:
        prob = path_problem(p)
        if prob:
            codes.append("manifest.path_invalid")
            continue
        if not p.startswith(root):
            codes.append("manifest.outside_publish_root")
        if any(p.startswith(pp) for pp in c["protected_paths"]):
            codes.append("manifest.protected_path")
    if paths != sorted(paths):
        codes.append("manifest.not_sorted")
    (rep.fail("manifest.paths", sorted(set(codes))) if codes else rep.ok("manifest.paths"))
    keys = [norm_key(p) for p in paths]
    (rep.fail("manifest.no_duplicates", "manifest.duplicate_path", "duplicate path after NFC/casefold normalisation")
     if len(set(keys)) != len(keys) else rep.ok("manifest.no_duplicates"))
    codes = []
    lim = ctx["limits"]
    if len(files) > min(c["max_files"], lim["files"]):
        codes.append("manifest.too_many_files")
    if any(f["bytes"] > min(c["max_bytes_per_file"], lim["file_bytes"]) for f in files):
        codes.append("manifest.file_too_large")
    if sum(f["bytes"] for f in files) > lim["total_bytes"]:
        codes.append("manifest.total_too_large")
    (rep.fail("manifest.limits", sorted(set(codes))) if codes else rep.ok("manifest.limits"))
    required = {expand_template(r["path"], run_id): r["kind"] for r in c["required"]}
    entry_kind = {f["path"]: f["kind"] for f in files}
    codes = []
    for p, k in entry_kind.items():
        want = required.get(p) or match_optional(c, run_id, p)
        if want is not None and want != k:
            codes.append("manifest.kind_mismatch")
    (rep.fail("manifest.kind_matches_contract", sorted(set(codes))) if codes else rep.ok("manifest.kind_matches_contract"))
    # set relations: R from the contract only, never from the manifest
    mf = set(paths)
    missing = sorted(set(required) - mf)
    (rep.fail("sets.required_present", "contract.required_missing", "missing: %s" % missing[:3])
     if missing else rep.ok("sets.required_present"))
    extra = sorted(p for p in mf if p not in required and match_optional(c, run_id, p) is None)
    (rep.fail("sets.allowed_only", "manifest.path_not_allowed", "not allowed: %s" % extra[:3])
     if extra else rep.ok("sets.allowed_only"))
    oversized = "files.local_too_many" in local_limit or "files.local_not_bytes" in local_limit and not isinstance(local_files, dict)
    if oversized:
        rep.skip("sets.local_equal", "local view exceeds the file-count limit or is not a mapping")
    else:
        local = set(local_files) - {mpath}
        codes = []
        if local - mf:
            codes.append("sets.unregistered_local_file")
        if mf - local:
            codes.append("sets.missing_local_file")
        if codes:
            rep.fail("sets.local_equal", sorted(codes), "local-only=%s manifest-only=%s" % (sorted(local - mf)[:2], sorted(mf - local)[:2]))
        else:
            rep.ok("sets.local_equal")
    if local_limit:
        rep.fail("files.hash_size", sorted(local_limit), "local view exceeds the PoC limits; nothing was hashed")
    else:
        codes = []
        for f in files:
            b = local_files.get(f["path"])
            if b is None:
                continue
            if len(b) == 0:
                codes.append("files.empty")
            if S.C.sha256_bytes(b) != f["sha256"]:
                codes.append("files.hash_mismatch")
            if len(b) != f["bytes"]:
                codes.append("files.size_mismatch")
        (rep.fail("files.hash_size", sorted(set(codes))) if codes else rep.ok("files.hash_size"))
    ev_path = next(p for p, k in required.items() if k == "evidence")
    ev_entry = next((f for f in files if f["path"] == ev_path), None)
    if ev_entry is None or ev_entry["sha256"] != S.C.sha256_bytes(evidence_bytes):
        rep.fail("files.evidence_bound", "files.evidence_unbound", "manifest entry for the evidence is absent or differs")
    else:
        rep.ok("files.evidence_bound")


# ------------------------------------------------------------------ overall derivation (R13)

def structural_problems(stage, checks):
    codes = set()
    req = required_checks(stage)
    ids = []
    for c in checks:
        if not isinstance(c, dict) or not isinstance(c.get("id"), str):
            codes.add("vr.check_malformed")
            continue
        ids.append(c["id"])
        r = c.get("result")
        if not isinstance(r, str) or r not in RESULTS:
            codes.add("vr.result_invalid")
    cnt = Counter(ids)
    if any(n > 1 for n in cnt.values()):
        codes.add("vr.check_duplicate")
    if any(i not in req for i in cnt):
        codes.add("vr.check_unknown")
    if any(r not in cnt for r in req):
        codes.add("vr.check_missing")
    return codes


def derive_overall(stage, checks):
    """The only source of an overall result. Never reads a claimed 'integrity' value."""
    if stage not in STAGES or not isinstance(checks, list):
        return "FAILED", {"vr.stage_invalid"}
    problems = structural_problems(stage, checks)
    if problems:
        return "FAILED", problems
    results = [c["result"] for c in checks]
    if "FAILED" in results:
        return "FAILED", set()
    if "NOT_VERIFIED" in results:
        return "NOT_VERIFIED", set()
    return "PASSED", set()


def compute_checks_digest(checks):
    blob = json.dumps(checks, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return S.C.sha256_bytes(blob)


# ------------------------------------------------------------------ Validation Result (R10, R13)

VR_IDS = ["vr.json_strict", "vr.schema", "vr.stage_fields", "vr.target_binding", "vr.times", "vr.checks_complete",
          "vr.digest", "vr.overall", "vr.authenticity"]


def validate_validation_result(data, ctx):
    rep = Report()
    try:
        _vr(rep, data, ctx)
    except Exception as e:
        rep.fail("internal.error", "internal.exception", "%s: %s" % (type(e).__name__, str(e)[:100]))
    rep.complete(VR_IDS)
    return rep


def _vr(rep, data, ctx):
    obj = _load(rep, "vr.json_strict", data)
    if obj is None:
        return
    v = get_validator("validation-result")
    if v.lint_errors:
        rep.fail("vr.schema", "schema.lint", "; ".join(v.lint_errors[:3]))
        return
    errs = v.validate_strict(obj)
    if errs:
        codes = ["schema.invalid"]
        if any(re.search(r"\.checks\[[0-9]+\]\.result$", p) for p, _ in errs):
            codes.append("vr.result_invalid")
        rep.fail("vr.schema", codes, _fmt_errs(errs))
        return
    rep.ok("vr.schema")
    st, t = obj["stage"], obj["target"]
    codes = []
    if (t["manifest_sha256"] is None) != (t["manifest_bytes"] is None):
        codes.append("vr.manifest_fields_inconsistent")
    if st != "S1" and (t["manifest_sha256"] is None or t["manifest_bytes"] is None):
        codes.append("vr.manifest_required")
    if st in ("S4", "S5", "S6", "S7") and t["head_commit_sha"] is None:
        codes.append("vr.head_required")
    (rep.fail("vr.stage_fields", sorted(set(codes))) if codes else rep.ok("vr.stage_fields"))
    codes = []
    try:
        S.parse_run_id(t["run_id"])
        if t["run_id"] != ctx["run_id"]:
            codes.append("run_id.mismatch")
    except S.StrictError as e:
        codes.append(e.code)
    if t["base_commit_sha"] != ctx["base_commit_sha"]:
        codes.append("base_commit.mismatch")
    if obj["contract"]["commit_sha"] != t["base_commit_sha"]:
        codes.append("vr.contract_not_base_pinned")
    if obj["verifier"]["code_commit_sha"] != t["base_commit_sha"]:
        codes.append("vr.code_not_base_pinned")
    if obj["contract"]["sha256"] != ctx["contract_sha256"]:
        codes.append("vr.contract_mismatch")
    (rep.fail("vr.target_binding", sorted(set(codes))) if codes else rep.ok("vr.target_binding"))
    codes = []
    s_dt = _check_dt(obj["started_at_utc"], ctx, codes)
    f_dt = _check_dt(obj["finished_at_utc"], ctx, codes)
    if s_dt and f_dt and f_dt < s_dt:
        codes.append("vr.time_order")
    (rep.fail("vr.times", sorted(set(codes))) if codes else rep.ok("vr.times"))
    problems = structural_problems(st, obj["checks"])
    (rep.fail("vr.checks_complete", sorted(problems)) if problems else rep.ok("vr.checks_complete"))
    if compute_checks_digest(obj["checks"]) != obj["checks_digest"]:
        rep.fail("vr.digest", "vr.digest_mismatch", "checks_digest differs from the recomputed value")
    else:
        rep.ok("vr.digest")
    derived, _ = derive_overall(st, obj["checks"])
    if derived != obj["integrity"]:
        rep.fail("vr.overall", "vr.overall_mismatch", "claimed %s, re-derived %s" % (obj["integrity"], derived))
    else:
        rep.ok("vr.overall")
    if obj["authenticity"] != "NOT_PROVEN":
        rep.fail("vr.authenticity", "vr.authenticity_unverifiable",
                 "TRUSTED_ANCHORED cannot be accepted: anchor authenticity verification is C-4")
    else:
        rep.ok("vr.authenticity")


# Responsibilities, kept apart (POC-07C-2-R1):
#   1. structure validation  : validate_validation_result()  - is this a well-formed, self-consistent record?
#   2. verifier execution    : check_s1() / check_s2()       - the only code that actually runs checks (S3..S7: none yet)
#   3. result evaluation     : evaluate_result()             - what does the record say? Not proof that anything ran.
#   4. publication decision  : publication_decision()       - C-2: always refuses (PUBLICATION_NOT_IMPLEMENTED).
STAGE_CHECKS_IMPLEMENTED = {"S1": True, "S2": True, "S3": False, "S4": False, "S5": False, "S6": False, "S7": False}
PUBLICATION_NOT_IMPLEMENTED = "PUBLICATION_NOT_IMPLEMENTED"


def evaluate_result(data, ctx):
    """Describe a Validation Result record. A record can be written by anyone (executor, detail and checks are
    self-declared and the digest only covers the list itself), so `execution_proven` is always False here and
    `structure_valid` must never be read as 'the checks were executed'."""
    out = {"structure_valid": False, "structure_codes": [], "stage": None, "derived_integrity": None,
           "check_bodies_implemented": None, "execution_proven": False}
    try:
        rep = validate_validation_result(data, ctx)
        out["structure_valid"] = rep.accepted
        out["structure_codes"] = sorted(rep.codes())
        if rep.accepted:
            obj = S.load_json_bytes(data)
            out["stage"] = obj["stage"]
            out["derived_integrity"] = derive_overall(obj["stage"], obj["checks"])[0]
            out["check_bodies_implemented"] = STAGE_CHECKS_IMPLEMENTED[obj["stage"]]
    except Exception as e:  # fail closed: report as structurally invalid
        out["structure_valid"] = False
        out["structure_codes"] = ["internal.exception:%s" % type(e).__name__]
    return out


def publication_decision(data, ctx):
    """Returns (allowed, code, text). In C-2 the answer is always (False, PUBLICATION_NOT_IMPLEMENTED, ...).

    No Validation Result file can authorise publication: the record is not proof that any check ran, S3..S7 have no
    check bodies, and the record is not compared with the real Manifest or Commit. The evaluation in `text` is
    diagnostic only and never changes the outcome. C-5 must replace this with a decision made from checks the
    deciding process executes itself on the actual artifacts (see poc-07c-r1-report.md, hand-over)."""
    ev = evaluate_result(data, ctx)
    text = ("PUBLICATION_NOT_IMPLEMENTED: C-2 never authorises publication; diagnostic only: structure_valid=%s stage=%s "
            "derived_integrity=%s check_bodies_implemented=%s execution_proven=False"
            % (ev["structure_valid"], ev["stage"], ev["derived_integrity"], ev["check_bodies_implemented"]))
    return False, PUBLICATION_NOT_IMPLEMENTED, text


# ------------------------------------------------------------------ Anchor (structure only)

ANCHOR_IDS = ["anchor.json_strict", "anchor.schema", "anchor.binding", "anchor.type_rules", "anchor.datetime"]


def validate_anchor(data, ctx):
    rep = Report()
    try:
        obj = _load(rep, "anchor.json_strict", data)
        if obj is not None:
            if _schema_step(rep, "anchor.schema", "anchor", obj):
                rep.ok("anchor.schema")
                codes = []
                try:
                    S.parse_run_id(obj["run_id"])
                    if obj["run_id"] != ctx["run_id"]:
                        codes.append("run_id.mismatch")
                except S.StrictError as e:
                    codes.append(e.code)
                if obj["base_commit_sha"] != ctx["base_commit_sha"]:
                    codes.append("base_commit.mismatch")
                (rep.fail("anchor.binding", sorted(set(codes))) if codes else rep.ok("anchor.binding"))
                codes = []
                if obj["anchor_type"] == "TRUSTED":
                    if obj["head_commit_sha"] is None:
                        codes.append("anchor.head_required")
                    if obj["verifier_code_commit_sha"] != ctx["base_commit_sha"]:
                        codes.append("anchor.verifier_not_pinned")
                    if obj["issuer"]["kind"] == "agent_process":
                        codes.append("anchor.issuer_not_independent")
                (rep.fail("anchor.type_rules", sorted(set(codes))) if codes else rep.ok("anchor.type_rules"))
                codes = []
                _check_dt(obj["issued_at_utc"], ctx, codes)
                (rep.fail("anchor.datetime", sorted(set(codes))) if codes else rep.ok("anchor.datetime"))
    except Exception as e:
        rep.fail("internal.error", "internal.exception", "%s: %s" % (type(e).__name__, str(e)[:100]))
    rep.complete(ANCHOR_IDS)
    return rep


# ------------------------------------------------------------------ synthetic data generation

def dumps(obj):
    return (json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def sha(b):
    return S.C.sha256_bytes(b)


def catalog_checks(stage, result="PASSED"):
    """SYNTHETIC TEST DATA ONLY: lists every required check id with the given result without running anything.
    A record built from it is structurally valid but is not evidence that any check was executed."""
    return [{"id": i, "result": result, "detail": "synthetic catalogue entry"} for i in required_checks(stage)]


def finalize_vr(vr):
    vr["checks_digest"] = compute_checks_digest(vr["checks"])
    vr["integrity"] = derive_overall(vr["stage"], vr["checks"])[0]
    return vr


def build_validation_result(stage, checks, ctx, manifest_bytes=None, head_commit_sha=None,
                            started="2026-12-08T00:06:00Z", finished="2026-12-08T00:06:01Z",
                            executor="same_process"):
    vr = {
        "schema_version": "adp-validation-result/v1", "stage": stage,
        "target": {"run_id": ctx["run_id"], "base_commit_sha": ctx["base_commit_sha"],
                   "head_commit_sha": head_commit_sha,
                   "manifest_sha256": sha(manifest_bytes) if manifest_bytes is not None else None,
                   "manifest_bytes": len(manifest_bytes) if manifest_bytes is not None else None},
        "verifier": {"name": "poc-07c-integrity", "code_commit_sha": ctx["base_commit_sha"], "executor": executor},
        "contract": {"commit_sha": ctx["base_commit_sha"], "sha256": ctx["contract_sha256"]},
        "started_at_utc": started, "finished_at_utc": finished,
        "checks": checks, "checks_digest": "0" * 64, "integrity": "FAILED", "authenticity": "NOT_PROVEN",
        "coverage": {"not_performed": ["filesystem checks (C-3)", "trusted anchor verification (C-4)",
                                       "GitHub checks (C-5)"], "unsupported_schema_keywords": []},
    }
    return finalize_vr(vr)


def synthetic(ctx, with_notes=False):
    """Consistent synthetic Evidence/Manifest/local view for a context. Artificial data only."""
    run_id, c = ctx["run_id"], ctx["contract"]
    req = {r["kind"]: expand_template(r["path"], run_id) for r in c["required"]}
    ev_path, data_path = req["evidence"], req["data"]
    root = expand_template(c["publish_root"], run_id)
    evidence = {
        "schema_version": "adp-evidence/v1", "run_id": run_id, "executed_at_utc": "2026-12-08T00:05:00Z",
        "base_commit_sha": ctx["base_commit_sha"], "evidence_kind": "collected_summary",
        "evidence_class": "SYNTHETIC",
        "sources": [{"source_url": "https://example.invalid/changelog/a", "retrieved_at": "2026-12-08T00:04:00Z",
                     "raw_sha256": sha(b"synthetic raw a"), "content_sha256": sha(b"synthetic content a"),
                     "http_status": 200}],
        "collection": {"status": "complete", "failures": []},
    }
    ev_bytes = dumps(evidence)
    data_bytes = dumps({"note": "synthetic data for POC-07C-2", "synthetic": True})
    blobs = {ev_path: (ev_bytes, "evidence"), data_path: (data_bytes, "data")}
    if with_notes:
        blobs[root + "notes-a1.md"] = (b"# synthetic note\n", "doc")
    manifest = {
        "schema_version": "adp-manifest/v1", "run_id": run_id, "base_commit_sha": ctx["base_commit_sha"],
        "generated_at_utc": "2026-12-08T00:05:30Z", "contract_sha256": ctx["contract_sha256"],
        "files": [{"path": p, "sha256": sha(b), "bytes": len(b), "kind": k} for p, (b, k) in sorted(blobs.items())],
    }
    m_bytes = dumps(manifest)
    local = {p: b for p, (b, _) in blobs.items()}
    local[expand_template(c["manifest_path"], run_id)] = m_bytes
    return {"evidence": evidence, "evidence_bytes": ev_bytes, "manifest": manifest, "manifest_bytes": m_bytes,
            "local_files": local, "data_path": data_path, "evidence_path": ev_path, "root": root}


def build_anchor(ctx, art, anchor_type="TRANSPORT", head=None, issuer_kind="agent_process"):
    return {
        "schema_version": "adp-anchor/v1", "anchor_type": anchor_type, "run_id": ctx["run_id"],
        "base_commit_sha": ctx["base_commit_sha"], "head_commit_sha": head,
        "manifest_sha256": sha(art["manifest_bytes"]), "manifest_bytes": len(art["manifest_bytes"]),
        "changed_paths_digest": sha("\n".join(sorted(art["local_files"])).encode("utf-8")),
        "verifier_code_commit_sha": ctx["base_commit_sha"] if anchor_type == "TRUSTED" else None,
        "issuer": {"kind": issuer_kind, "id": "synthetic-issuer"}, "issued_at_utc": "2026-12-08T00:06:30Z",
    }
