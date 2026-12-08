"""POC-07C-5 Minimum Publication Quality Gate / orchestrator (PoC only, standard library only).

Orders the existing pieces; it adds only what C-2, C-3 and POC-04D did not cover:
  * collection outcome states (R45): NO_UPDATES is a normal end (no PR); failed / partial collection is never a result
  * data.json content check with the POC-04D update schema (schema_lite) and registry, bound to the Evidence (R46)
  * review items (human attention, not a stop) versus blocking problems (R46)
  * run_id existence check on main / branch / PR (existence only; recovery and idempotency belong to POC-07E)
  * simulated delivery in the R47 order: local gate -> write branch -> re-read and compare -> PR only if all passed

Reused unchanged: strict.py, integrity.py (make_ctx, check_s2, fs verdict), filesystem_integrity.py (check_filesystem and
its ValidatedSnapshot: the bytes judged are the bytes read once), POC-04D schema_lite / adp_common / update-schema.json.
Not used: Trusted Anchor (C-4). `integrity.publication_decision` is neither called nor changed: it still refuses.

Delivery is SIMULATED here (`SimulatedRemote`); nothing is written to GitHub. A real remote must offer the same methods.
Exit states: REVIEW_REQUIRED (PR created, awaiting a human), NO_UPDATES, COLLECTION_FAILED, COLLECTION_PARTIAL,
VALIDATION_FAILED. These are orchestrator results only; no existing schema value is added or changed.
"""
import json
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
for _p in (HERE, os.path.join(ROOT, "scripts", "poc-04d")):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import strict as S  # noqa: E402
import integrity as I  # noqa: E402
import filesystem_integrity as F  # noqa: E402
import schema_lite  # noqa: E402  (POC-04D, unmodified)
import adp_common as C  # noqa: E402  (POC-04D, unmodified)

GATE_VERSION = "poc-07c-5-1"
STATES = ("REVIEW_REQUIRED", "NO_UPDATES", "COLLECTION_FAILED", "COLLECTION_PARTIAL", "VALIDATION_FAILED")
# Contract `schema` name -> schema file. The contract names adp-update-record/v1; POC-04D's update-schema.json carries
# the same const in `schema_version`, so it is used as is (no new schema file, no contract change).
DATA_SCHEMAS = {"adp-update-record/v1": os.path.join(ROOT, "docs", "evidence", "phase-0", "poc-04d", "update-schema.json")}


# ------------------------------------------------------------------ R45: collection outcome

def classify_collection(c):
    """-> (state, code) or (None, None) when validation should continue.
    c = {"status": complete|partial|failed, "failures": [...], "new_update_count": int, "warnings": [...] (optional)}.
    Any failed source stops publication: this PoC has no notion of an optional source."""
    if (not isinstance(c, dict) or c.get("status") not in ("complete", "partial", "failed")
            or not isinstance(c.get("failures"), list) or type(c.get("new_update_count")) is not int
            or c["new_update_count"] < 0 or not isinstance(c.get("warnings", []), list)):
        return "VALIDATION_FAILED", "collection.malformed"
    if c["status"] == "failed":
        return "COLLECTION_FAILED", "collection.failed"
    if c["status"] == "partial":
        return "COLLECTION_PARTIAL", "collection.partial"
    if c["failures"]:
        return "VALIDATION_FAILED", "collection.inconsistent"
    if c["new_update_count"] == 0:
        return "NO_UPDATES", "collection.no_updates"
    return None, None


def count_new_updates(sources, known):
    """sources: [{update_id, content_sha256}] collected now; known: {update_id: content_sha256} already published.
    An unknown update_id or a changed content hash counts as new."""
    return sum(1 for s in sources if known.get(s["update_id"]) != s["content_sha256"])


# ------------------------------------------------------------------ simulated delivery

class SimulatedRemote:
    """In-memory stand-in for the GitHub side (R47: delivery is simulated). Real implementation: same methods."""

    def __init__(self, main_tip, main_runs=(), branches=(), prs=()):
        self._tip, self._runs = main_tip, set(main_runs)
        self._pre_branches, self._prs = set(branches), set(prs)
        self.branches, self.log = {}, []

    def main_tip(self):
        return self._tip

    def run_on_main(self, run_id):
        return run_id in self._runs

    def branch_exists(self, name):
        return name in self.branches or name in self._pre_branches

    def pr_exists(self, name):
        return name in self._prs

    def write_branch(self, name, files):
        self.log.append("write_branch")
        self.branches[name] = dict(files)

    def read_branch(self, name):
        return dict(self.branches[name])

    def changed_paths(self, name):
        return sorted(self.branches[name])

    def create_pr(self, name, title, body):
        self.log.append("create_pr")
        self._prs.add(name)
        return {"simulated": True, "head": name, "title": title, "body": body}


# ------------------------------------------------------------------ result

