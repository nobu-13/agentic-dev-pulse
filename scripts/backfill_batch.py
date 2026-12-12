#!/usr/bin/env python3
"""Deterministic orchestration helper for the Historical Backfill (WP6). No model call, no analysis text, no network of its own.

The orchestrator launches Agent A, Agent B and Integration as separate runs. This script only runs the existing deterministic
commands around them (backfill-run, analyze-prepare, dual-*, agent-check, backfill-complete, deliver dry run) and keeps files
that make the work resumable. It never pushes, never sets HUMAN_APPROVED and never writes data/site-data/.

Subcommands (all idempotent; a repeated call continues where the last one stopped):
  prepare    pick at most 3 versions (required order, or --version), backfill-run, analyze-prepare, dual-prepare, A/B workspaces and prompts
  integrate  collect and register A and B, dual-integration-prepare, Integration workspace and prompt
  finish     collect and register Integration, dual-ingest (Quality Gate), verbatim check, deliver dry run, backfill-complete;
             with verbatim warnings: a revision workspace, REVISION_REQUEST.md and a revision prompt instead of completing
  prepare-agent-revision  --version V --role A|B: for a version FAILED only because an agent output fails the validators, an in-place
             validator-feedback revision of that agent output (REVISION_REQUEST.md with the errors only, a revision prompt) and the
             version goes back to PREPARED / AGENTS_READY (the FAILED reason stays in history). The next `integrate` re-collects and
             registers the revision with dual-register-run --revision. A DONE version is never reset.
  reset-failed  --version V [--version W] --fixed TEXT: a version FAILED because of a code or helper defect that is now fixed goes back to
             PENDING / SELECTED (the FAILED reason stays in failure_history); then run `prepare`. Refused for DONE versions and for
             versions whose agent workspace holds output.
  Instructions: every workspace carries INSTRUCTIONS.md. The sha256 used by each role (A, B, Integration, revisions) is recorded in the
             manifest (`instructions`) and in PROGRESS.md. `prepare` rebuilds the workspaces of a version whose instructions are stale when no
             agent output exists yet (the old root is kept as workspace-stale-<sha12>); a workspace that has output is never touched.
             `integrate` and `finish` refuse to mix instruction versions within one version unless --accept-instruction-mix is given
             (the mix is then recorded in the manifest).
  status     backfill-status plus PROGRESS.md (work copy and committed copy)
  metadata   Metadata-only candidates without AI, with their gate check, for review (never published)

Layout under --wp6 (default /projects/sandbox/adp-backfill-work/wp6):
  batch-<n>/manifest.json   versions with role, ws, uid, run_id and prompt per run
  <version>/work, workspace, prompts/, timings.json (written by the orchestrator), result.json
  <version>/work-rev<k>, workspace-rev<k>   Integration revision k

Stop conditions per version (the version becomes FAILED through the backfill state with a reason; other versions go on):
source terms or collection failure, pinned commit mismatch, bundle inconsistency, collect or register refusal, dual-ingest refusal,
Quality Gate BLOCK, delivery dry run refusal, backfill-complete refusal. `--fail VERSION=REASON` records an agent failure, a platform
limit or a credit shortage that the orchestrator observed. A snapshot that differs from the one in the state stops everything (exit 3).
An agent output that is missing is WAITING (nothing changes). An agent output that fails agent-check is NEEDS_FIX (nothing changes).
Exit codes: 0 all requested versions advanced, 1 some version waiting, needing a fix or FAILED, 2 cannot run, 3 system-wide inconsistency.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))
from adp import backfill as BF  # noqa: E402
from adp import inventory as INV  # noqa: E402
from adp import metadata_only as MO  # noqa: E402
from adp.registry import Registry  # noqa: E402
from adp.util import iso, read_json, sha256_bytes, sha256_text, utc_now, write_json  # noqa: E402

WORK_ROOT = "/projects/sandbox/adp-backfill-work"
MAX_BATCH = 3
PACKAGE = "aidlc"
TRACKER_REPO = "nobu-13/agentic-dev-pulse"
MAX_INPUT_CHARS = 40000
TEMPLATE_DIR = os.path.join(ROOT, "docs", "evidence", "phase-1", "dual-agent-optimization", "prompts")
PROGRESS_COMMITTED = os.path.join(ROOT, "docs", "evidence", "phase-1", "backfill-readiness", "backfill", "PROGRESS.md")
INSTRUCTIONS_PATH = os.path.join(ROOT, "docs", "ops", "agentic-analysis-instructions.md")
# Instruction revisions of docs/ops/agentic-analysis-instructions.md since 8fe8137 (sha256 prefix -> commit and meaning).
INSTRUCTION_REVISIONS = (("665828375454", "8fe8137", "baseline"),
                         ("43f0d17ef407", "981d5f5", "WP3 rules 10 to 13 (own wording, reference units, MINOR reason, ja/en parity)"),
                         ("95de5d2281ba", "5c47282", "rule 9: agent-check VERBATIM_RUN_OVER_QUOTE_LIMIT warning hint"),
                         ("e77c86c9da5e", "d42393c", "rule 5: scheme strings in code spans count as URLs (hint for an existing check)"))
# v2.12.0 was finished in WP4 before the batch helper existed: shas read from the WP4 workspaces (A, B, Integration, revision 1).
HISTORICAL_INSTRUCTIONS = {"v2.12.0": {"A": "43f0d17ef407d36040581f13724704f4f96fe6db41819436abdd5f716bb92788",
                                       "B": "43f0d17ef407d36040581f13724704f4f96fe6db41819436abdd5f716bb92788",
                                       "INTEGRATION": "43f0d17ef407d36040581f13724704f4f96fe6db41819436abdd5f716bb92788",
                                       "INTEGRATION_REV1": "95de5d2281ba3647b650c26d8ca2d0fd2154ec7704039e426440fa0cbb562beb"}}
ROLE_DIR = {"A": "agent-A", "B": "agent-B", "INTEGRATION": "integration"}
INGEST_PRODUCTS = ("run", "dual-final", "site-data", "ingest-summary.json", "dual-ingest-summary.json", "gate-result.json")
VERBATIM_RE = re.compile(r"^VERBATIM_RUN_OVER_QUOTE_LIMIT: (\S+) (en|ja) repeats (\d+) consecutive")
NOTES = ("v2.10.0 pilot result: NOT_REUSED. It was written under older instructions (before the verbatim, own-wording and ja/en rules), "
         "so the version is analyzed again in its turn.",
         "Metadata-only versions (v0.1.0 to v0.1.6) get no AI analysis: facts candidates from `metadata --record-state`, gate_check PASS, publishable false, human approval NOT_GRANTED.",
         "v2.12.0 was finished in WP4 (one Integration revision); its evidence is under docs/evidence/phase-1/backfill-readiness/wp4-rev1.")


class SystemInconsistency(Exception):
    """Something that makes every later step unreliable: the whole run stops."""


class Result:
    def __init__(self, rc, out="", err=""):
        self.rc, self.out, self.err = rc, out, err


def subprocess_cli(args, timeout=1500):
    env = dict(os.environ, PYTHONPATH=os.path.join(ROOT, "src"))
    try:
        p = subprocess.run([sys.executable, "-m", "adp.cli"] + list(args), cwd=ROOT, env=env, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return Result(124, "", "timeout after %ds (platform limit)" % timeout)
    return Result(p.returncode, p.stdout, p.stderr)


class Ctx:
    def __init__(self, work_root=WORK_ROOT, cli=None, now=None, repo_slug=TRACKER_REPO, session_prefix="subagent_coder", log=None):
        self.work_root = work_root
        self.bf = os.path.join(work_root, "backfill")
        self.snapshot = os.path.join(work_root, "inventory", "aidlc-inventory-snapshot.json")
        self.wp6 = os.path.join(work_root, "wp6")
        self.cli = cli or subprocess_cli
        self.now = now or utc_now
        self.repo_slug = repo_slug
        self.session_prefix = session_prefix
        self.log = log or (lambda m: print(m))
        self.data_dir = os.path.join(self.wp6, "empty-data")  # never created: no published items are excluded
        self.progress_committed = PROGRESS_COMMITTED
        self.instructions_path = INSTRUCTIONS_PATH

    def vdir(self, version):
        return os.path.join(self.wp6, BF._safe(version))

    def manifest_path(self, n):
        return os.path.join(self.wp6, "batch-%d" % n, "manifest.json")


def uid_of(version, tag_only=False):
    """Update id of the analysis candidate: a formal Release is aidlc-release-<v>, a Tag-only version is aidlc-tag-<v> (adapters._tags)."""
    return "aidlc-%s-%s" % ("tag" if tag_only else "release", version)


def uid_for(snapshot, version):
    by = {v["version"]: v for v in snapshot["versions"]}
    return uid_of(version, tag_only=MO.release_class(by[version]) == "TAG_ONLY")


def collection_failure_label(r):
    """Failure label of an analyze-prepare refusal. Only a collection state that is not COMPLETE, or a timeout, is attributed to access or
    platform; a refusal of the selection or of the bundle build is a code path result and is labelled as such. Never nonexistence."""
    msg = short(r)
    if r.rc == 124:
        return "PLATFORM_LIMIT (analyze-prepare timeout): %s" % msg
    if "not a NEW/CONTENT_UPDATE candidate" in msg:
        return "SELECTION_REFUSED (analyze-prepare did not accept the update id as a NEW/CONTENT_UPDATE candidate; not a source or access result): rc=%d %s" % (r.rc, msg)
    if re.search(r"state=(COLLECTION_FAILED|COLLECTION_PARTIAL|NOT_ENABLED)|remote published state unreadable", r.out + r.err):
        return "COLLECTION_FAILED (source terms, access or platform limit): rc=%d %s" % (r.rc, msg)
    return "ANALYZE_PREPARE_REFUSED (cause not classified as source or access): rc=%d %s" % (r.rc, msg)


def snapshot_sha(ctx):
    with open(ctx.snapshot, "rb") as f:
        return sha256_bytes(f.read())


def check_system(ctx):
    """The snapshot must be the one the backfill state was created from. Otherwise stop everything."""
    st = BF.load_state(ctx.bf)
    if st is None:
        raise SystemInconsistency("no backfill state in %s" % ctx.bf)
    if snapshot_sha(ctx) != st.get("snapshot_sha256"):
        raise SystemInconsistency("inventory snapshot differs from the one in the backfill state (sha256 mismatch)")
    return st


def items_of(st, version):
    return [(k, i) for k, i in st["items"].items() if i["version"] == version]


def _ver_key(v):
    return tuple(int(x) for x in re.findall(r"\d+", v.split("-")[0]))


def order_targets(snapshot, st):
    """Analyzable versions that still need work, in the required order: formal Releases newest first (published_at), then Tag-only
    newest first (version). Metadata-only tier is never listed here. DONE, FAILED and SKIPPED items are not listed."""
    by = {v["version"]: v for v in snapshot["versions"]}
    formal, tags = [], []
    for it in st["items"].values():
        if it["tier"] == "METADATA_ONLY" or it["status"] not in ("PENDING", "IN_PROGRESS", "PREPARED"):
            continue
        v = by[it["version"]]
        (tags if v["classification"] == "TAG_ONLY_FORMAL_CANDIDATE" else formal).append(v)
    formal.sort(key=lambda v: (v["published_at"] or "", _ver_key(v["version"])), reverse=True)
    tags.sort(key=lambda v: _ver_key(v["version"]), reverse=True)
    return [v["version"] for v in formal + tags]


def batch_numbers(ctx):
    if not os.path.isdir(ctx.wp6):
        return []
    return sorted(int(m.group(1)) for n in os.listdir(ctx.wp6) for m in [re.match(r"^batch-(\d+)$", n)] if m)


def load_manifest(ctx, n):
    p = ctx.manifest_path(n)
    return read_json(p) if os.path.isfile(p) else None


def save_manifest(ctx, man):
    p = ctx.manifest_path(man["batch"])
    os.makedirs(os.path.dirname(p), exist_ok=True)
    write_json(p, man)


def versions_in_manifests(ctx):
    seen = {}
    for n in batch_numbers(ctx):
        for v in load_manifest(ctx, n)["versions"]:
            seen[v] = n
    return seen


def find_entry(ctx, version):
    for n in reversed(batch_numbers(ctx)):
        man = load_manifest(ctx, n)
        if version in man["versions"]:
            return man, man["versions"][version]
    return None, None


def fail_version(ctx, man, version, reason):
    """Mark the version FAILED in the backfill state (reason recorded) and in the manifest. A DONE item is never changed."""
    st = BF.load_state(ctx.bf)
    for _, it in items_of(st, version):
        if it["status"] == "DONE":
            ctx.log("%s: refused to mark a DONE version FAILED" % version)
            return False
        it.update(status="FAILED", error=reason[:300], finished_at=iso(ctx.now()))
    BF.save_state(ctx.bf, st)
    if man is not None and version in man["versions"]:
        man["versions"][version].update(status="FAILED", failure=reason[:300])
        save_manifest(ctx, man)
    ctx.log("%s: FAILED: %s" % (version, reason[:300]))
    return True


def short(res):
    return (res.err.strip() or res.out.strip()).replace("\n", " ")[:200]


def render(template_name, **kw):
    with open(os.path.join(TEMPLATE_DIR, template_name), encoding="utf-8") as f:
        return f.read().format(**kw)


def write_text(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return sha256_text(text)


def run_entry(entry, role, ws, run_id, prompt_path):
    entry["runs"] = [r for r in entry.get("runs", []) if r["role"] != role] + [
        {"role": role, "ws": ws, "uid": entry["uid"], "run_id": run_id, "prompt": prompt_path}]
    entry["runs"].sort(key=lambda r: ("A", "B", "INTEGRATION").index(r["role"]))


def dual_manifest(work):
    return read_json(os.path.join(work, "dual-run-manifest.json"))


# ------------------------------------------------------------------------------------------------------ instructions
def file_sha(path):
    try:
        with open(path, "rb") as f:
            return sha256_bytes(f.read())
    except OSError:
        return None


def has_output(ws):
    od = os.path.join(ws, "output")
    return os.path.isdir(od) and bool(os.listdir(od))


def record_instruction(entry, key, ws):
    """Record the sha256 of the INSTRUCTIONS.md that a role workspace holds (the file on disk is the truth; a revision has its own key)."""
    sha = file_sha(os.path.join(ws, "INSTRUCTIONS.md"))
    entry.setdefault("instructions", {}).setdefault("roles", {})[key] = sha
    return sha


def refresh_stale_workspaces(ctx, entry, version, root, work):
    """Agent workspaces built with older instructions are rebuilt only if neither has output and no run is registered.
    The old root is kept next to the new one. Returns True when a rebuild is needed (the caller builds the workspaces)."""
    cur = file_sha(ctx.instructions_path)
    dirs = [os.path.join(root, ROLE_DIR[r]) for r in ("A", "B")]
    if not all(os.path.isdir(d) for d in dirs):
        return False
    shas = [file_sha(os.path.join(d, "INSTRUCTIONS.md")) for d in dirs]
    if all(x == cur for x in shas):
        return False
    if any(has_output(d) or os.path.isfile(os.path.join(d, "REVISION_REQUEST.md")) for d in dirs) or any(
            r["status"] != "PLANNED" for r in (dual_manifest(work)["runs"][x] for x in ("A", "B"))):
        ctx.log("%s: stale instructions but an agent already has output or a run: workspace NOT touched" % version)
        return False
    old = shas[0] or "none"
    dest = "%s-stale-%s" % (root, old[:12])
    n = 1
    while os.path.exists(dest):
        n += 1
        dest = "%s-stale-%s-%d" % (root, old[:12], n)
    os.rename(root, dest)
    entry.setdefault("instruction_rebuilds", []).append({"at": iso(ctx.now()), "from_sha256": shas, "to_sha256": cur, "kept_as": dest,
                                                         "reason": "instructions changed before any agent output existed"})
    entry.get("instructions", {}).get("roles", {}).pop("A", None)
    entry.get("instructions", {}).get("roles", {}).pop("B", None)
    ctx.log("%s: instructions %s -> %s: agent workspaces rebuilt (old root kept as %s)" % (version, old[:12], (cur or "none")[:12], os.path.basename(dest)))
    return True


def mix_problem(ctx, entry, version, current_ws_by_role):
    """None, or a description when the roles of this version do not share one instruction sha. `current_ws_by_role` maps a role key
    to the workspace path that will be used or is in use now (Integration may not exist yet: its sha is the one the repo file would give)."""
    shas = {}
    for key, ws in current_ws_by_role.items():
        shas[key] = file_sha(os.path.join(ws, "INSTRUCTIONS.md")) if ws else file_sha(ctx.instructions_path)
    if len(set(shas.values())) == 1 and None not in shas.values():
        entry.setdefault("instructions", {})["version_sha256"] = next(iter(shas.values()))
        return None
    return ", ".join("%s=%s" % (k, (v or "missing")[:12]) for k, v in sorted(shas.items()))


def accept_mix(ctx, entry, version, problem, a):
    if (entry.get("instructions", {}).get("mix_accepted") or {}).get("roles") == problem:
        return True  # accepted explicitly before, same mix
    if not getattr(a, "accept_instruction_mix", False):
        ctx.log("%s: INSTRUCTION_MIX refused (%s); same instructions for A, B and Integration are required. "
                "Use --accept-instruction-mix to record the mix and go on" % (version, problem))
        entry["note"] = "instruction versions differ within the version: " + problem
        return False
    entry.setdefault("instructions", {})["mix_accepted"] = {"at": iso(ctx.now()), "roles": problem}
    ctx.log("%s: instruction mix accepted explicitly and recorded (%s)" % (version, problem))
    return True


def observe_instructions(entry):
    """Fill the `instructions.roles` of a manifest entry from the workspaces on disk (read only). Existing values are kept."""
    root = entry.get("workspace_root")
    if not root:
        return
    for key, d in (("A", "agent-A"), ("B", "agent-B"), ("INTEGRATION", "integration")):
        if os.path.isfile(os.path.join(root, d, "INSTRUCTIONS.md")):
            record_instruction(entry, key, os.path.join(root, d))
    for r in entry.get("revisions", []):
        if os.path.isfile(os.path.join(r["ws"], "INSTRUCTIONS.md")):
            record_instruction(entry, "INTEGRATION_REV%d" % r["revision"], r["ws"])


# ------------------------------------------------------------------------------------------------------------- prepare
def select_versions(ctx, st, snapshot, explicit, size):
    if size > MAX_BATCH or size < 1:
        raise ValueError("a batch holds 1 to %d versions" % MAX_BATCH)
    if explicit:
        if len(explicit) > MAX_BATCH:
            raise ValueError("at most %d versions per batch" % MAX_BATCH)
        for v in explicit:
            its = items_of(st, v)
            if len(its) != 1 or its[0][1]["tier"] == "METADATA_ONLY" or its[0][1]["status"] == "DONE":
                raise ValueError("%s is not an analyzable, unfinished target" % v)
        return list(explicit)
    taken = versions_in_manifests(ctx)
    return [v for v in order_targets(snapshot, st) if v not in taken][:size]


def prepare_version(ctx, man, version):
    entry = man["versions"][version]
    st = BF.load_state(ctx.bf)
    (key, item), = items_of(st, version)
    if item["status"] == "DONE":
        entry["status"] = "DONE"
        ctx.log("%s: already DONE, not prepared again" % version)
        return True
    if item["status"] == "FAILED":
        entry.update(status="FAILED", failure=item["error"])
        return False
    vd, uid = ctx.vdir(version), entry["uid"]
    work, root = os.path.join(vd, "work"), os.path.join(vd, "workspace")
    bundle_path = os.path.join(work, "analysis-input", uid + ".json")
    if not os.path.isfile(bundle_path):
        r = ctx.cli(["analyze-prepare", "--package", PACKAGE, "--out", work, "--local-enable", "--select", uid,
                     "--max-input-chars", str(MAX_INPUT_CHARS), "--data-dir", ctx.data_dir])
        if r.rc != 0 or "state=COMPLETE" not in r.out or not os.path.isfile(bundle_path):
            fail_version(ctx, man, version, collection_failure_label(r))
            return False
    bundle = read_json(bundle_path)
    prov = bundle.get("provenance") or {}
    if prov.get("pin_status") != "PINNED" or prov.get("tag_commit_sha") != item["commit_sha"]:
        fail_version(ctx, man, version, "PINNED_COMMIT_MISMATCH: bundle %s %s, snapshot %s" % (
            prov.get("pin_status"), str(prov.get("tag_commit_sha"))[:12], str(item["commit_sha"])[:12]))
        return False
    problems = BF.bundle_link_problems(bundle, item)
    if problems:
        fail_version(ctx, man, version, "BUNDLE_INCONSISTENT: " + "; ".join(problems))
        return False
    if not os.path.isfile(os.path.join(work, "dual-run-manifest.json")):
        r = ctx.cli(["dual-prepare", "--out", work])
        if r.rc != 0:
            fail_version(ctx, man, version, "DUAL_PREPARE_FAILED: " + short(r))
            return False
    if os.path.isfile(os.path.join(work, "dual-run-manifest.json")):
        refresh_stale_workspaces(ctx, entry, version, root, work)
    if not os.path.isdir(os.path.join(root, ROLE_DIR["A"])):
        r = ctx.cli(["dual-workspace", "--out", work, "--root", root, "--stage", "agents"])
        if r.rc != 0:
            fail_version(ctx, man, version, "WORKSPACE_FAILED: " + short(r))
            return False
    runs = dual_manifest(work)["runs"]
    for role in ("A", "B"):
        ws = os.path.join(root, ROLE_DIR[role])
        pp = os.path.join(vd, "prompts", "agent-%s.md" % role)
        write_text(pp, render("agent-prompt.tmpl", role=role, ws=ws, uid=uid, run_id=runs[role]["run_id"], version=version))
        run_entry(entry, role, ws, runs[role]["run_id"], pp)
        record_instruction(entry, role, ws)
    entry.update(status="AGENTS_READY", fixed_commit=item["commit_sha"], work=work, workspace_root=root, tier=item["tier"])
    return True


def next_batch_number(ctx):
    """Resume the latest batch while a version of it is still only SELECTED (an interrupted prepare); otherwise open the next one."""
    ns = batch_numbers(ctx)
    if ns and any(e["status"] == "SELECTED" for e in load_manifest(ctx, ns[-1])["versions"].values()):
        return ns[-1]
    return max(ns or [0]) + 1


def cmd_prepare(ctx, a):
    st = check_system(ctx)
    snapshot = INV.load_snapshot(ctx.snapshot)
    n = a.batch or next_batch_number(ctx)
    man = load_manifest(ctx, n)
    if man is None:
        versions = select_versions(ctx, st, snapshot, a.version, a.batch_size)
        if not versions:
            ctx.log("prepare: no analyzable target left")
            return 0
        man = {"schema_version": "adp-wp6-batch/v1", "batch": n, "snapshot_sha256": snapshot_sha(ctx), "created_at": iso(ctx.now()), "order": versions,
               "versions": {v: {"status": "SELECTED", "uid": uid_for(snapshot, v), "runs": []} for v in versions}}
        save_manifest(ctx, man)
    elif a.version and set(a.version) != set(man["versions"]):
        raise ValueError("batch %d exists with other versions: %s" % (n, ",".join(man["versions"])))
    versions = man["order"]
    # one backfill-run for the whole batch: PENDING and IN_PROGRESS items become PREPARED, DONE items are never touched
    if any(i["status"] in ("PENDING", "IN_PROGRESS") for v in versions for _, i in items_of(st, v)):
        r = ctx.cli(["backfill-run", "--work-dir", ctx.bf, BF.HUMAN_START_FLAG, "--snapshot", ctx.snapshot, "--batch-size", str(len(versions))]
                    + [x for v in versions for x in ("--version", v)])
        if r.rc != 0:
            raise ValueError("backfill-run failed: " + short(r))
    ok = True
    for v in versions:
        if man["versions"][v]["status"] in ("FAILED", "DONE"):
            ok = ok and man["versions"][v]["status"] == "DONE"
            continue
        if man["versions"][v]["status"] in ("SELECTED", "AGENTS_READY"):
            ok = prepare_version(ctx, man, v) and ok
            save_manifest(ctx, man)
    ctx.log("prepare: batch %d manifest %s" % (n, ctx.manifest_path(n)))
    return 0 if ok else 1


# ------------------------------------------------------------------------------------------------------------ helpers
def agent_check(ctx, ws):
    r = ctx.cli(["agent-check", "--workspace", ws])
    try:
        return json.loads(r.out)
    except ValueError:
        return {"ok": False, "updates": {}, "error": short(r)}


def check_problems(res, uid):
    return list((res.get("updates", {}).get(uid) or {}).get("errors") or []) or ([res["error"]] if res.get("error") else [])


def check_warnings(res, uid):
    return list((res.get("updates", {}).get(uid) or {}).get("warnings") or [])


def pick_versions(ctx, a):
    """(manifest, version) pairs to work on: --version, else every unfinished version of --batch (default: the latest batch)."""
    ns = batch_numbers(ctx)
    if not ns:
        raise ValueError("no batch yet: run prepare")
    pairs = []
    if a.version:
        for v in a.version:
            man, e = find_entry(ctx, v)
            if e is None:
                raise ValueError("%s is in no batch" % v)
            pairs.append((man, v))
    else:
        man = load_manifest(ctx, a.batch or ns[-1])
        if man is None:
            raise ValueError("batch %s does not exist" % a.batch)
        pairs = [(man, v) for v in man["order"]]
    return pairs


def apply_fail_flags(ctx, a):
    for spec in a.fail or []:
        v, _, reason = spec.partition("=")
        man, e = find_entry(ctx, v)
        if e is None or not reason:
            raise ValueError("--fail needs VERSION=REASON for a version in a batch: %r" % spec)
        fail_version(ctx, man, v, "ORCHESTRATOR_REPORTED: " + reason)


def inactive(entry):
    return entry["status"] in ("FAILED", "DONE")


# ----------------------------------------------------------------------------------------------------------- integrate
def integrate_version(ctx, man, version, a=None):
    entry = man["versions"][version]
    work, root, uid = entry["work"], entry["workspace_root"], entry["uid"]
    runs = dual_manifest(work)["runs"]
    pending = entry.get("agent_revision_pending") or {}
    for role in ("A", "B"):
        rev = pending.get(role)
        if runs[role]["status"] == "COMPLETED" and (runs[role].get("outputs") or {}).get(uid) and not rev:
            continue
        ws = os.path.join(root, ROLE_DIR[role])
        if not os.path.isfile(os.path.join(ws, "output", uid + ".json")):
            ctx.log("%s: WAITING for Agent %s output" % (version, role))
            return "WAITING"
        chk = agent_check(ctx, ws)
        if not chk.get("ok"):
            ctx.log("%s: NEEDS_FIX Agent %s: %s" % (version, role, "; ".join(check_problems(chk, uid))[:300]))
            entry["note"] = "Agent %s output fails agent-check" % role
            return "NEEDS_FIX"
        r = ctx.cli(["dual-collect", "--out", work, "--root", root, "--role", role])
        if r.rc != 0:
            fail_version(ctx, man, version, "COLLECT_REFUSED Agent %s (audit): %s" % (role, short(r)))
            return "FAILED"
        reg = ["dual-register-run", "--out", work, "--role", role, "--status", "COMPLETED", "--session-ref",
               "%s-%s-%s%s" % (ctx.session_prefix, role, version, "-rev%d" % rev["revision"] if rev else "")]
        if rev:
            reg += ["--revision", "--reason", rev["reason"]]
        r = ctx.cli(reg)
        if r.rc != 0:
            fail_version(ctx, man, version, "REGISTER_REFUSED Agent %s%s: %s" % (role, " (revision)" if rev else "", short(r)))
            return "FAILED"
        if rev:
            entry.setdefault("agent_revisions", []).append(pending.pop(role))
            entry["agent_revision_pending"] = pending
    iws0 = os.path.join(root, ROLE_DIR["INTEGRATION"])
    problem = mix_problem(ctx, entry, version, {"A": os.path.join(root, ROLE_DIR["A"]), "B": os.path.join(root, ROLE_DIR["B"]),
                                                "INTEGRATION": iws0 if os.path.isdir(iws0) else None})
    if problem and not accept_mix(ctx, entry, version, problem, a):
        return "INSTRUCTION_MIX"
    if not os.path.isfile(os.path.join(work, "integration-input", uid + ".json")):
        r = ctx.cli(["dual-integration-prepare", "--out", work])
        if r.rc != 0:
            fail_version(ctx, man, version, "INTEGRATION_PREPARE_REFUSED (A and B disagree with the bundle or are invalid): " + short(r))
            return "FAILED"
    iws = os.path.join(root, ROLE_DIR["INTEGRATION"])
    if not os.path.isdir(iws):
        r = ctx.cli(["dual-workspace", "--out", work, "--root", root, "--stage", "integration"])
        if r.rc != 0:
            fail_version(ctx, man, version, "WORKSPACE_FAILED (integration): " + short(r))
            return "FAILED"
    record_instruction(entry, "INTEGRATION", iws)
    rid = dual_manifest(work)["runs"]["INTEGRATION"]["run_id"]
    pp = os.path.join(ctx.vdir(version), "prompts", "integration.md")
    write_text(pp, render("integration.tmpl", version=version, ws=iws, uid=uid, run_id=rid))
    run_entry(entry, "INTEGRATION", iws, rid, pp)
    entry["status"] = "INTEGRATION_READY"
    return "READY"


def cmd_integrate(ctx, a):
    check_system(ctx)
    apply_fail_flags(ctx, a)
    worst = 0
    for man, v in pick_versions(ctx, a):
        e = man["versions"][v]
        if inactive(e) or e["status"] in ("INTEGRATION_READY", "REVISION_READY", "FINISHED"):
            worst = worst or (1 if e["status"] == "FAILED" else 0)
            continue
        if e["status"] != "AGENTS_READY":
            ctx.log("%s: status %s, run prepare first" % (v, e["status"]))
            worst = 1
            continue
        res = integrate_version(ctx, man, v, a)
        save_manifest(ctx, man)
        worst = worst or (0 if res == "READY" else 1)
    return worst


# ------------------------------------------------------------------------------------------------------------- finish
def agent_seconds(ctx, version):
    """(total seconds, credits dict or None) from the timings file the orchestrator writes; (None, None) if missing or unusable.
    Keys A, B, INTEGRATION and any key starting with REVISION hold seconds; `agent_seconds` alone is accepted as a total."""
    p = os.path.join(ctx.vdir(version), "timings.json")
    if not os.path.isfile(p):
        return None, None
    t = read_json(p)
    good = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool) and x > 0  # noqa: E731
    if good(t.get("agent_seconds")):
        total = int(t["agent_seconds"])
    else:
        vals = [t[k] for k in t if k in ("A", "B", "INTEGRATION") or str(k).startswith("REVISION")]
        total = int(sum(vals)) if vals and all(good(x) for x in vals) else None
    cr = t.get("credits")
    return total, (cr if isinstance(cr, dict) and cr.get("source") else None)


def revision_request(findings, n):
    rows = "\n".join("| %s | %s | %d |" % (c, lang, k) for c, lang, k in findings)
    return (
        "# Revision request (deterministic findings only)\n\n"
        "This is a validator-feedback revision of your own earlier output, not a new analysis. `output/<uid>.json` already holds the "
        "previous Integration output. Edit it in place. The findings below come from the deterministic checks of the earlier output. "
        "They contain no replacement text. This is revision %d.\n\n"
        "## 1. Claims that repeat more than 200 consecutive characters of their cited lines (%d findings)\n\n"
        "Claim id is the field name with `_` shown as `-` and the 1-based position in that field of `final_output.fields`. Length is "
        "the longest identical run (characters, case-insensitive) with the lines the claim cites. The limit is 200.\n\n"
        "| claim id | language | longest run |\n|---|---|---|\n%s\n\n"
        "Rewrite each listed claim in your own words, in en and ja, so that its longest run with the cited lines is at most 200 "
        "characters.\n\n"
        "## What must not change\n\n"
        "Keep every number, version, command, exit code, condition, exception, negation and the claim kind. Do not drop a claim, a "
        "comparison entry, a change_coverage entry or an unknowns item. Keep the quote cap (200 characters per quote, 1,500 per record). "
        "Do not add claims to look more complete. Do not weaken or reword a review item to hide it. Rerun agent-check until `ok` is "
        "true and no VERBATIM_RUN_OVER_QUOTE_LIMIT warning remains, then re-read every rewritten claim against its cited lines for a lost "
        "condition.\n" % (n, len(findings), rows))


REVISION_BLOCK = (
    "## Revision (validator-feedback revision of your own earlier output)\n\n"
    "This is not a new analysis. `output/{uid}.json` already holds the earlier Integration output. `REVISION_REQUEST.md` lists the "
    "deterministic findings (claims that repeat more than 200 consecutive source characters, with run lengths). It holds no replacement text.\n"
    "- Start from the existing output and edit it in place. Do not start over.\n"
    "- Rewrite each listed claim in your own words (en and ja) until its run is at most 200 characters. Keep every number, command, exit "
    "code, condition, exception and negation, and the claim kind.\n"
    "- Do not drop any claim, comparison entry, change_coverage entry or unknowns item, and do not add claims. Keep `run`, `input_sha256`, "
    "`a_output_sha256` and `b_output_sha256` as they are. Keep the quote cap.\n"
    "- Rerun agent-check after each edit round until `\"ok\": true` and no `VERBATIM_RUN_OVER_QUOTE_LIMIT` warning remains. Judge the "
    "other warnings by meaning; do not edit text only to silence a count.\n"
    "- Re-read each rewritten claim against its cited lines and both inputs for a lost condition before you finish.\n\n")


def revision_prompt(base, uid, version, k):
    """Derive the revision prompt from the rendered Integration prompt. Fails loudly if the template text moved."""
    marks = (("# Task: Integration agent for one AI-DLC release (%s)" % version, "# Task: Integration agent REVISION for one AI-DLC release (%s), revision %d" % (version, k)),
             ("Read first: ROLE_BRIEF.md, then INSTRUCTIONS.md", "Read first: ROLE_BRIEF.md, REVISION_REQUEST.md, then INSTRUCTIONS.md"),
             ("Validate (the only way", REVISION_BLOCK.replace("{uid}", uid) + "Validate (the only way"))
    for old, new in marks:
        if base.count(old) != 1:
            raise ValueError("integration prompt template changed: %r not found once" % old[:50])
        base = base.replace(old, new)
    return base


def prepare_revision(ctx, man, version, findings):
    """Revision workspace as in WP4 stage 4: a copy of the work dir without ingest products, a new workspace root, the previous
    Integration output, REVISION_REQUEST.md (listed in WORKSPACE.json so the audit passes) and a revision prompt."""
    entry = man["versions"][version]
    vd, uid = ctx.vdir(version), entry["uid"]
    k = len(entry.get("revisions", [])) + 1
    src_work = entry.get("current_work", entry["work"])
    src_ws = os.path.join(entry.get("current_workspace_root", entry["workspace_root"]), ROLE_DIR["INTEGRATION"])
    work, root = os.path.join(vd, "work-rev%d" % k), os.path.join(vd, "workspace-rev%d" % k)
    if not os.path.isdir(work):
        shutil.copytree(src_work, work, ignore=lambda d, names: [n for n in names if (d == src_work and (n in INGEST_PRODUCTS or n.startswith("delivery-")))])
    ws = os.path.join(root, ROLE_DIR["INTEGRATION"])
    if not os.path.isdir(ws):
        r = ctx.cli(["dual-workspace", "--out", work, "--root", root, "--stage", "integration"])
        if r.rc != 0:
            fail_version(ctx, man, version, "REVISION_WORKSPACE_FAILED: " + short(r))
            return False
        os.makedirs(os.path.join(ws, "output"), exist_ok=True)
        shutil.copyfile(os.path.join(src_ws, "output", uid + ".json"), os.path.join(ws, "output", uid + ".json"))
        wsj = read_json(os.path.join(ws, "WORKSPACE.json"))
        wsj["files"]["REVISION_REQUEST.md"] = write_text(os.path.join(ws, "REVISION_REQUEST.md"), revision_request(findings, k))
        write_json(os.path.join(ws, "WORKSPACE.json"), wsj)
    record_instruction(entry, "INTEGRATION_REV%d" % k, ws)
    rid = dual_manifest(work)["runs"]["INTEGRATION"]["run_id"]
    pp = os.path.join(vd, "prompts", "integration-rev%d.md" % k)
    write_text(pp, revision_prompt(render("integration.tmpl", version=version, ws=ws, uid=uid, run_id=rid), uid, version, k))
    entry.setdefault("revisions", []).append({"revision": k, "work": work, "workspace_root": root, "ws": ws, "run_id": rid, "prompt": pp,
                                              "findings": len(findings), "reason": "validator feedback: %d verbatim runs over 200 characters" % len(findings)})
    entry.update(status="REVISION_READY", current_work=work, current_workspace_root=root)
    run_entry(entry, "INTEGRATION", ws, rid, pp)
    return True


AGENT_REVISION_BLOCK = (
    "## Revision (validator-feedback revision of your own earlier output)\n\n"
    "This is not a new analysis. `output/{uid}.json` already holds your earlier output. `REVISION_REQUEST.md` lists the errors the "
    "deterministic validators report for it. It holds no replacement text.\n"
    "- Start from the existing output and edit it in place. Do not start over and do not re-read the source for a new analysis.\n"
    "- Change only what the listed errors require. Keep `run`, `input_sha256`, every claim kind, number, command, condition and "
    "negation, and the quote cap. Do not add claims.\n"
    "- A URL rule error also covers scheme strings such as the plain http or https scheme written in a code span. Describe the "
    "scheme in words instead.\n"
    "- Rerun agent-check after each edit round until `\"ok\": true`.\n\n")


def agent_revision_request(errors, n):
    rows = "\n".join("- %s" % e for e in errors)
    return ("# Revision request (deterministic validator errors only)\n\n"
            "This is a validator-feedback revision of your own earlier output, not a new analysis. `output/<uid>.json` holds the "
            "earlier output. Edit it in place. The errors below come from agent-check. They contain no replacement text. "
            "This is revision %d.\n\n## Errors (%d)\n\n%s\n\n"
            "Fix each error with the smallest change. Keep numbers, commands, conditions, claim kinds and `run` unchanged. Rerun "
            "agent-check until `ok` is true.\n" % (n, len(errors), rows))


def agent_revision_prompt(base, uid, role, version, k):
    marks = (("# Task: write an analysis for one AI-DLC release (Agent %s)" % role,
              "# Task: REVISION of your analysis for one AI-DLC release (Agent %s, %s), revision %d" % (role, version, k)),
             ("ROLE_BRIEF.md, then ", "ROLE_BRIEF.md, REVISION_REQUEST.md, then "),
             ("Validate your own output (the only way", AGENT_REVISION_BLOCK.replace("{uid}", uid) + "Validate your own output (the only way"))
    for old, new in marks:
        if base.count(old) != 1:
            raise ValueError("agent prompt template changed: %r not found once" % old[:50])
        base = base.replace(old, new)
    return base


def prepare_agent_revision(ctx, man, version, role):
    """(ok, message). In-place validator-feedback revision of one agent output of a version FAILED before Integration."""
    entry = man["versions"][version]
    uid, work, root = entry["uid"], entry["work"], entry["workspace_root"]
    st = BF.load_state(ctx.bf)
    its = items_of(st, version)
    if len(its) != 1:
        return False, "%s has no single state item" % version
    it = its[0][1]
    if it["status"] == "DONE" or entry["status"] == "DONE":
        return False, "%s is DONE and is never reset" % version
    second = bool(entry.get("agent_revision_pending")) and it["status"] == "PREPARED" and entry["status"] == "AGENTS_READY"
    if not second:  # a second role of a version that an earlier call already reset needs no new reset
        if it["status"] != "FAILED" or entry["status"] != "FAILED":
            return False, "%s is not FAILED (state %s, manifest %s)" % (version, it["status"], entry["status"])
        if not str(it.get("error") or "").startswith(("INTEGRATION_PREPARE_REFUSED", "REGISTER_REFUSED", "COLLECT_REFUSED")):
            return False, "%s failed for a reason an agent revision cannot fix: %s" % (version, str(it.get("error"))[:120])
    man_d = dual_manifest(work)
    if man_d["runs"]["INTEGRATION"]["status"] != "PLANNED" or os.path.isdir(os.path.join(work, "integration-input")) and any(
            f.endswith(".json") for f in os.listdir(os.path.join(work, "integration-input"))):
        return False, "%s already has an Integration input or run; an agent revision is refused" % version
    if man_d["runs"][role]["status"] != "COMPLETED":
        return False, "Agent %s of %s is not a COMPLETED run" % (role, version)
    if (entry.get("agent_revision_pending") or {}).get(role):
        return False, "a revision of Agent %s of %s is already prepared" % (role, version)
    ws = os.path.join(root, ROLE_DIR[role])
    if not os.path.isfile(os.path.join(ws, "output", uid + ".json")):
        return False, "Agent %s output of %s is missing in its workspace" % (role, version)
    chk = agent_check(ctx, ws)
    errors = check_problems(chk, uid)
    if chk.get("ok") or not errors:
        return False, "agent-check reports Agent %s of %s ok: nothing for the agent to revise" % (role, version)
    k = len([r for r in entry.get("agent_revisions", []) if r["role"] == role]) + 1
    wsj = read_json(os.path.join(ws, "WORKSPACE.json"))
    wsj["files"]["REVISION_REQUEST.md"] = write_text(os.path.join(ws, "REVISION_REQUEST.md"), agent_revision_request(errors, k))
    write_json(os.path.join(ws, "WORKSPACE.json"), wsj)
    rid = man_d["runs"][role]["run_id"]
    pp = os.path.join(ctx.vdir(version), "prompts", "agent-%s-rev%d.md" % (role, k))
    write_text(pp, agent_revision_prompt(render("agent-prompt.tmpl", role=role, ws=ws, uid=uid, run_id=rid, version=version), uid, role, version, k))
    reason = "validator feedback: %d error(s) from agent-check, in-place revision of Agent %s" % (len(errors), role)
    record_instruction(entry, "%s_REV%d" % (role, k), ws)
    entry.setdefault("agent_revision_pending", {})[role] = {"role": role, "revision": k, "prompt": pp, "ws": ws, "errors": len(errors), "reason": reason}
    run_entry(entry, role, ws, rid, pp)
    if not second:
        entry.setdefault("failure_history", []).append({"failure": entry.get("failure") or it.get("error"), "reset_for": "agent %s revision %d" % (role, k)})
        entry.pop("failure", None)
        entry.update(status="AGENTS_READY")
        for _, i in its:
            i.setdefault("failure_history", []).append({"error": i.get("error"), "finished_at": i.get("finished_at"),
                                                        "reset_for": "agent %s revision %d" % (role, k)})
            i.update(status="PREPARED", error=None, finished_at=None)
    BF.save_state(ctx.bf, st)
    return True, "prompt: %s" % pp


def reset_failed(ctx, man, version, fixed):
    """(ok, message). Put a FAILED version back to PENDING / SELECTED after its cause was fixed in code. The FAILED reason stays in
    failure_history. A DONE version is never reset, and neither is a version whose agent workspace already holds output."""
    entry = man["versions"][version]
    st = BF.load_state(ctx.bf)
    its = items_of(st, version)
    if len(its) != 1:
        return False, "%s has no single state item" % version
    it = its[0][1]
    if it["status"] == "DONE" or entry["status"] == "DONE":
        return False, "%s is DONE and is never reset" % version
    if it["status"] != "FAILED" or entry["status"] != "FAILED":
        return False, "%s is not FAILED (state %s, manifest %s)" % (version, it["status"], entry["status"])
    vd = ctx.vdir(version)
    for sub in sorted(os.listdir(vd)) if os.path.isdir(vd) else []:
        if sub.startswith("workspace"):
            for role in ROLE_DIR.values():
                if has_output(os.path.join(vd, sub, role)):
                    return False, "%s has agent output in %s; a reset is refused" % (version, os.path.join(sub, role))
    snapshot = INV.load_snapshot(ctx.snapshot)
    stamp = {"reset_at": iso(ctx.now()), "fixed": fixed}
    entry.setdefault("failure_history", []).append(dict(stamp, failure=entry.get("failure") or it.get("error")))
    it.setdefault("failure_history", []).append(dict(stamp, error=it.get("error"), finished_at=it.get("finished_at")))
    it.update(status="PENDING", error=None, finished_at=None)
    entry.pop("failure", None)
    entry.update(status="SELECTED", uid=uid_for(snapshot, version), runs=[])
    BF.save_state(ctx.bf, st)
    return True, "reset to PENDING / SELECTED (FAILED reason kept in failure_history); run prepare"


def cmd_reset_failed(ctx, a):
    check_system(ctx)
    if not a.version or not a.fixed:
        raise ValueError("reset-failed needs --version (one or more) and --fixed TEXT (what was fixed)")
    worst = 0
    for v in a.version:
        man, e = find_entry(ctx, v)
        if e is None:
            raise ValueError("%s is in no batch" % v)
        ok, msg = reset_failed(ctx, man, v, a.fixed)
        save_manifest(ctx, man)
        ctx.log("%s: %s" % (v, msg))
        worst = worst or (0 if ok else 1)
    return worst


def cmd_prepare_agent_revision(ctx, a):
    check_system(ctx)
    if not a.version or len(a.version) != 1:
        raise ValueError("prepare-agent-revision needs exactly one --version")
    man, e = find_entry(ctx, a.version[0])
    if e is None:
        raise ValueError("%s is in no batch" % a.version[0])
    ok, msg = prepare_agent_revision(ctx, man, a.version[0], a.role)
    save_manifest(ctx, man)
    ctx.log("%s: %s" % (a.version[0], msg))
    return 0 if ok else 1


def finish_version(ctx, man, version, max_revisions, allow_no_timings, a=None):
    entry = man["versions"][version]
    uid = entry["uid"]
    work = entry.get("current_work", entry["work"])
    root = entry.get("current_workspace_root", entry["workspace_root"])
    ws = os.path.join(root, ROLE_DIR["INTEGRATION"])
    rev = entry["revisions"][-1] if entry.get("revisions") else None
    if not os.path.isfile(os.path.join(ws, "output", uid + ".json")):
        ctx.log("%s: WAITING for the Integration output" % version)
        return "WAITING"
    base = entry["workspace_root"]
    roles = {"A": os.path.join(base, ROLE_DIR["A"]), "B": os.path.join(base, ROLE_DIR["B"]), "INTEGRATION": os.path.join(base, ROLE_DIR["INTEGRATION"])}
    if ws != roles["INTEGRATION"]:
        roles["INTEGRATION_REV%d" % rev["revision"]] = ws
    problem = mix_problem(ctx, entry, version, roles)
    if problem and not accept_mix(ctx, entry, version, problem, a):
        return "INSTRUCTION_MIX"
    secs, credits = agent_seconds(ctx, version)
    if secs is None and not allow_no_timings:
        ctx.log("%s: WAITING for %s (write the agents' reported seconds first, or pass --allow-no-timings)" % (version, os.path.join(ctx.vdir(version), "timings.json")))
        return "WAITING"
    chk = agent_check(ctx, ws)
    if not chk.get("ok"):
        ctx.log("%s: NEEDS_FIX Integration: %s" % (version, "; ".join(check_problems(chk, uid))[:300]))
        entry["note"] = "Integration output fails agent-check"
        return "NEEDS_FIX"
    runs = dual_manifest(work)["runs"]["INTEGRATION"]
    label = "%s-INTEGRATION-%s%s" % (ctx.session_prefix, version, "-rev%d" % rev["revision"] if rev else "")
    if not (runs["status"] == "COMPLETED" and runs.get("session_ref") == label):
        r = ctx.cli(["dual-collect", "--out", work, "--root", root, "--role", "INTEGRATION"])
        if r.rc != 0:
            fail_version(ctx, man, version, "COLLECT_REFUSED Integration (audit): " + short(r))
            return "FAILED"
        args = ["dual-register-run", "--out", work, "--role", "INTEGRATION", "--status", "COMPLETED", "--session-ref", label]
        if rev:
            args += ["--revision", "--reason", rev["reason"]]
        r = ctx.cli(args)
        if r.rc != 0:
            fail_version(ctx, man, version, "REGISTER_REFUSED Integration: " + short(r))
            return "FAILED"
    summ_path = os.path.join(work, "ingest-summary.json")
    if not os.path.isfile(summ_path):
        r = ctx.cli(["dual-ingest", "--package", PACKAGE, "--out", work, "--local-enable", "--data-dir", ctx.data_dir])
        summ = read_json(summ_path) if os.path.isfile(summ_path) else {}
        if r.rc != 0:
            verdict = summ.get("gate_verdict")
            code = "GATE_BLOCK" if verdict == "BLOCK" else "DUAL_INGEST_REFUSED"
            fail_version(ctx, man, version, "%s: gate=%s codes=%s %s" % (code, verdict, ",".join(summ.get("gate_reason_codes") or [])[:100], short(r)))
            return "FAILED"
    summ = read_json(summ_path)
    findings = [(m.group(1), m.group(2), int(m.group(3))) for w in check_warnings(chk, uid) for m in [VERBATIM_RE.match(w)] if m]
    result = {"version": version, "gate_verdict": summ.get("gate_verdict"), "gate_reason_codes": summ.get("gate_reason_codes"),
              "verbatim_findings": len(findings), "other_warning_codes": sorted({w.split(":")[0] for w in check_warnings(chk, uid) if not VERBATIM_RE.match(w)}),
              "coverage": (chk["updates"][uid] or {}).get("coverage"), "revision": rev["revision"] if rev else 0,
              "agent_seconds": secs, "work": work}
    if findings:
        write_json(os.path.join(ctx.vdir(version), "result.json"), dict(result, outcome="VERBATIM_REVISION_NEEDED"))
        if len(entry.get("revisions", [])) >= max_revisions:
            ctx.log("%s: %d verbatim findings remain after %d revision(s): decision needed (not completed)" % (version, len(findings), max_revisions))
            entry["note"] = "verbatim findings remain after the revision limit"
            return "NEEDS_DECISION"
        roles["INTEGRATION_NEXT_REVISION"] = None  # the revision workspace is built from the repo file
        problem = mix_problem(ctx, entry, version, roles)
        if problem and not accept_mix(ctx, entry, version, problem, a):
            return "INSTRUCTION_MIX"
        ctx.log("%s: %d verbatim findings: preparing revision %d instead of completing" % (version, len(findings), len(entry.get("revisions", [])) + 1))
        return "REVISION_READY" if prepare_revision(ctx, man, version, findings) else "FAILED"
    r = ctx.cli(["deliver", "--package", PACKAGE, "--out", work, "--repo", ctx.repo_slug, "--expect-dual", "--local-enable"])
    if r.rc != 0 or "DRY_RUN_OK" not in r.out:
        fail_version(ctx, man, version, "DELIVERY_DRY_RUN_REFUSED: " + short(r))
        return "FAILED"
    args = ["backfill-complete", "--work-dir", ctx.bf, BF.HUMAN_START_FLAG, "--version", version, "--out", work]
    if secs:
        args += ["--agent-seconds", str(secs)]
    if credits:
        args += ["--credits", str(credits.get("value")), "--credits-source", str(credits["source"])]
    r = ctx.cli(args)
    result["delivery_dry_run"] = "DRY_RUN_OK"
    if r.rc != 0:
        # complete_item already recorded FAILED with its reasons in the state
        entry.update(status="FAILED", failure=short(r))
        write_json(os.path.join(ctx.vdir(version), "result.json"), dict(result, outcome="COMPLETE_REFUSED"))
        ctx.log("%s: backfill-complete refused: %s" % (version, short(r)))
        return "FAILED"
    entry.update(status="FINISHED")
    write_json(os.path.join(ctx.vdir(version), "result.json"), dict(result, outcome="DONE"))
    ctx.log("%s: DONE gate=%s" % (version, summ.get("gate_verdict")))
    return "DONE"


def cmd_finish(ctx, a):
    check_system(ctx)
    apply_fail_flags(ctx, a)
    worst = 0
    for man, v in pick_versions(ctx, a):
        e = man["versions"][v]
        if e["status"] in ("DONE", "FINISHED"):
            continue
        if e["status"] == "FAILED":
            worst = 1
            continue
        if e["status"] not in ("INTEGRATION_READY", "REVISION_READY"):
            ctx.log("%s: status %s, run integrate first" % (v, e["status"]))
            worst = 1
            continue
        res = finish_version(ctx, man, v, a.max_revisions, a.allow_no_timings, a)
        save_manifest(ctx, man)
        worst = worst or (0 if res == "DONE" else 1)
    return worst


# ------------------------------------------------------------------------------------------------------------- status
def build_progress(ctx, st, snapshot):
    by = {v["version"]: v for v in snapshot["versions"]}
    taken = versions_in_manifests(ctx)
    rows = []
    for it in sorted(st["items"].values(), key=lambda i: i["version"]):
        v = by[it["version"]]
        err = (it["error"] or "").replace("|", "/").replace("\n", " ")
        rows.append("| %s | %s | %s | %s | %s | %s |" % (it["version"], v["classification"], it["tier"], it["status"],
                                                           taken.get(it["version"], "-"), err[:160] or "-"))
    counts = BF.status_counts(st)
    nxt = [v for v in order_targets(snapshot, st) if v not in taken][:MAX_BATCH]
    open_ = [v for v, n in taken.items() if any(i["status"] in ("PREPARED", "IN_PROGRESS") for _, i in items_of(st, v))]
    lines = ["# Backfill progress", "",
             "Inventory snapshot sha256: `%s`" % st["snapshot_sha256"], "Snapshot fetched at: %s" % st["snapshot_fetched_at"],
             "Targets: %d. By status: %s. By tier: %s." % (counts["total"], ", ".join("%s %d" % (k, n) for k, n in counts["by_status"].items() if n),
                                                          ", ".join("%s %d" % (k, n) for k, n in counts["by_tier"].items())), "",
             "Completed: %s" % (", ".join(sorted(i["version"] for i in st["items"].values() if i["status"] == "DONE")) or "none"),
             "Failed: %s" % (", ".join("%s (%s)" % (i["version"], (i["error"] or "?")[:60].replace("|", "/")) for i in st["items"].values() if i["status"] == "FAILED") or "none"),
             "Pending: %d" % sum(1 for i in st["items"].values() if i["status"] in ("PENDING", "IN_PROGRESS", "PREPARED")), "",
             "In flight (prepared, not finished): %s" % (", ".join(sorted(open_)) or "none"),
             "Next targets (required order): %s" % (", ".join(nxt) or "none"), "",
             "Resume: `python3 scripts/backfill_batch.py prepare` starts the next batch of at most %d versions; `integrate` and `finish` "
             "continue the latest batch (add `--batch N` or `--version V` to choose). Completed versions are never prepared again.%s"
             % (MAX_BATCH, "" if open_pending(st) else " Every target is DONE: nothing is left to resume."), "",
             "Notes:"] + ["- %s" % n for n in NOTES] + [
             "- Credits are NOT_MEASURED unless the platform reports them. No candidate is published and HUMAN_APPROVED is never set.", "",
             "| version | classification | tier | status | batch | reason |", "|---|---|---|---|---|---|"] + rows + history_section(ctx) + instruction_section(ctx)
    return "\n".join(lines) + "\n"


def open_pending(st):
    return any(i["status"] in ("PENDING", "IN_PROGRESS", "PREPARED", "FAILED") for i in st["items"].values())


def history_section(ctx):
    """Versions that were FAILED or needed an agent revision on the way (failure_history and agent_revisions of the batch manifests)."""
    lines = []
    for n in batch_numbers(ctx):
        for v, e in sorted(load_manifest(ctx, n)["versions"].items()):
            for h in e.get("failure_history") or []:
                lines.append("- %s FAILED (batch %d): %s. Recovery: %s (status now %s)." % (
                    v, n, (h.get("failure") or "?")[:200].replace("|", "/"), h.get("fixed") or h.get("reset_for") or "reset", e.get("status")))
            if e.get("agent_revisions"):
                lines.append("- %s agent revisions (validator feedback, in place): %s." % (
                    v, ", ".join("%s r%d" % (r["role"], r["revision"]) for r in e["agent_revisions"])))
    return ["", "## History of failed or revised versions", ""] + (lines or ["- none"])


def instruction_section(ctx):
    cur = file_sha(ctx.instructions_path) or ""
    per = {}
    for n in batch_numbers(ctx):
        for v, e in load_manifest(ctx, n)["versions"].items():
            roles = (e.get("instructions") or {}).get("roles") or {}
            if roles:
                per[v] = (roles, (e.get("instructions") or {}).get("mix_accepted"))
    for v, roles in HISTORICAL_INSTRUCTIONS.items():
        per.setdefault(v, (roles, None))
    lines = ["", "## Instructions sha256 used per role", "",
             "Current docs/ops/agentic-analysis-instructions.md: `%s`. The manifest holds the full sha256 values. Revisions in `-` = none. "
             "A role not run yet shows `-`. A version must use one sha for A, B and Integration; a revision of a role is listed after the role." % cur[:12], "",
             "| version | A | B | Integration | revisions | mix |", "|---|---|---|---|---|---|"]
    for v in sorted(per):
        roles, mix = per[v]
        g = lambda k: (roles.get(k) or "-")[:12]  # noqa: E731
        revs = ", ".join("%s `%s`" % (k, roles[k][:12]) for k in sorted(roles) if "_REV" in k and roles[k]) or "-"
        base = {roles.get(k) for k in ("A", "B", "INTEGRATION") if roles.get(k)}
        lines.append("| %s | %s | %s | %s | %s | %s |" % (v, g("A"), g("B"), g("INTEGRATION"), revs,
                                                         "ACCEPTED" if mix else ("DIFFERS" if len(base) > 1 else "no")))
    lines += ["", "Instruction revisions since 8fe8137: " + "; ".join("`%s` = %s (%s)" % r for r in INSTRUCTION_REVISIONS) + "."]
    return lines


def cmd_status(ctx, a):
    st = check_system(ctx)
    for n in batch_numbers(ctx):  # read only: roles' instruction shas of the workspaces on disk
        man = load_manifest(ctx, n)
        before = json.dumps(man, sort_keys=True)
        for e in man["versions"].values():
            observe_instructions(e)
        if json.dumps(man, sort_keys=True) != before:
            save_manifest(ctx, man)
    r = ctx.cli(["backfill-status", "--work-dir", ctx.bf])
    ctx.log(r.out.strip())
    text = build_progress(ctx, st, INV.load_snapshot(ctx.snapshot))
    write_text(os.path.join(ctx.wp6, "PROGRESS.md"), text)
    if not a.no_commit_copy:
        write_text(ctx.progress_committed, text)
    return 0


# ----------------------------------------------------------------------------------------------------------- metadata
def cmd_metadata(ctx, a):
    st = check_system(ctx)
    snapshot = INV.load_snapshot(ctx.snapshot)
    by = {v["version"]: v for v in snapshot["versions"]}
    reg = Registry.load(now=ctx.now())
    out_dir = os.path.join(ctx.wp6, "metadata")
    report, bad = [], 0
    for it in sorted(st["items"].values(), key=lambda i: i["version"]):
        if it["tier"] != "METADATA_ONLY" or (a.version and it["version"] not in a.version):
            continue
        v = by[it["version"]]
        sid = "aidlc-tags" if MO.release_class(v) == "TAG_ONLY" else "aidlc-release-meta"
        try:
            rec = MO.build_record(v, PACKAGE, sid, snapshot["repo"])
            errs = MO.gate_check(rec, reg)
        except ValueError as e:
            rec, errs = None, [("BUILD", str(e)[:120])]
        if rec is not None:
            os.makedirs(os.path.join(out_dir, "candidates"), exist_ok=True)
            write_json(os.path.join(out_dir, "candidates", it["version"] + ".json"), rec)
        bad += bool(errs)
        report.append({"version": it["version"], "source_id": sid, "gate_check": "PASS" if not errs else "FAIL",
                       "errors": [list(e) for e in errs], "content_sha256": rec and rec["content_sha256"], "publishable": False,
                       "human_approval": "NOT_GRANTED", "state_status": it["status"]})
    os.makedirs(out_dir, exist_ok=True)
    write_json(os.path.join(out_dir, "report.json"), {"schema_version": "adp-wp6-metadata-report/v1", "analysis": "NONE", "candidates": report})
    for r in report:
        ctx.log("%s gate_check=%s %s" % (r["version"], r["gate_check"], ";".join("%s:%s" % tuple(e) for e in r["errors"])[:200]))
    if a.record_state and not bad and report:
        r = ctx.cli(["backfill-run", "--work-dir", ctx.bf, BF.HUMAN_START_FLAG, "--snapshot", ctx.snapshot, "--batch-size", str(len(report))]
                    + [x for c in report for x in ("--version", c["version"])])
        ctx.log("backfill-run (facts candidates in the state): rc=%d" % r.rc)
    return 1 if bad else 0


# ---------------------------------------------------------------------------------------------------------------- main
def parser():
    p = argparse.ArgumentParser(description="WP6 backfill batch helper (deterministic, no model calls)")
    p.add_argument("--work-root", default=WORK_ROOT)
    p.add_argument("--repo-slug", default=TRACKER_REPO)
    p.add_argument("--session-prefix", default="subagent_coder", help="prefix of the session labels registered for the runs")
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("prepare", "integrate", "finish", "status", "metadata", "prepare-agent-revision", "reset-failed"):
        s = sub.add_parser(name)
        s.add_argument("--version", action="append", default=None)
        if name == "reset-failed":
            s.add_argument("--fixed", default=None, help="what was fixed (recorded with the kept FAILED reason)")
        if name == "prepare-agent-revision":
            s.add_argument("--role", required=True, choices=("A", "B"))
        if name in ("prepare", "integrate", "finish"):
            s.add_argument("--batch", type=int, default=None)
        if name in ("integrate", "finish"):
            s.add_argument("--fail", action="append", default=None, metavar="VERSION=REASON",
                           help="record a stop condition seen by the orchestrator (agent failure, platform limit, credit shortage)")
        if name == "prepare":
            s.add_argument("--batch-size", type=int, default=MAX_BATCH)
        if name in ("integrate", "finish"):
            s.add_argument("--accept-instruction-mix", action="store_true",
                           help="go on although A, B and Integration of a version hold different INSTRUCTIONS.md; the mix is recorded")
        if name == "finish":
            s.add_argument("--max-revisions", type=int, default=1)
            s.add_argument("--allow-no-timings", action="store_true")
        if name == "status":
            s.add_argument("--no-commit-copy", action="store_true", help="do not write the copy under docs/evidence")
        if name == "metadata":
            s.add_argument("--record-state", action="store_true", help="also run backfill-run so the state holds the facts candidates")
    return p


def main(argv=None, ctx=None):
    a = parser().parse_args(argv)
    ctx = ctx or Ctx(a.work_root, repo_slug=a.repo_slug, session_prefix=a.session_prefix)
    try:
        return {"prepare": cmd_prepare, "integrate": cmd_integrate, "finish": cmd_finish, "status": cmd_status, "metadata": cmd_metadata,
                "prepare-agent-revision": cmd_prepare_agent_revision, "reset-failed": cmd_reset_failed}[a.cmd](ctx, a)
    except SystemInconsistency as e:
        print("STOP (system-wide inconsistency): %s" % e, file=sys.stderr)
        return 3
    except (ValueError, OSError, BF.BackfillError, INV.InventoryError) as e:
        print("%s failed: %s" % (a.cmd, e), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
