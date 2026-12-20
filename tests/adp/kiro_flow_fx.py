"""WP8-A final, Tracks C to E: a SYNTHETIC world for the package=kiro path through the shared production code.

Only two things are synthetic: the Agent invocation (agent outputs are fixtures written by the test, the way a Scheduled Task sub-agent would write
them) and every remote (GitHub reads through `FakeClient`, GitHub writes through `adp.delivery.SimulatedRemote`). Everything else is the production
module: adp.pipeline.plan_only (collect, dedupe, plan), adp.kiro_cli (decision, Permission Gate, bundle builder, run-targets-verify), adp.dual
(Agent A/B contract, Integration), adp.agentic (validation, bilingual record, Quality Gate), adp.candidate_gate, adp.delivery_run and adp.delivery.

The registry is a deep copy of the shipped sources.json with the three Kiro Crew GitHub sources enabled and given synthetic permissions IN MEMORY (the file is
never changed, the production registry never carries these permissions). The package is the shipped packages/kiro definition itself (no temp copy, no
changed division, display_name or role): ide, cli, web and powers stay required without a source, so the package state is COLLECTION_PARTIAL and only a valid
scope declaration lets the Crew division through the Quality Gate. A title that is only "Kiro v1.1.0 (stable)" is a TITLE_VERSION_ONLY block, so the Agent
output carries a title written from the confirmed changes (agent_output, titled=True).
"""
import contextlib
import copy
import json
import os
from unittest import mock

from adp import adapters as A
from adp import agentic as AG
from adp import dual as DU
from adp import kiro_division as KD
from adp import kiro_scope as KS
from adp import permission_gate as PG
from adp import pipeline as PL
from adp.package import load_package
from adp.registry import REGISTRY_PATH, Registry
from adp.util import REPO_ROOT, read_json, write_json
from adp_helpers import NOW, FakeClient, file_resp, releases_resp, tags_resp
from kiro_synth_registry import synthetic_source
from test_adp_agentic import _out_c2
from test_adp_dual import _agent, _integration, _write

REPO = "repos/kirodotdev/KiroCrew"
TAGS, REL, FILE, README = REPO + "/tags", REPO + "/releases", REPO + "/contents/CHANGELOG.md", REPO + "/contents/README.md"
CREW = ("kiro-crew-git-tags", "kiro-crew-release-meta", "kiro-crew-git-files")
SECTION = "## [%s] - 2026-12-0%d\n\nCompatibility: breaking for scripts\n\nUses the Amazon Bedrock runtime now\n\n"
ALL_STAGES = (PG.STAGE_PROCESS, PG.STAGE_PUBLISH, PG.STAGE_REDISTRIBUTE)
SOURCES = ["kiro-crew-release-meta", "kiro-crew-git-files"]


SYN_HOST = "https://example.invalid/kirodotdev/KiroCrew"


def syn_releases_resp(*items):
    """releases_resp with view-facing URLs on example.invalid: the Kiro UI (site/src/lib/product-view.ts kiroSyntheticProblems) accepts a SYNTHETIC view
    only when every item source.url host is example.invalid. The API endpoints (repos/kirodotdev/KiroCrew/...) are unchanged."""
    return A.Response(200, json.dumps([{"tag_name": t, "name": t, "published_at": "2026-12-01T00:00:00Z", "prerelease": pre, "draft": dr,
                                        "html_url": "%s/releases/tag/%s" % (SYN_HOST, t), "body": "SECRET BODY TEXT"} for t, pre, dr in items]).encode())


def syn_file_resp(path, text):
    r = file_resp(path, text)
    d = json.loads(r.body)
    d["html_url"] = "%s/blob/main/%s" % (SYN_HOST, path)
    return A.Response(200, json.dumps(d).encode())


def changelog(versions):
    return "# Changelog\n\n" + "".join(SECTION % (v, i % 9 + 1) for i, v in enumerate(versions)) + "## [0.0.1] - 2026-01-01\n\nold\n"


KIRO_DEV_SOURCES = ("kiro-changelog-feed", "kiro-changelog-md", "kiro-changelog-ide-md", "kiro-changelog-cli-md", "kiro-changelog-web-md", "kiro-blog-feed")


