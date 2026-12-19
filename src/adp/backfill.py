"""Historical Backfill (WP7): an operating mode that a human starts explicitly, separate from routine scheduled collection.

Python never calls a model and never writes analysis text. This module only manages WORK: it selects versions from an Inventory
Snapshot, decides a tier from objective CHANGELOG facts, prepares per-version work items pinned to the snapshot commit, keeps a JSON
state file (no database, no server), and records the result once the dual engine (adp.dual) and the Quality Gate have accepted
the analysis. Publication is never decided here: every candidate carries publishable=false until the existing Publication Gate and
a human approval (which this code never sets) say otherwise.

Tiers (decided only from facts in the snapshot; no importance is guessed):
  METADATA_ONLY  obtainable version whose official information is insufficient (no commit, no CHANGELOG section, or an empty one)
  DETAILED       the CHANGELOG section contains a "breaking" marker, or at least FEATURE_BULLETS_DETAILED bullets under Added/Features
  STANDARD       any other version with a non-empty CHANGELOG section
A METADATA_ONLY candidate holds facts only (version, commit, date, permalink, release classification, reason not analyzable). No summary is generated
for it, and it is never treated as AI-analyzed (see adp.metadata_only for the record contract and its separate gate rules).

State of one item: PENDING, IN_PROGRESS (being prepared; an interruption leaves it here and it is resumed), PREPARED (work item
ready, dual analysis not yet accepted), DONE, FAILED, SKIPPED.
Duplicate-analysis key: version + commit + input hash. A DONE key is never prepared again; a DONE version seen again with another
commit is FAILED with COMMIT_MISMATCH (reproducibility rule: a version is analyzed at one fixed commit).
"""
import os
import re

from . import dual as DU
from . import inventory as INV
from . import metadata_only as MO
from .util import canonical_json, iso, parse_iso, read_json, sha256_text, write_json

STATE_SCHEMA = "adp-backfill-state/v1"
STATE_FILE = "backfill-state.json"
STATUSES = ("PENDING", "IN_PROGRESS", "PREPARED", "DONE", "FAILED", "SKIPPED")
TIERS = ("DETAILED", "STANDARD", "METADATA_ONLY")
FEATURE_BULLETS_DETAILED = 3
DUAL_RUNS_PER_ANALYZED_VERSION = 3  # Agent A, Agent B, Integration
HUMAN_START_FLAG = "--i-am-a-human-starting-a-historical-backfill"
NOT_MEASURED = {"status": "NOT_MEASURED", "value": None, "source": None}


class BackfillError(ValueError):
    pass


def classify_tier(v):
    """(tier, reason) from snapshot facts only."""
    if v["access"] != "OBTAINABLE":
        return "METADATA_ONLY", "no obtainable commit"
    if v["classification"] not in ("FORMAL_RELEASE", "TAG_ONLY_FORMAL_CANDIDATE"):
        return "METADATA_ONLY", "not a formal version (%s): publication awaits human judgment" % v["classification"]
    sec = v.get("section")
    if v["changelog"]["state"] != "SECTION_FOUND" or not sec or sec["nonblank_lines"] < 1:
        return "METADATA_ONLY", "CHANGELOG %s: official information insufficient for analysis" % v["changelog"]["state"]
    if sec["breaking_marker"]:
        return "DETAILED", "CHANGELOG section contains a breaking marker"
    if sec["feature_bullets"] >= FEATURE_BULLETS_DETAILED:
        return "DETAILED", "%d bullets under Added/Features (threshold %d)" % (sec["feature_bullets"], FEATURE_BULLETS_DETAILED)
    return "STANDARD", "non-empty CHANGELOG section without breaking marker"


def input_hash(v, snapshot):
    """Hash of everything that fixes the analysis input: version, commit, section hash and tier rule version."""
    sec = v.get("section") or {}
    return sha256_text(canonical_json({"repo": snapshot["repo"], "version": v["version"], "commit": v["commit_sha"],
                                       "section_sha256": sec.get("section_sha256"), "file_sha256": v["changelog"].get("file_sha256")}))


def item_key(version, commit, ihash):
    return "%s@%s@%s" % (version, commit or "NO_COMMIT", ihash[:16])


def _safe(version):
    if not re.match(r"^[A-Za-z0-9._-]{1,120}$", version) or ".." in version:
        raise BackfillError("unsafe version name")
    return version