class Result:
    def __init__(self, run_id):
        self.run_id, self.checks, self.review_items = run_id, [], []
        self.state, self.pr, self.branch, self.branch_written = None, None, None, False

    def add(self, cid, result, code=None, detail=""):
        self.checks.append({"id": cid, "result": result, "code": code, "detail": str(detail)[:300]})
        return result == "PASSED"

    def stop(self, state):
        self.state = state
        return self

    @property
    def clean(self):
        return all(c["result"] == "PASSED" for c in self.checks)

    def as_dict(self):
        return {"schema": "adp-publication-gate/v1", "gate_version": GATE_VERSION, "run_id": self.run_id,
                "state": self.state, "delivery": "SIMULATED", "branch": self.branch,
                "branch_written": self.branch_written, "pr": self.pr, "checks": self.checks,
                "review_items": self.review_items,
                "reason_codes": sorted({c["code"] for c in self.checks if c["result"] != "PASSED" and c["code"]}),
                "note": "Orchestrator result only. integrity.publication_decision is unchanged and still refuses."}


# ------------------------------------------------------------------ content gate (R46)

def _review_items(data, collection):
    """Things a human should look at. They never stop the run."""
    items = []
    if data.get("release_status") == "unknown":
        items.append({"kind": "release_status_unknown", "detail": "release status is not stated by the source"})
    for f in ("version", "published_date", "updated_date", "primary_category"):
        if data.get(f) is None:
            items.append({"kind": "missing_info", "detail": "%s is null" % f})
    if data.get("unknowns"):
        items.append({"kind": "unknowns", "detail": "%d unknown item(s) listed" % len(data["unknowns"])})
    if data.get("flagged_claims"):
        items.append({"kind": "flagged_claims", "detail": "%d flagged claim(s)" % len(data["flagged_claims"])})
    for w in collection.get("warnings", []):
        items.append({"kind": "collector_warning", "detail": str(w)[:200]})
    return items


def _check_content(res, snap, ctx, collection):
    c = ctx["contract"]
    req = {r["kind"]: r for r in c["required"]}
    ev_path = I.expand_template(req["evidence"]["path"], ctx["run_id"])
    data_path = I.expand_template(req["data"]["path"], ctx["run_id"])
    try:
        ev = S.load_json_bytes(snap.files[ev_path])
        data = S.load_json_bytes(snap.files[data_path])
        res.add("data.json_strict", "PASSED")
    except (KeyError, S.StrictError) as e:
        res.add("data.json_strict", "FAILED", getattr(e, "code", "data.missing"), e)
        return
    res.add("content.not_synthetic", "PASSED" if ev["evidence_class"] == "PRODUCTION" else "FAILED",
            None if ev["evidence_class"] == "PRODUCTION" else "evidence.synthetic", ev["evidence_class"])
    res.add("content.collection_consistent",
            "PASSED" if ev["collection"]["status"] == collection["status"] and ev["collection"]["failures"] == collection["failures"]
            else "FAILED", "collection.evidence_mismatch", "Evidence collection differs from the collection outcome")
    # data.json schema: POC-04D update-schema.json through schema_lite (unsupported keywords fail closed)
    sch_path = DATA_SCHEMAS.get(req["data"]["schema"])
    if sch_path is None:
        res.add("data.schema", "FAILED", "data.schema_unknown", req["data"]["schema"])
        return
    v = schema_lite.Validator(C.read_json(sch_path))
    errs = v.validate(data)
    if errs or v.unsupported:
        res.add("data.schema", "FAILED", "data.schema", "; ".join("%s %s" % e for e in errs[:4]) or "unsupported %s" % sorted(v.unsupported))
        return
    res.add("data.schema", "PASSED")
    # product / categories from the POC-04D registry (same rule as POC-04D record.category)
    cats = C.load_registry()["products"].get(data["product"], {}).get("categories")
    pc, rc = data["primary_category"], data["related_categories"]
    ok = cats is not None and (pc is None or pc in cats) and all(x in cats for x in rc) and (pc is not None or not rc)
    res.add("data.registry", "PASSED" if ok else "FAILED", "data.registry", "%s %r %r" % (data["product"], pc, rc))
    # AI output cannot approve, publish or open a Discussion (POC-04D rule)
    d = data["discussion"]
    ok = (data["review_status"] == "REVIEW_REQUIRED" and "approval" not in data and "publication" not in data
          and d["key"] == data["update_id"] and d["discussion_id"] is None and not d.get("url"))
    res.add("data.review_state", "PASSED" if ok else "FAILED", "data.review_state", "review_status/approval/publication/discussion")
    ok = data.get("run_id", ctx["run_id"]) == ctx["run_id"]
    res.add("data.run_id", "PASSED" if ok else "FAILED", "run_id.mismatch")
    # source URL kept and tied to the Evidence: same URL and same content hash in one Evidence source
    bound = any(s["source_url"] == data["source_url"] and s["content_sha256"] == data["content_sha256"]
                for s in ev.get("sources", []))
    res.add("data.source_bound", "PASSED" if bound else "FAILED", "data.evidence_mismatch",
            "source_url/content_sha256 not found in the Evidence sources")
    res.review_items = _review_items(data, collection)
    res.source_urls = [s["source_url"] for s in ev.get("sources", [])]


# ------------------------------------------------------------------ orchestrator