def synthetic_kiro_registry(stages=ALL_STAGES, enabled=CREW):
    """In-memory copy of the shipped registry. `enabled` Kiro sources get synthetic permissions for `stages` (enabled="ALL": every Kiro source, which
    mode EXECUTE of kiro-run needs because it refuses while any Kiro source is disabled). Nothing is written to sources.json."""
    doc = read_json(REGISTRY_PATH)
    for s in doc["sources"]:
        if s["package_id"] != "kiro":
            continue
        if s["source_id"] in ("kiro-changelog-feed", "kiro-changelog-page"):
            s["role"] = "AUXILIARY"  # the official site sources stay disabled; the pilot scope is the Crew repository (wp8b-pilot-plan.md section 4)
        if s["source_id"] in KIRO_DEV_SOURCES and enabled != "ALL" and s["source_id"] not in enabled:
            s.update(enabled=False, enabled_at=None, enabled_by=None, verified_at=None, verified_by=None)  # the Crew world: the kiro.dev collection targets are not read here (their adapter is tested in test_adp_wp9_kiro_web.py)
        if enabled == "ALL" or s["source_id"] in enabled:
            syn = synthetic_source(s["source_id"], stages)
            for k in ("eligibility_status", "permission_evidence", "automation_permission", "classification") + tuple(PG.STAGE_PERMISSION_KEY.values()):
                s[k] = syn[k]
            s.update(enabled=True, enabled_by="synthetic", enabled_at="2026-12-09", verified_by="synthetic", verified_at="2026-12-09", reeval_due="2027-06-01")
    return Registry(doc, now=NOW)


def crew_declaration(cfg, sources=CREW, window=("2026-01-01", "2026-12-31"), declared_at="2026-12-01", valid_until="2027-06-01"):
    """A SYNTHETIC approved scope declaration for the Crew division of the shipped package (it stands in for the human decision; no declaration is committed).
    It names the Crew sources that may be analysis input (kiro-crew-release-notes is disabled and an AUXILIARY source, so it is not named) and declares every
    other item unsupported. The package snapshot is the shipped division layout."""
    snap = {k: sorted(v["source_ids"]) for k, v in cfg["divisions"].items()}
    d = {"schema_version": KS.DECLARATION_SCHEMA, "package": "kiro", "declared_at": declared_at, "valid_until": valid_until, "package_snapshot": snap,
         "approved_scope": [{"division": "crew", "source_id": sid, "window": {"from": window[0], "to": window[1], "basis": "APPROVED_BACKFILL"}}
                            for sid in sorted(sources)],
         "declared_unsupported": [{"item": i, "reason_code": "NO_SOURCE", "review_date": "2027-01-15"} for i in sorted(set(KD.ITEMS) | set(snap)) if i != "crew"],
         "public_statement_ref": "syn-statement-v1"}
    return KS.approve(d, "synthetic-human-reviewer", "2026-12-02")


class World:
    """A synthetic Kiro Crew repository with one release per version (newest first in `versions`). The package is the shipped packages/kiro definition.
    `declaration` is the synthetic approved Crew scope declaration that the helpers below make the committed one for their call (None: no declaration)."""

    def __init__(self, tmp_path, versions=("1.2.0", "1.1.0", "1.0.0"), stages=ALL_STAGES, enabled=CREW, declared=True):
        self.tmp, self.versions = tmp_path, list(versions)
        self.reg = synthetic_kiro_registry(stages, enabled)
        self.client = self.make_client()
        self.cfg, self.gate_cfg = self.loader("kiro", self.reg)
        self.declaration = crew_declaration(self.cfg) if declared else None

    def loader(self, pid, reg):
        cfg, gate_cfg = load_package(pid, reg)  # the shipped packages/<pid> definition, never a copy
        if pid == "kiro":
            roles = dict(cfg["source_role_overrides"])
            for sid in KIRO_DEV_SOURCES:
                if not reg.get(sid).get("enabled"):
                    roles[sid] = "AUXILIARY"  # a disabled kiro.dev source is not required in the Crew world
            cfg = dict(cfg, source_role_overrides=roles)
        return cfg, gate_cfg

    def scope(self):
        """The declaration as the committed one (adp.kiro_scope.committed_declaration test seam), or no declaration.
        No declaration means neither a committed declaration nor a committed policy: packages/kiro now ships the owner approved Crew scope policy and
        declaration (2026-12-19), so the no-declaration state is made explicit here (in process only, nothing is written)."""
        if self.declaration is not None:
            return KS._testing_declaration(self.declaration)
        stack = contextlib.ExitStack()
        stack.enter_context(mock.patch.object(KS, "committed_declaration", lambda package: None))
        stack.enter_context(mock.patch.object(KS, "committed_policy", lambda package: None))
        return stack

    def make_client(self, text=None, versions=None):
        vs = versions or self.versions
        return FakeClient({TAGS: tags_resp(*["v" + v for v in vs]), REL: syn_releases_resp(*[("v" + v, False, False) for v in vs]),
                           FILE: syn_file_resp("CHANGELOG.md", text or changelog(vs)), README: syn_file_resp("README.md", "# KiroCrew\n"),
                           "repos/kirodotdev/Kiro/issues": A.Response(200, b"[]"), "repos/kirodotdev/powers": A.Response(200, b"[]")})

    def plan(self, published=None, open_prs=None, name="plan-dir", cap=3, client=None):
        """Collect, dedupe and plan through adp.pipeline.plan_only (production code). Returns the plan.json dict."""
        d = os.path.join(str(self.tmp), name)
        ad = PL.github_adapters(self.reg, "kiro", client or self.client, "initial", 10, set(published or {}))
        PL.plan_only(self.reg, self.cfg, ad, NOW, d, published=published or {}, open_prs=open_prs, orphan_branches=set(), session_cap=cap)
        return read_json(os.path.join(d, "plan.json"))