def load_state(work_dir):
    p = os.path.join(work_dir, STATE_FILE)
    if not os.path.isfile(p):
        return None
    s = read_json(p)
    if s.get("schema_version") != STATE_SCHEMA:
        raise BackfillError("not a backfill state file")
    return s


def init_state(work_dir, snapshot, now, snapshot_sha256, versions=None):
    """Create the state from a COMPLETE snapshot. An INCOMPLETE snapshot is refused: the target list would be unreliable."""
    if snapshot.get("status") != "COMPLETE":
        raise BackfillError("snapshot status is %s: a historical backfill needs a COMPLETE inventory snapshot" % snapshot.get("status"))
    if os.path.isfile(os.path.join(work_dir, STATE_FILE)):
        # Found in the WP4 pilot: a second backfill-init over an existing state replaced every DONE item with PENDING, so the same
        # versions would have been analyzed again. An existing state is never overwritten; use a new work directory.
        raise BackfillError("%s already exists in %s: a backfill state is never overwritten (DONE items would be lost); use a new --work-dir"
                            % (STATE_FILE, work_dir))
    want = set(versions) if versions else None
    items = {}
    for v in snapshot["versions"]:
        if v["classification"] not in ("FORMAL_RELEASE", "TAG_ONLY_FORMAL_CANDIDATE") or v["access"] != "OBTAINABLE":
            continue  # prereleases, drafts, unknown formality and unobtainable versions are never targets
        if want is not None and v["version"] not in want:
            continue
        tier, why = classify_tier(v)
        ih = input_hash(v, snapshot)
        items[item_key(v["version"], v["commit_sha"], ih)] = {
            "version": v["version"], "commit_sha": v["commit_sha"], "input_sha256": ih, "tier": tier, "tier_reason": why,
            "section_sha256": (v.get("section") or {}).get("section_sha256"),
            "status": "PENDING", "attempts": 0, "started_at": None, "finished_at": None, "elapsed_seconds": None,
            "credits": dict(NOT_MEASURED), "error": None, "candidate": None}
    if want and {i["version"] for i in items.values()} != want:
        raise BackfillError("requested versions not eligible or not in the snapshot: %s" % sorted(want - {i["version"] for i in items.values()}))
    os.makedirs(work_dir, exist_ok=True)
    st = {"schema_version": STATE_SCHEMA, "repo": snapshot["repo"], "snapshot_fetched_at": snapshot["fetched_at"],
          "snapshot_sha256": snapshot_sha256, "created_at": iso(now), "mode": "HISTORICAL_BACKFILL_HUMAN_STARTED", "items": items}
    save_state(work_dir, st)
    return st


def save_state(work_dir, st):
    tmp = os.path.join(work_dir, STATE_FILE + ".tmp")
    write_json(tmp, st)
    os.replace(tmp, os.path.join(work_dir, STATE_FILE))  # atomic: an interruption never leaves a half-written state


def select_batch(st, batch_size, retry_failed=False, versions=None):
    """IN_PROGRESS items first (resume), then PENDING (and FAILED when asked), oldest snapshot order. DONE and SKIPPED never."""
    if not isinstance(batch_size, int) or isinstance(batch_size, bool) or batch_size < 1:
        raise BackfillError("batch size must be a positive integer")
    order = {"IN_PROGRESS": 0, "PENDING": 1, "FAILED": 2}
    ok = {"IN_PROGRESS", "PENDING"} | ({"FAILED"} if retry_failed else set())
    keys = [k for k, i in st["items"].items() if i["status"] in ok and (not versions or i["version"] in versions)]
    keys.sort(key=lambda k: (order[st["items"][k]["status"]], k))
    return keys[:batch_size]


def _done_commits(st):
    return {i["version"]: i["commit_sha"] for i in st["items"].values() if i["status"] == "DONE"}


def metadata_candidate(v, item, repo):
    """Facts only. No summary, no importance, no generated prose. Publication needs the contract check and human approval."""
    return {"schema_version": "adp-backfill-candidate/v1", "kind": "METADATA_ONLY", "version": v["version"], "commit_sha": v["commit_sha"],
            "published_at": v["published_at"], "published_at_source": v["published_at_source"], "classification": v["classification"],
            "release_url": v["release_url"], "permalink": "https://github.com/%s/commit/%s" % (repo, v["commit_sha"]) if v["commit_sha"] else None,
            "tier_reason": item["tier_reason"], "summary": None,
            # Metadata-only contract (adp.metadata_only): a separate record kind, never an AI-analyzed one. No analysis is generated.
            "record_kind": "METADATA_ONLY", "release_classification": MO.release_class(v), "analysis_state": "NOT_ANALYZED",
            "github_release_exists": v["has_release"], "reason_not_analyzable": dict(zip(("code", "detail"), MO.reason_for(v))),
            "publishable": False, "publication_contract_check": "NOT_EXECUTED", "human_approval": "NOT_GRANTED",
            "requires_before_publication": ["publication contract check for METADATA_ONLY entries", "human approval (not set by this tool)"]}