def _pr_body(res, ctx, snap):
    lines = ["Automated run %s (base %s). Human review required." % (ctx["run_id"], ctx["base_commit_sha"]),
             "", "Sources:"] + ["- " + u for u in getattr(res, "source_urls", [])]
    lines += ["", "Review items:"] + (["- %s: %s" % (i["kind"], i["detail"]) for i in res.review_items] or ["- none"])
    lines += ["", "SHA-256:"] + ["- %s %s" % (h, p) for p, h in sorted(snap.sha256.items())]
    lines.append("- %s %s" % (snap.manifest_sha256, snap.manifest_path))
    return "\n".join(lines)


def run_gate(base_dir, run_id, base_commit_sha, now, collection, remote, contract_bytes=None):
    """R47 order. Returns Result; `.as_dict()` is the record. Never raises for bad input: it stops fail-closed."""
    res = Result(run_id)
    state, code = classify_collection(collection)
    if state:
        res.add("collection.outcome", "PASSED" if state == "NO_UPDATES" else "FAILED", None if state == "NO_UPDATES" else code,
                "failures=%s" % (collection.get("failures") if isinstance(collection, dict) else "?"))
        return res.stop(state)                       # no validation, no write, no PR
    res.add("collection.outcome", "PASSED", detail="complete, %d new update(s)" % collection["new_update_count"])
    try:
        if contract_bytes is None:
            with open(I.CONTRACT_PATH, "rb") as f:
                contract_bytes = f.read()
        ctx = I.make_ctx(contract_bytes, run_id, base_commit_sha, now)
    except (ValueError, S.StrictError, OSError) as e:
        res.add("input.valid", "FAILED", "input.invalid", e)
        return res.stop("VALIDATION_FAILED")
    # 2. local gate: C-3 filesystem read (+ C-2 S1/S2), then content
    fs = F.check_filesystem(base_dir, ctx)
    for c in fs.checks:
        res.checks.append({"id": c["id"], "result": c["result"], "code": None, "detail": c["detail"]})
    if not fs.accepted:
        res.add("filesystem.gate", fs.overall, (fs.codes + fs.problems or ["fs.not_passed"])[0], ",".join(fs.codes + fs.problems))
        return res.stop("VALIDATION_FAILED")
    snap = fs.get_snapshot()
    _check_content(res, snap, ctx, collection)
    # run_id / base checks (existence only)
    branch = res.branch = "adp/run/" + run_id
    try:
        res.add("base.is_main_tip", "PASSED" if remote.main_tip() == base_commit_sha else "FAILED", "base_commit.mismatch")
        res.add("run.not_on_main", "FAILED" if remote.run_on_main(run_id) else "PASSED", "run_id.exists_on_main")
        res.add("run.no_branch", "FAILED" if remote.branch_exists(branch) else "PASSED", "run_id.branch_exists")
        res.add("run.no_pr", "FAILED" if remote.pr_exists(branch) else "PASSED", "run_id.pr_exists")
    except Exception as e:  # remote unreachable or malformed: unknown is not a pass
        res.add("remote.read", "NOT_VERIFIED", "remote.unavailable", type(e).__name__)
    if not res.clean:
        return res.stop("VALIDATION_FAILED")
    # 3. write the verification branch (simulated). The bytes are the validated snapshot, never re-read from disk.
    files = dict(snap.files)
    files[snap.manifest_path] = snap.manifest_bytes
    try:
        remote.write_branch(branch, files)
        res.branch_written = True
        # 4. re-read and compare: change scope, SHA-256, and the same S1/S2 checks on what the branch holds
        back, changed = remote.read_branch(branch), sorted(remote.changed_paths(branch))
        res.add("write.changed_paths", "PASSED" if changed == sorted(files) else "FAILED", "write.unexpected_paths",
                "expected %d, got %d" % (len(files), len(changed)))
        same = set(back) == set(files) and all(I.sha(back[p]) == I.sha(b) for p, b in files.items())
        res.add("write.sha256", "PASSED" if same else "FAILED", "write.sha256_mismatch")
        ev_path = next(p for p in files if p.endswith("/evidence.json"))
        rep = I.check_s2(back[ev_path], back[snap.manifest_path], back, ctx)
        req = I.required_checks("S2")
        verdict, probs = F.fs_verdict(rep.checks(req), req)
        res.add("write.reverify", verdict, (sorted(rep.codes()) + probs or [None])[0], ",".join(sorted(rep.codes()) + probs))
    except Exception as e:
        res.add("write.branch", "FAILED", "write.failed", type(e).__name__)
    if not res.clean:
        return res.stop("VALIDATION_FAILED")         # branch may be left behind: recovery is POC-07E
    # 5. PR only when every check passed
    try:
        res.pr = remote.create_pr(branch, "ADP run %s (review required)" % run_id, _pr_body(res, ctx, snap))
        res.add("pr.created", "PASSED", detail="simulated")
    except Exception as e:
        res.add("pr.created", "FAILED", "pr.failed", type(e).__name__)
        return res.stop("VALIDATION_FAILED")
    return res.stop("REVIEW_REQUIRED")               # 6. a human reviews and merges


def dumps(result):
    return json.dumps(result.as_dict(), indent=2, sort_keys=True, ensure_ascii=False)