def uid_of(version):
    return "kiro-release-v%s" % version


TITLE = {"en": "Kiro v%s: Amazon Bedrock runtime now used, scripts may break", "ja": "Kiro v%s: Amazon Bedrock ランタイムを使用、スクリプトに影響の可能性"}


def agent_output(bundle, man, role, mutate=None, titled=True):
    """A well-formed Agent A or B output for a Kiro bundle (the fixture stands in for the sub-agent: only the invocation is synthetic). titled=True adds the
    title the agent writes from the confirmed CHANGELOG content (a version-only title is not written by the fixture)."""
    o = _agent(bundle, man, role)
    o["sources"] = list(SOURCES)
    if titled:
        ver = bundle["candidate"]["version"].lstrip("v")
        o["title"] = {k: v % ver for k, v in TITLE.items()}
    if mutate:
        mutate(o)
    return o


def run_agents(directory, now=NOW, uids=None, mut_a=None, mut_b=None, titled=True):
    """dual-prepare, Agent A and B outputs for every bundle (or `uids`), dual-register-run A and B, dual-integration-prepare. Returns {uid: (a, b)}."""
    man = DU.dual_prepare(directory, now)
    outs = {}
    bundles = {u: read_json(os.path.join(directory, "analysis-input", u + ".json")) for u in (uids or [f[:-5] for f in sorted(os.listdir(os.path.join(directory, "analysis-input")))])}
    for uid, b in bundles.items():
        a, bb = agent_output(b, man, "A", mut_a, titled), agent_output(b, man, "B", mut_b, titled)
        _write(directory, "A", uid, a)
        _write(directory, "B", uid, bb)
        outs[uid] = (a, bb)
    DU.register_run(directory, "A", "COMPLETED", now, "session-a")
    DU.register_run(directory, "B", "COMPLETED", now, "session-b")
    return outs


def run_integration(directory, outs, now=NOW):
    """dual-integration-prepare and the Integration output for each update, then dual-register-run INTEGRATION."""
    res = DU.dual_integration_prepare(directory, now)
    assert all(r["result"] == "READY" for r in res["results"]), res
    man = DU.load_manifest(directory)
    for uid, (a, b) in outs.items():
        bundle = read_json(os.path.join(directory, "analysis-input", uid + ".json"))
        inp = read_json(os.path.join(directory, "integration-input", uid + ".json"))
        _write(directory, "INTEGRATION", uid, _integration(bundle, man, a, b, inp))
    DU.register_run(directory, "INTEGRATION", "COMPLETED", now, "session-i")


def dual_flow(directory, **kw):
    outs = run_agents(directory, **kw)
    run_integration(directory, outs)
    return outs


# ---------------------------------------------------------------------------------------------------------------- kiro-run, persist, deliver
import argparse  # noqa: E402

from adp import cli  # noqa: E402
from adp import delivery as D  # noqa: E402
from adp import input_manifest as IM  # noqa: E402
from adp import kiro_cli as KC  # noqa: E402
from adp import pinning as PIN  # noqa: E402
from adp import trust as T  # noqa: E402
from adp.util import branch_name  # noqa: E402

DEFN = os.path.join(str(REPO_ROOT), "docs", "ops", "scheduled-tasks", "kiro.json")
HEAD = "a" * 40