def process_batch(work_dir, snapshot, now, batch_size, clock=None, retry_failed=False, prepare=None, snapshot_sha256=None, versions=None):
    """Prepare up to `batch_size` items. Returns {"processed": [...], "skipped_duplicates": [...], "remaining": n}.
    `prepare(item, snapshot_version, item_dir)` is an injectable hook that writes the per-version work item for the dual engine
    (default: write work-item.json). Items are saved after every version, so an interruption loses at most the current one.
    DONE items are never touched (duplicate-analysis prevention)."""
    st = load_state(work_dir)
    if st is None:
        raise BackfillError("no state: run backfill-init first")
    if snapshot.get("status") != "COMPLETE":
        raise BackfillError("snapshot status is %s, not COMPLETE" % snapshot.get("status"))
    if snapshot_sha256 is not None and snapshot_sha256 != st.get("snapshot_sha256"):
        raise BackfillError("snapshot file differs from the one used by backfill-init (sha256 mismatch)")
    by_ver = {v["version"]: v for v in snapshot["versions"]}
    prepare = prepare or default_prepare
    clock = clock or (lambda: now)
    done, out = _done_commits(st), {"processed": [], "skipped_duplicates": []}
    for k in select_batch(st, batch_size, retry_failed, set(versions) if versions else None):
        it = st["items"][k]
        v = by_ver.get(it["version"])
        if v is None or v["commit_sha"] != it["commit_sha"] or input_hash(v, snapshot) != it["input_sha256"]:
            it.update(status="FAILED", error="SNAPSHOT_MISMATCH: the snapshot no longer matches this item")
            save_state(work_dir, st)
            continue
        if it["version"] in done and done[it["version"]] != it["commit_sha"]:
            it.update(status="FAILED", error="COMMIT_MISMATCH: version already DONE at another commit")
            save_state(work_dir, st)
            continue
        if it["version"] in done:
            it.update(status="SKIPPED", error="DUPLICATE: already DONE for this version and commit")
            out["skipped_duplicates"].append(k)
            save_state(work_dir, st)
            continue
        t0 = clock()
        it.update(status="IN_PROGRESS", attempts=it["attempts"] + 1, started_at=it["started_at"] or iso(t0), error=None)
        save_state(work_dir, st)
        try:
            item_dir = os.path.join(work_dir, "items", _safe(it["version"]))
            os.makedirs(item_dir, exist_ok=True)
            if it["tier"] == "METADATA_ONLY":
                cand = metadata_candidate(v, it, snapshot["repo"])
                os.makedirs(os.path.join(work_dir, "candidates"), exist_ok=True)
                write_json(os.path.join(work_dir, "candidates", _safe(it["version"]) + ".json"), cand)
                it.update(status="DONE", candidate={"kind": "METADATA_ONLY", "publishable": False, "human_approval": "NOT_GRANTED"})
                done[it["version"]] = it["commit_sha"]
            else:
                prepare(it, v, item_dir)
                it.update(status="PREPARED")
        except (OSError, ValueError) as e:
            it.update(status="FAILED", error=str(e)[:200])
        t1 = clock()
        if it["status"] in ("DONE", "FAILED"):
            it.update(finished_at=iso(t1), elapsed_seconds=int((t1 - t0).total_seconds()))
        save_state(work_dir, st)
        out["processed"].append(k)
    out["remaining"] = sum(1 for i in st["items"].values() if i["status"] in ("PENDING", "IN_PROGRESS"))
    return out


def default_prepare(item, v, item_dir):
    """Write the work item the operator hands to the dual engine: fixed commit, tier and input hash. No model call."""
    write_json(os.path.join(item_dir, "work-item.json"), {
        "schema_version": "adp-backfill-work-item/v1", "version": item["version"], "fixed_commit": item["commit_sha"],
        "input_sha256": item["input_sha256"], "tier": item["tier"], "tier_reason": item["tier_reason"],
        "section": v.get("section"), "next_steps": [
            "analyze-prepare for this version pinned to fixed_commit (writes analysis-input/)", "dual-prepare, Agent A, Agent B, Integration, dual-ingest",
            "backfill-complete with the --out directory of dual-ingest"],
        "tier_depth": "full dual analysis with Change Coverage" if item["tier"] == "DETAILED" else "dual analysis, concise sections"})


def section_sha256_of_bundle(bundle):
    """Hash of the CHANGELOG section as the inventory computes it: the non-blank lines after the version heading, stripped, joined by LF."""
    lines = [ln["text"] for ch in (bundle.get("changelog_section") or {}).get("chunks") or [] for ln in ch["lines"]]
    return sha256_text("\n".join(t.strip() for t in lines[1:] if t.strip())) if lines else None


def bundle_link_problems(bundle, item):
    """Problems linking an analysis bundle to a backfill item: the bundle was made at the item's fixed commit from the same section."""
    sec = bundle.get("changelog_section") or {}
    out = []
    if sec.get("commit_sha") != item["commit_sha"]:
        out.append("bundle CHANGELOG commit %s differs from the fixed commit" % str(sec.get("commit_sha"))[:12])
    if sec.get("truncated") or sec.get("unanalyzed_ranges"):
        out.append("bundle did not hold the whole CHANGELOG section")
    want = item.get("section_sha256")
    if want is None:
        out.append("item has no section_sha256 (state from an older backfill-init): the section link cannot be verified")
    elif section_sha256_of_bundle(bundle) != want:
        out.append("bundle CHANGELOG section differs from the inventory snapshot (section_sha256)")
    return out


def _dual_result_problems(it, version, out_dir, input_manifest_dir=None):
    """Problems (list of strings) of a dual-ingest result for the item's version: bundle at the fixed commit, manifest agreement,
    accepted update, re-verified stored record, attestation and a Quality Gate verdict of PASS or REVIEW."""
    problems = []
    try:
        man = DU.load_manifest(out_dir)
        summ = read_json(os.path.join(out_dir, "ingest-summary.json"))
        pins = [u for u in man["updates"].values() if u.get("target_version") in (version, version.lstrip("vV"))]
        if len(pins) != 1:
            problems.append("dual manifest has no single update for %s" % version)
        else:
            if pins[0].get("fixed_commit") != it["commit_sha"]:
                problems.append("bundle commit %s differs from the fixed commit" % pins[0].get("fixed_commit"))
            uid = next(u for u, x in man["updates"].items() if x is pins[0])
            # The item's input_sha256 hashes snapshot facts (repo, version, commit, section and file hashes). The bundle's input_sha256
            # hashes the whole bundle. They are different hashes of different things and never equal. The link between the two is the
            # fixed commit and the CHANGELOG section: recompute the section hash from the bundle lines and compare it with the snapshot's.
            problems += bundle_link_problems(read_json(os.path.join(out_dir, "analysis-input", uid + ".json")), it)
            if uid not in summ.get("accepted", []):
                problems.append("update %s not accepted by ingest" % uid)
            # do not trust the hand-editable summary: re-verify the evidence and the stored record
            rec = read_json(os.path.join(out_dir, "run", "updates", uid + ".json"))
            problems += ["re-verification: " + p for p in DU.delivery_problems(out_dir, uid, rec, expect_dual=True)]
            if DU.attestation_problems(man):
                problems.append("process independence not attested")
            if ((rec.get("source_metadata") or {}).get("dual_analysis") or {}).get("process_independence_attestation") != "ATTESTED":
                problems.append("record is not ATTESTED")
        if input_manifest_dir:  # new analyses: a Reproducible Input Manifest bound to this run is required (added to, never replacing, the checks above)
            from . import input_manifest as IM
            problems += ["input manifest: " + p for p in IM.require_manifests(input_manifest_dir, out_dir)]
        if summ.get("gate_verdict") not in ("PASS", "REVIEW"):
            problems.append("Quality Gate verdict %s" % summ.get("gate_verdict"))
        if summ.get("failed_dual") or (summ.get("dual") or {}).get("refused"):
            problems.append("dual engine refused an update")
        if (summ.get("dual") or {}).get("model_called_by_python") is not False:
            problems.append("dual summary missing")
    except (DU.DualError, OSError, ValueError, KeyError) as e:
        problems.append("dual result unreadable: %s" % str(e)[:80])
    return problems