def kiro_run(tmp, world, plan, mode="DRY_RUN", open_prs=(), state_root=None, client=None, name="out", registry=None, now=NOW, verify=None):
    """`adp.cli kiro-run` (adp.kiro_cli.run with the production run-targets-verify). Returns (exit code, kiro-run.json or None, Namespace)."""
    p = os.path.join(str(tmp), name + "-plan.json")
    write_json(p, plan)
    a = argparse.Namespace(plan=p, state_root=state_root or os.path.join(str(tmp), "kiro-state"), scheduled_definition=DEFN, mode=mode,
                           open_pr_branch=list(open_prs), out=os.path.join(str(tmp), name))
    with world.scope():
        rc = KC.run(a, verify or cli._run_targets_verify, registry or world.reg, now, client or world.client, world.loader)
    rp = os.path.join(a.out, "kiro-run.json")
    return rc, (read_json(rp) if os.path.isfile(rp) else None), a


def git_runner(head=HEAD, dirty=""):
    def run(args, cwd):
        if args[:2] == ["git", "rev-parse"] and "HEAD" in args:
            return 0, head + "\n"
        if "--is-shallow-repository" in args:
            return 0, "false\n"
        if args[:2] == ["git", "fsck"]:
            return 0, ""
        if args[:2] == ["git", "status"]:
            return 0, dirty
        return 1, ""
    return run


def api_runner(rid=T.TRACKER_REPO_ID, tip=HEAD):
    def api(path):
        if path.endswith("/git/ref/heads/main"):
            return {"object": {"sha": tip}}
        return {"id": rid, "full_name": T.TRACKER_SLUG}
    return api


def gate_runner(**kw):
    """Fake git and gh only (the external boundary of the Runtime Gate). The gate logic itself is production code."""
    return {"run": git_runner(kw.get("head", HEAD), kw.get("dirty", "")), "api": api_runner(kw.get("rid", T.TRACKER_REPO_ID), kw.get("tip", HEAD))}


def deliver(world, run_dir, remote, kiro_plan=None, execute=True, env=None, runner=None, registry=None, **kw):
    """The Kiro Draft PR delivery contract (adp.kiro_cli.deliver): PUBLISH permission, Delivery Gate (EXECUTE), Candidate Gate, Draft PR on the SimulatedRemote."""
    if kiro_plan is None:  # the kiro-plan.json that kiro-run wrote next to the run directory (out/analyze or out/resume/<id>)
        up = [os.path.join(run_dir, "..", "kiro-plan.json"), os.path.join(run_dir, "..", "..", "kiro-plan.json")]
        kiro_plan = read_json(next(x for x in up if os.path.isfile(x)))
    with world.scope():
        return KC.deliver(run_dir, registry or world.reg, NOW, remote, kiro_plan=kiro_plan, execute=execute, base_tip=remote.main_tip(), loader=world.loader,
                          env={D.WRITE_ENV: "1"} if env is None else env, runner=runner or gate_runner(), definition=read_json(DEFN), repo=T.TRACKER_SLUG, **kw)


def build_manifest(world, run_dir, uid, bind=True, base=None):
    """The Reproducible Input Manifest of a bundle (production adp.input_manifest), written below <run_dir>/../manifests. bind=True binds the dual outputs present in
    run_dir. base: the manifest already stored in the run state (a resumed run binds the stored manifest, as the scheduled prompt does: it never builds a new one)."""
    bundle = read_json(os.path.join(run_dir, "analysis-input", uid + ".json"))
    sec = bundle["changelog_section"]
    if base is None:
        pf = PIN.fetch_pinned_file(world.client, world.reg.get(sec["source_id"]), sec["repo"], sec["path"], sec["commit_sha"])
        base = IM.build_manifest(bundle, pf, world.reg, world.cfg, world.gate_cfg)
    man = IM.bind_outputs(base, run_dir) if bind else base
    mdir = os.path.join(os.path.dirname(run_dir), "manifests")
    os.makedirs(mdir, exist_ok=True)
    write_json(IM.manifest_path(mdir, uid), man)
    return mdir, man


def persist(a, run_dir, uid, mdir=None):
    """`adp.cli run-state-persist` for package kiro with the kiro-plan.json of kiro-run (the state key is the plan's content hash)."""
    argv = ["run-state-persist", "--package", "kiro", "--update-id", uid, "--plan", os.path.join(a.out, "kiro-plan.json"), "--out", run_dir,
            "--state-root", os.path.join(a.state_root, "runs")]
    return cli.main(argv + (["--manifest-dir", mdir] if mdir else []))


def ingest(world, run_dir):
    """`adp.cli dual-ingest --package kiro`: the shared dual ingest with the Kiro Quality Gate entry (adp.kiro_cli.quality_gate)."""
    with world.scope():
        return DU.dual_ingest(world.reg, world.cfg, world.gate_cfg, run_dir, NOW, quality_gate=KC.quality_gate)


def branch_of(uid, content_sha256):
    return branch_name(uid, content_sha256)