def complete_item(work_dir, version, out_dir, now, clock=None, credits=None, agent_seconds=None, revision=False, input_manifest_dir=None):
    """Mark a PREPARED item DONE after verifying the dual-ingest result: the version's bundle is at the fixed commit, the dual
    manifest agrees, the update is accepted and the Quality Gate verdict is PASS or REVIEW. Otherwise the item becomes FAILED.
    `credits` is {"value": n, "source": "..."} only when a platform reported it; otherwise NOT_MEASURED.
    `revision=True` is the explicit re-complete path for a DONE item (see revise_item): it never changes a DONE item on failure."""
    if revision:
        return revise_item(work_dir, version, out_dir, now, clock, credits, agent_seconds)
    st = load_state(work_dir)
    if st is None:
        raise BackfillError("no state")
    keys = [k for k, i in st["items"].items() if i["version"] == version and i["status"] in ("PREPARED", "FAILED")]
    if len(keys) != 1:
        raise BackfillError("version %s has no single PREPARED or FAILED item" % version)
    it = st["items"][keys[0]]
    problems = _dual_result_problems(it, version, out_dir, input_manifest_dir)
    clock = clock or (lambda: now)
    t1 = clock()
    cr = dict(NOT_MEASURED)
    if credits and credits.get("source"):
        cr = {"status": "REPORTED", "value": credits.get("value"), "source": credits["source"]}
    if problems:
        it.update(status="FAILED", error="; ".join(problems)[:300])
    else:
        it.update(status="DONE", error=None, candidate={"kind": "ANALYZED", "out_dir": os.path.abspath(out_dir), "publishable": False,
                                                        "publication_gate": "NOT_EXECUTED", "human_approval": "NOT_GRANTED"})
    it.update(finished_at=iso(t1), credits=cr)
    if isinstance(agent_seconds, (int, float)) and not isinstance(agent_seconds, bool) and agent_seconds > 0:
        # Sum of the run times the agents themselves reported (REPORTED). `elapsed_seconds` is only the span between the item's first
        # start and this call: it is a replay artifact when deterministic stages are re-run, so estimates prefer the agent figure.
        it["agent_seconds"] = {"status": "REPORTED", "value": int(agent_seconds), "source": "date -u stamps reported by the agent runs"}
    # elapsed since the item first started; the clock is the caller's wall time, not a platform measurement of agent time
    it["elapsed_seconds"] = int((t1 - parse_iso(it["started_at"])).total_seconds()) if it.get("started_at") else None
    save_state(work_dir, st)
    return it


def _input_hashes(man):
    return {u: x.get("input_sha256") for u, x in man["updates"].items()}


def revise_item(work_dir, version, out_dir, now, clock=None, credits=None, agent_seconds=None):
    """Explicit re-complete of a DONE item with a later REVISION of the same pinned input (backfill-complete --revision).
    Accepted only when the item is DONE as ANALYZED, `out_dir` is another dual directory than the recorded candidate, its manifest pins
    the same input hashes, its Integration run carries a registered validator-feedback revision made after the recorded run, and the
    full verification of complete_item passes. The previous candidate is kept in item["revisions"]. On any problem the DONE item is
    left untouched and BackfillError lists the problems. Duplicate prevention for the key (version, commit, input hash) is unchanged."""
    st = load_state(work_dir)
    if st is None:
        raise BackfillError("no state")
    keys = [k for k, i in st["items"].items() if i["version"] == version and i["status"] == "DONE"]
    if len(keys) != 1:
        raise BackfillError("version %s has no single DONE item to revise" % version)
    it = st["items"][keys[0]]
    cand = it.get("candidate") or {}
    if cand.get("kind") != "ANALYZED" or not cand.get("out_dir"):
        raise BackfillError("version %s is not DONE as ANALYZED: nothing to revise" % version)
    problems = []
    if os.path.abspath(out_dir) == os.path.abspath(cand["out_dir"]):
        problems.append("--out is the directory of the recorded candidate: a revision needs its own dual directory")
    else:
        try:
            old, new = DU.load_manifest(cand["out_dir"]), DU.load_manifest(out_dir)
            if _input_hashes(old) != _input_hashes(new):
                problems.append("the revised run does not pin the same input as the recorded one")
            ri, oi = new["runs"]["INTEGRATION"], old["runs"]["INTEGRATION"]
            if not ri.get("revisions"):
                problems.append("the Integration run of --out has no registered revision")
            elif ri.get("registered_at", "") <= oi.get("registered_at", "") or ri.get("session_ref") == oi.get("session_ref"):
                problems.append("the Integration revision is not later than, or has the same session label as, the recorded run")
            for r in ("A", "B"):
                if new["runs"][r].get("outputs") != old["runs"][r].get("outputs"):
                    problems.append("Agent %s output differs from the recorded run: only Integration may be revised" % r)
        except (DU.DualError, OSError, ValueError, KeyError) as e:
            problems.append("dual manifest unreadable: %s" % str(e)[:80])
        problems += _dual_result_problems(it, version, out_dir)
    if problems:
        raise BackfillError("revision of %s refused, the DONE item is unchanged: %s" % (version, "; ".join(problems)[:400]))
    clock = clock or (lambda: now)
    t1 = clock()
    prev = {k: it.get(k) for k in ("candidate", "finished_at", "credits", "agent_seconds", "elapsed_seconds")}
    it.setdefault("revisions", []).append({"revision": len(it.get("revisions", [])) + 1, "revised_at": iso(t1),
                                           "kind": "VALIDATOR_FEEDBACK_REVISION", "previous": prev})
    it.update(candidate={"kind": "ANALYZED", "out_dir": os.path.abspath(out_dir), "publishable": False,
                         "publication_gate": "NOT_EXECUTED", "human_approval": "NOT_GRANTED"}, finished_at=iso(t1), error=None)
    cr = dict(NOT_MEASURED)
    if credits and credits.get("source"):
        cr = {"status": "REPORTED", "value": credits.get("value"), "source": credits["source"]}
    it["credits"] = cr
    if isinstance(agent_seconds, (int, float)) and not isinstance(agent_seconds, bool) and agent_seconds > 0:
        it["agent_seconds"] = {"status": "REPORTED", "value": int(agent_seconds), "source": "date -u stamps reported by the agent runs (revision only)"}
    save_state(work_dir, st)
    return it


def status_counts(st):
    c = {s: 0 for s in STATUSES}
    t = {x: 0 for x in TIERS}
    for i in st["items"].values():
        c[i["status"]] += 1
        t[i["tier"]] += 1
    return {"by_status": c, "by_tier": t, "total": len(st["items"])}


def estimate(st):
    """Effort and cost of a FULL backfill from version counts. All derived numbers are INFERENCE. Credits stay NOT_MEASURED unless
    at least one completed item has platform-reported credits; then the mean per analyzed version is used (INFERENCE)."""
    t = status_counts(st)["by_tier"]
    analyzed = t["DETAILED"] + t["STANDARD"]
    reported = [i["credits"]["value"] for i in st["items"].values()
                if i["status"] == "DONE" and i["tier"] != "METADATA_ONLY" and i["credits"].get("status") == "REPORTED" and isinstance(i["credits"].get("value"), (int, float))]
    secs = [(i.get("agent_seconds") or {}).get("value") if i.get("agent_seconds") else i.get("elapsed_seconds")
            for i in st["items"].values() if i["status"] == "DONE" and i["tier"] != "METADATA_ONLY"]
    secs = [x for x in secs if isinstance(x, int)]
    est = {"label": "INFERENCE", "versions_by_tier": t, "analyzed_versions": analyzed,
           "agent_runs": analyzed * DUAL_RUNS_PER_ANALYZED_VERSION, "metadata_only_versions_without_analysis": t["METADATA_ONLY"],
           "human_review_items": analyzed + t["METADATA_ONLY"]}
    if reported:
        mean = sum(reported) / len(reported)
        est["credits"] = {"status": "INFERENCE", "basis": "mean of %d reported items" % len(reported), "mean_per_version": mean, "total": mean * analyzed}
    else:
        est["credits"] = {"status": "NOT_MEASURED", "total": None, "basis": "no platform-reported credits recorded"}
    if secs:
        m = sum(secs) / len(secs)
        est["wall_seconds"] = {"status": "INFERENCE", "basis": "mean of %d completed items (agent-reported seconds where given, else operator wall time)" % len(secs), "mean_per_version": m, "total": m * analyzed}
    else:
        est["wall_seconds"] = {"status": "NOT_MEASURED", "total": None, "basis": "no completed analyzed item yet"}
    return est
