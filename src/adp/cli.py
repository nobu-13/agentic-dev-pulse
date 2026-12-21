"""Command line entry: python3 -m adp.cli run --package aidlc --out DIR [--repo owner/name] [--local-enable]

Reads GitHub only through `gh api` GET. `run`, `plan`, `analyze-*` never write to a remote. Only `deliver --execute` can
write (branch and Pull Request), and only with ADP_ENABLE_REMOTE_WRITES=1; `deliver` without --execute is a dry run.
--local-enable enables the package's ELIGIBLE GitHub sources in memory for this run only (sources.json is not changed).
"""
import argparse
import glob
import json
import os
import shlex
import sys

from . import adapters as A
from . import backfill as BF
from . import backfill_kiro as BK
from . import input_manifest as IM
from . import limits as LIM
from . import inventory as INV
from . import agentic as AG
from . import delivery as D
from . import delivery_run as DR
from . import dual as DU
from . import handoff as HO
from . import handoff_delivery as HD
from . import handoff_refetch as HR
from . import identity as ID
from . import coverage as COV
from . import workspace as WS
from . import pinning as PIN
from . import pipeline as PL
from . import publish_check as PC
from . import remote_state as RS
from . import run_state as RUNS
from . import generator_contracts as GC
from . import scheduled as SC
from . import scheduled_params as SP
from . import trust as TR
from .package import load_package, run_view
from .registry import Registry
from .util import is_inside_git_repo, iso, read_json, sha256_bytes, utc_now, write_json
from .registry import REGISTRY_PATH


def _workspace_cmds(a):
    try:
        if a.cmd == "agent-check":
            res = WS.check_output(a.workspace)
            print(json.dumps(res, indent=2, ensure_ascii=False))
            return 0 if res["ok"] else 1
        if a.cmd == "coverage-report":
            out, bundle = read_json(a.output), read_json(a.bundle)
            if "final_output" in out:
                out = out["final_output"]
            rep = COV.coverage_report(out, bundle)
            if a.out:
                write_json(a.out, rep)
            print(json.dumps(rep, indent=2, ensure_ascii=False))
            return 0
        now = utc_now()
        if a.cmd == "dual-workspace":
            f = WS.prepare_agent_workspaces if a.stage == "agents" else WS.prepare_integration_workspace
            print(json.dumps(f(a.out, a.root, now), indent=2))
            return 0
        print(json.dumps(WS.collect_output(a.out, a.root, a.role, _other_markers(a.out, a.role)), indent=2))
        return 0
    except (WS.WorkspaceError, DU.DualError, OSError, ValueError, KeyError) as e:
        print("%s FAILED: %s" % (a.cmd, str(e)[:240]), file=sys.stderr)
        return 1


def _other_markers(out_dir, role):
    """Run ids of the other roles (and, once registered, their output hashes): none of them may appear in an agent's input files."""
    man = DU.load_manifest(out_dir)
    marks = []
    for r in DU.ROLES:
        if r != role:
            marks.append(man["runs"][r]["run_id"])
            marks += [o["output_sha256"] for o in man["runs"][r].get("outputs", {}).values()]
    return marks


def main(argv=None):
    ap = argparse.ArgumentParser(prog="adp")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--package", required=True)
    r.add_argument("--out", required=True)
    r.add_argument("--repo", default=None, help="owner/name for read-only delivery re-checks (dry run)")
    r.add_argument("--data-dir", default="data", help="published records directory (read for re-run dedupe)")
    r.add_argument("--local-enable", action="store_true")
    r.add_argument("--mode", choices=("initial", "incremental"), default="initial",
                   help="initial: read all pages up to --max-pages (full, bounded). incremental: read releases newest "
                        "first and stop at the first page with an already published item (cheap, usually 1 page per source)")
    r.add_argument("--max-pages", type=int, default=10, help="page cap per endpoint (100 items per page); a hit cap means a non-exhaustive scope")
    pl = sub.add_parser("plan", help="collect and plan only (no records, no template path); writes plan.json and plan-summary.json")
    pl.add_argument("--package", required=True)
    pl.add_argument("--out", required=True)
    pl.add_argument("--repo", default=None, help="owner/name; read the remote main published state (read-only)")
    pl.add_argument("--data-dir", default="data")
    pl.add_argument("--local-enable", action="store_true")
    pl.add_argument("--max-pages", type=int, default=10)
    pl.add_argument("--state-root", default=None, help="package kiro only (required): the kiro-* state root whose cumulative request budget and 403/429 stop apply to the plan's requests")
    pl.add_argument("--request-budget", type=int, default=None, help="package kiro only: the SOURCE-ACQUISITION hard limit of the Run (default 10; not a limit on all requests: own-repository state_check and delivery requests are counted apart and never stopped), kept in the Kiro Run State; a later process cannot change it (a different value is refused), absent means the stored one")
    pl.add_argument("--launch-cap", type=int, default=None, help="package kiro only: the most gh api launches THIS command may start for the Kiro GitHub sources (1 to 9; counted per launch and refused before the launch; absent means only the request budget limits it). The cap is per command, so give each command its share")
    pl.add_argument("--composed", default=None, metavar="DIR", help="package kiro, scheduled run (with --scheduled-definition): the --out of scheduled-compose; state root, budget and prompt additions are checked against docs/ops/scheduled-task-parameters/kiro.json (exit 2 otherwise)")
    pl.add_argument("--manual-run", action="store_true", help="package kiro: explicit manual run, the product parameters are not enforced")
    pl.add_argument("--session-cap", type=int, default=None, help="per-run analysis cap of the Scheduled Task (<= package max_updates_per_session)")
    pl.add_argument("--scheduled-definition", default=None, metavar="PATH",
                    help="Scheduled Task run: read session.session_cap from this definition (docs/ops/scheduled-tasks/<package>.json). "
                    "Unreadable, wrong package or invalid value exits 2 (no fallback to the system max). A different --session-cap exits 2. "
                    "Without it the run is a manual run: --session-cap or the system max applies")
    pr = sub.add_parser("analyze-prepare", help="collect, plan and write analysis-input/<update_id>.json for the Kiro agent")
    pr.add_argument("--package", required=True)
    pr.add_argument("--out", required=True)
    pr.add_argument("--select", action="append", default=None, help="update_id to analyze (repeatable); default: latest stable")
    pr.add_argument("--latest-stable", type=int, default=None, help="manual runs only: newest N stable releases (default 1). Not allowed with --run-decision")
    pr.add_argument("--run-decision", default=None, metavar="PATH",
                    help="Scheduled Task run: the run-decision.json of run-state-decide. Required with --scheduled-definition. Without --select the targets are all "
                    "ANALYZE ids of the decision; --select must name ids of analyze_or_resume. A candidate that is not in the decision or whose content hash "
                    "changed exits 2 and nothing is prepared. Never reselects")
    pr.add_argument("--composed", default=None, metavar="DIR", help="package kiro, scheduled run (with --scheduled-definition): the --out of scheduled-compose; state root, budget and prompt additions are checked against docs/ops/scheduled-task-parameters/kiro.json (exit 2 otherwise)")
    pr.add_argument("--manual-run", action="store_true", help="package kiro: explicit manual run, the product parameters are not enforced")
    pr.add_argument("--session-cap", type=int, default=None, help="per-run analysis cap of the Scheduled Task (<= package max_updates_per_session); "
                    "the chosen set (--select values or the --latest-stable result) larger than the effective cap exits 2; never clamped")
    pr.add_argument("--scheduled-definition", default=None, metavar="PATH",
                    help="Scheduled Task run: read session.session_cap from this definition (docs/ops/scheduled-tasks/<package>.json). "
                    "Unreadable, wrong package or invalid value exits 2 (no fallback to the system max). A different --session-cap exits 2. "
                    "Without it the run is a manual run: --session-cap or the system max applies")
    pr.add_argument("--data-dir", default="data")
    pr.add_argument("--repo", default=None, help="owner/name; read the remote main published state, open PRs and orphan "
                    "branches (read-only) so already proposed updates are not analyzed again")
    pr.add_argument("--local-enable", action="store_true")
    pr.add_argument("--max-pages", type=int, default=10)
    pr.add_argument("--state-root", default=None, help="package kiro only (required): the kiro-* state root whose cumulative request budget and 403/429 stop apply to the requests")
    pr.add_argument("--request-budget", type=int, default=None, help="package kiro only: the SOURCE-ACQUISITION hard limit of the Run (default 10; not a limit on all requests: own-repository state_check and delivery requests are counted apart and never stopped), kept in the Kiro Run State; a later process cannot change it (a different value is refused), absent means the stored one")
    pr.add_argument("--launch-cap", type=int, default=None, help="package kiro only: the most gh api launches THIS command may start for the Kiro GitHub sources (1 to 9; counted per launch and refused before the launch; absent means only the request budget limits it). The cap is per command, so give each command its share")
    pr.add_argument("--max-input-chars", type=int, default=None,
                    help="raise the bundle budget (default %d, ceiling %d) to read a larger CHANGELOG section whole; costs more credits"
                    % (AG.MAX_INPUT_CHARS, AG.MAX_INPUT_CHARS_CEILING))
    pr.add_argument("--supplement", action="append", default=None, metavar="PATH@COMMIT[:START-END]",
                    help="bounded supplementary primary source (repeatable, at most the package's supplement_max_files, default %d, hard ceiling %d; %d chars each, %d in total): a file of the "
                    "eligible repository read with ?ref=<commit>. COMMIT is a full 40-hex SHA or 'release' (the analyzed release's own "
                    "commit); a supplement is read only at that release's commit. Allowed paths: the registry endpoints of the "
                    "git-files source and the package's supplement_path_prefixes and exact supplement_paths" % (
                        PIN.SUPPLEMENT_MAX_FILES, PIN.SUPPLEMENT_MAX_FILES_CEILING, PIN.SUPPLEMENT_MAX_FILE_CHARS, PIN.SUPPLEMENT_MAX_TOTAL_CHARS))
    rt = sub.add_parser("run-targets-verify", help="Scheduled Task: verify that the prepared bundles are exactly the targets run-state-decide approved (exit 0 ok, 1 mismatch, 2 invalid input)")
    rt.add_argument("--decision", required=True, help="run-decision.json")
    rt.add_argument("--plan", required=True, help="the plan.json that run-state-decide read")
    rt.add_argument("--scheduled-definition", required=True, metavar="PATH")
    rt.add_argument("--analyze-dir", required=True, help="the --out directory of analyze-prepare for the ANALYZE items")
    rt.add_argument("--resume-root", default=None, help="directory holding <update_id>/analysis-input/<update_id>.json of the RESUME items")
    _backfill_batch_args(rt)
    ing = sub.add_parser("analyze-ingest", help="validate analysis-output/<update_id>.json, build records, Gate, dry run, site preview")
    ing.add_argument("--package", required=True)
    ing.add_argument("--out", required=True)
    ing.add_argument("--repo", default=None, help="owner/name: read the remote main published state and open PRs (read-only) for the "
                     "Gate and the delivery dry run. Without --repo the local data/ directory is used (labelled in the summary)")
    ing.add_argument("--data-dir", default="data", help="published records directory, used only without --repo")
    ing.add_argument("--local-enable", action="store_true")
    dp = sub.add_parser("dual-prepare", help="dual-agent: create the A/B/Integration directories and the run manifest for analysis-input/ (no model is called)")
    dp.add_argument("--out", required=True, help="the --out directory of analyze-prepare")
    dp.add_argument("--dual-run-id", default=None)
    dr = sub.add_parser("dual-register-run", help="dual-agent: record that Agent A, Agent B or the Integration run finished or failed, and freeze its output hashes")
    dr.add_argument("--out", required=True)
    dr.add_argument("--role", required=True, choices=DU.ROLES)
    dr.add_argument("--status", required=True, choices=("COMPLETED", "FAILED"))
    dr.add_argument("--session-ref", default=None, help="opaque label of the separate run or session (an operator attestation, not verified by Python)")
    dr.add_argument("--failure", default=None, help="required with --status FAILED")
    dr.add_argument("--revision", action="store_true", help="re-register a COMPLETED run after validator feedback on its own output (append-only audit trail; needs --reason and a new --session-ref)")
    dr.add_argument("--reason", default=None, help="required with --revision")
    di = sub.add_parser("dual-integration-prepare", help="dual-agent: build integration-input/<update_id>.json once A and B are complete and valid")
    di.add_argument("--out", required=True)
    dg = sub.add_parser("dual-ingest", help="dual-agent: verify A, B and the integration, then validate, Gate, dry run and preview the final analysis")
    dg.add_argument("--package", required=True)
    dg.add_argument("--out", required=True)
    dg.add_argument("--repo", default=None)
    dg.add_argument("--data-dir", default="data")
    dg.add_argument("--local-enable", action="store_true")
    dg.add_argument("--input-manifest-dir", default=None, help="directory of <update_id>.input-manifest.json: a verified, output-bound Reproducible Input Manifest is required for every update (new analyses)")
    mb = sub.add_parser("manifest-build", help="Reproducible Input Manifest: read the pinned CHANGELOG (Contents API) and write <update_id>.input-manifest.json for an existing bundle; refused unless the manifest alone reproduces the bundle hash")
    mb.add_argument("--bundle", required=True)
    mb.add_argument("--out", required=True, help="manifest file to write")
    mb.add_argument("--max-input-chars", type=int, default=None, help="the --max-input-chars the bundle was built with (not recorded in the bundle); omit for the default budget")
    mb.add_argument("--allow-input-budget-tail", action="store_true", help="accept a CHANGELOG section longer than the input budget: the analyzed head and the "
                    "unanalyzed INPUT_BUDGET tail are both recorded (needs --max-input-chars; the rebuild must still reproduce the bundle)")
    mv = sub.add_parser("manifest-verify", help="Reproducible Input Manifest: offline checks of the manifest, optionally its bindings to a dual run directory")
    mv.add_argument("--manifest", required=True)
    mv.add_argument("--dual-out", default=None, help="dual run --out directory: also check the bundle and the A, B, Integration input and output hashes")
    mv.add_argument("--generation-contract", action="store_true", help="verify the bindings under the registered generator generation the manifest names (an old artifact); default: the current generation only")
    mr = sub.add_parser("manifest-rebuild", help="Reproducible Input Manifest: rebuild the Input Bundle from the manifest and the official source at the pinned commit; the hash must equal the manifest")
    mr.add_argument("--manifest", required=True)
    mr.add_argument("--out", required=True, help="bundle file to write (keep it outside git: it holds CHANGELOG excerpts)")
    mr.add_argument("--report", default=None, help="rebuild report to write (rebuild metadata, separate from the original fetch metadata)")
    mo = sub.add_parser("manifest-bind", help="Reproducible Input Manifest: record the Agent A/B, Integration input and Integration output hashes of a dual run directory in the manifest")
    mo.add_argument("--manifest", required=True)
    mo.add_argument("--dual-out", required=True)
    mo.add_argument("--out", default=None, help="write here instead of replacing --manifest")
    iv = sub.add_parser("inventory", help="read-only: fetch all pages of Releases metadata and tags of the official repo plus CHANGELOG sections, write a snapshot and report (no analysis)")
    iv.add_argument("--repo", default="awslabs/aidlc-workflows")
    iv.add_argument("--out-dir", required=True)
    iv.add_argument("--max-pages", type=int, default=INV.DEFAULT_MAX_PAGES)
    iv.add_argument("--package", default=None, help="kiro: build the Kiro backfill inventory from --plan (every candidate with its decision and reason) and the Crew CHANGELOG.md sections (one metered read through the Kiro Run State, or --changelog-file); then backfill-init --snapshot")
    iv.add_argument("--plan", default=None, help="package kiro: plan.json of `plan --package kiro`")
    iv.add_argument("--state-root", default=None, help="package kiro: a directory named kiro-* (the same Run State as the plan; the CHANGELOG read is counted there)")
    iv.add_argument("--request-budget", type=int, default=None, help="package kiro: the SOURCE-ACQUISITION hard limit of the Run (not a limit on all requests), the same one number as plan and kiro-run; absent means the stored one")
    iv.add_argument("--launch-cap", type=int, default=None)
    iv.add_argument("--runs-root", default=None, help="package kiro: committed run state root (evidence/runs): candidates that already have a stored analysis are marked")
    iv.add_argument("--changelog-file", default=None, help="package kiro, offline: a CHANGELOG.md text instead of the metered read")
    iv.add_argument(BF.HUMAN_START_FLAG, dest="human_start", action="store_true", help="package kiro: required, a human explicitly starts a historical backfill")
    bi = sub.add_parser("backfill-init", help="historical backfill: create the state file from a COMPLETE inventory snapshot (human-started mode)")
    bs = sub.add_parser("backfill-run", help="historical backfill: prepare one batch of versions (human-started mode)")
    bc = sub.add_parser("backfill-complete", help="historical backfill: record a version as DONE after dual-ingest and the Quality Gate accepted it")
    bk = sub.add_parser("backfill-skip", help="historical backfill (package kiro): end an item as SKIPPED with DUPLICATE_OF:<DONE update id> or INSUFFICIENT_SOURCES:<ref>, never FAILED")
    bt = sub.add_parser("backfill-status", help="historical backfill: counts by status and tier, and the INFERENCE estimate of a full backfill")
    for x in (bi, bs, bc, bk, bt):
        x.add_argument("--work-dir", required=True)
    bk.add_argument("--version", required=True)
    bk.add_argument("--code", required=True, choices=BK.SKIP_CODES)
    bk.add_argument("--ref", required=True, help="DUPLICATE_OF: the update id of the DONE item it repeats; INSUFFICIENT_SOURCES: a short reason code")
    bk.add_argument("--note", required=True, help="why, and how to re-evaluate it")
    for x in (bi, bs, bc, bk):
        x.add_argument(BF.HUMAN_START_FLAG, dest="human_start", action="store_true", help="required: a human explicitly starts a historical backfill")
    for x in (bi, bs):
        x.add_argument("--snapshot", required=True)
    bi.add_argument("--version", action="append", default=None, help="limit targets to this version (repeatable)")
    bs.add_argument("--version", action="append", default=None, help="prepare only this version of the state (repeatable); other items stay untouched")
    bs.add_argument("--batch-size", type=int, default=5)
    bs.add_argument("--retry-failed", action="store_true")
    bc.add_argument("--version", required=True)
    bc.add_argument("--out", required=True, help="the --out directory of dual-ingest")
    bc.add_argument("--credits", type=float, default=None, help="credits REPORTED by the platform for this version; omit for NOT_MEASURED")
    bc.add_argument("--credits-source", default=None)
    bc.add_argument("--agent-seconds", type=int, default=None, help="sum of the run seconds the agents reported for this version (REPORTED); omit if unknown")
    bc.add_argument("--revision", action="store_true", help="re-complete a DONE version with a later registered Integration revision of the same pinned input (own --out directory); a DONE item is never changed otherwise")
    bc.add_argument("--input-manifest-dir", default=None, help="directory of <update_id>.input-manifest.json: a verified, output-bound Reproducible Input Manifest is required (new analyses)")
    dl = sub.add_parser("deliver", help="hand analyze-ingest records to GitHub Delivery: dry run by default, --execute creates "
                        "a branch and a Pull Request (needs ADP_ENABLE_REMOTE_WRITES=1)")
    dl.add_argument("--package", required=True)
    dl.add_argument("--out", required=True, help="the --out directory of analyze-prepare and analyze-ingest")
    dl.add_argument("--repo", required=True, help="tracker repository owner/name (checked against the Scheduled Task definition by scheduled-check)")
    dl.add_argument("--composed", default=None, metavar="DIR", help="package kiro: the --out of scheduled-compose (checked against docs/ops/scheduled-task-parameters/kiro.json; the state root is the parent of --state-dir)")
    dl.add_argument("--manual-run", action="store_true", help="package kiro: explicit manual run, the product parameters are not enforced")
    dl.add_argument("--expect-dual", action="store_true", help="the run directory must come from dual-ingest: a record without verified dual evidence is refused")
    dl.add_argument("--execute", action="store_true", help="really write: branch, files, Pull Request. Default is a dry run")
    dl.add_argument("--state-dir", default=None, help="committed run state root (run-state-persist): the PR then also carries the manifest, outputs, record, gate result, review digest and state of each update under evidence/runs/")
    dl.add_argument("--local-enable", action="store_true", help="needed when analyze-ingest ran with --local-enable; such data can only be dry-run")
    dl.add_argument("--state-keys-plan", default=None, metavar="PATH", help="plan.json whose candidates carry record_content_sha256 (a re-analysis): such an update keeps its record, branch and data path hash, and its run state is read under the candidate's content_sha256 (--state-dir)")
    dl.add_argument("--batch", action="store_true", help="package kiro only (Historical Backfill): put several quality-gate-passed records of this run directory into ONE Draft PR (branch adp/batch-<n>/<hash8>). All or nothing. Default: one update per PR")
    dl.add_argument("--update-id", action="append", default=None, metavar="ID", help="with --batch: the accepted update_id(s) to put in the PR (repeatable, at least two); default: every accepted record")
    dl.add_argument("--also-out", action="append", default=None, metavar="DIR", help="with --batch (package kiro): a further run directory (restored archive) whose accepted records join the batch (repeatable). Each record is checked against its own directory and the plan of --state-keys-plan; the Candidate Gate judges the union")
    vr = sub.add_parser("verify-refs", help="read-only: re-verify the evidence references of records against files at their pinned "
                        "commits (line number, line hash, quote, blob); writes a report, changes nothing")
    vr.add_argument("--package", required=True)
    vr.add_argument("--site-data", default=None, help="a site-data directory (reads updates/*.json)")
    vr.add_argument("--detail", action="append", default=None, help="a site-data detail file or a record file (repeatable)")
    vr.add_argument("--pin", action="append", default=None, metavar="UPDATE_ID=COMMIT", help="40-hex commit of the release when the record does not carry one")
    vr.add_argument("--files-dir", default=None, help="offline: read <DIR>/<commit>/<path> instead of the GitHub contents API")
    vr.add_argument("--out", default=None, help="write the JSON report here")
    sz = sub.add_parser("analysis-size", help="metric only: body characters of an analysis-output file per language, the ratio to the "
                        "analyzed CHANGELOG section and a repetition heuristic. Never a Gate finding or a publication condition")
    sz.add_argument("--package", required=True)
    sz.add_argument("--output", required=True, help="analysis-output/<update_id>.json")
    sz.add_argument("--bundle", default=None, help="the matching analysis-input/<update_id>.json (CHANGELOG characters are read from it)")
    sz.add_argument("--changelog-chars", type=int, default=None, help="characters of the analyzed CHANGELOG section (instead of --bundle)")
    sz.add_argument("--out", default=None, help="also write the JSON report here")
    dw = sub.add_parser("dual-workspace", help="dual-agent: build a separate working directory per role (agent-A, agent-B, or integration) outside --out")
    dw.add_argument("--out", required=True)
    dw.add_argument("--root", required=True, help="parent directory of the role directories; must be outside --out")
    dw.add_argument("--stage", choices=("agents", "integration"), required=True)
    ac = sub.add_parser("agent-check", help="validate the output in one role directory and print a short, sanitized error list and the coverage numbers")
    ac.add_argument("--workspace", required=True)
    dco = sub.add_parser("dual-collect", help="dual-agent: audit one role directory and copy its output into --out (then run dual-register-run)")
    dco.add_argument("--out", required=True)
    dco.add_argument("--root", required=True)
    dco.add_argument("--role", required=True, choices=DU.ROLES)
    cr = sub.add_parser("coverage-report", help="metric only: CHANGELOG unit coverage (numerator and denominator), NOT_ANALYZED and quote budget of an analysis output")
    cr.add_argument("--output", required=True)
    cr.add_argument("--bundle", required=True)
    cr.add_argument("--out", default=None)
    pc = sub.add_parser("publish-check", help="decide publishability of the repository data/ directory by positive evidence")
    pc.add_argument("--dir", default=str(PC.CANONICAL_DATA_DIR), help="must be the repository data/ directory")
    pc.add_argument("--previous-index", default=None, help="optional: the index.json that is currently deployed; a withdrawal must list exactly its items")
    pc.add_argument("--inventory-snapshot", default=None, help="optional: an inventory snapshot; the version, commit and classification of Metadata-only items are cross-checked against it")
    pc.add_argument("--merge-context", choices=PC.MERGE_CONTEXTS, default=None,
                    help="main: merge-gated items (approval_mode PR_MERGE) count as approved (deploy job, push to main); pr: they are validated and reported as pending; default: they are refused")
    pc.add_argument("--base-ref", default=None,
                    help="git ref of the published base (CI: the PR base or the push's previous commit); an item whose detail differs from it is validated as an update of the published record")
    pc.add_argument("--allow-any-dir-for-tests", action="store_true", help=argparse.SUPPRESS)
    ac = sub.add_parser("approval-check", help="deploy gate: every item of data/site-data must be covered by a registered human approval")
    ac.add_argument("--live", action="store_true", help="read the approval comments from the GitHub REST API (deploy workflow); default: committed evidence copy")
    ac.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY", "nobu-13/agentic-dev-pulse"))
    ac.add_argument("--registry", default=None)
    sc = sub.add_parser("scheduled-check", help="verify that --repo and the clone origin are the tracker repository of a Scheduled Task definition")
    sc.add_argument("--definition", required=True, help="docs/ops/scheduled-tasks/<package>.json")
    sc.add_argument("--repo", required=True)
    sc.add_argument("--repo-dir", default=None, help="git work tree whose origin is checked (default: the current directory); must be inside a git work tree")
    sc.add_argument("--origin-url", default=None, help="optional assertion: must equal the real `git remote get-url origin` of the current directory, which the check reads itself")
    tc = sub.add_parser("trust-check", help="Trust Model: read gate for the clone (PASS_CANONICAL or PASS_UNATTESTED, exit 0; otherwise exit 2). PASS_CANONICAL needs --pinned-commit and a passed code integrity check. The write gate printed here is always BLOCKED")
    tc.add_argument("--definition", required=True, help="docs/ops/scheduled-tasks/<package>.json")
    tc.add_argument("--repo", required=True)
    tc.add_argument("--repo-dir", default=None, help="git work tree to check (default: the current directory)")
    tc.add_argument("--profile", default=None, help="human-approved gateway isolation profile (adp-gateway-profile/v1) outside the clone; without it only GitHub origins pass")
    tc.add_argument("--repo-id-pin", type=int, default=None, help="pinned numeric repository ID for the canonical path (the gateway path takes it from the profile)")
    tc.add_argument("--pinned-commit", default=None, help="40 hex commit the clone HEAD must equal; required for PASS_CANONICAL (without it: FAIL_CODE_INTEGRITY_MISMATCH, reason PIN_UNSET). The gateway path takes it from the profile")
    tc.add_argument("--profile-sha256", default=None, help="sha256 (64 hex) of the profile file that a human supplied; on the gateway path the trust check fails when the file differs. The gateway path also fails when --pinned-commit or --repo-id-pin differ from the profile")
    tc.add_argument("--delivery-mode", default="DRY_RUN", help="DRY_RUN (default) or EXECUTE; EXECUTE never passes on the gateway path")
    tc.add_argument("--runtime", action="store_true", help="Runtime Gate for the Scheduled Task: the clone HEAD must equal the REST main tip of the tracker repository (numeric repository ID checked, not shallow, git fsck, clean tree). No profile, no pinned SHA; exit 0 passed, 2 blocked. Read only")
    tc.add_argument("--out", default=None, help="write the trust record as JSON to this path")
    ci = sub.add_parser("ci-status", help="CI result of ONE commit SHA through GET only: --sha, or --pr (its current head SHA). Prints CI_PASSED (exit 0), CI_FAILED (1), CI_NOT_RUN, CI_PENDING or CI_TIMEOUT (3: keep the Draft PR and stop); exit 2 when the API cannot be read")
    ci.add_argument("--repo", default="nobu-13/agentic-dev-pulse")
    cg = ci.add_mutually_exclusive_group(required=True)
    cg.add_argument("--sha", help="40 hex commit (for the main run: TARGET_SHA)")
    cg.add_argument("--pr", type=int, help="pull request number: the head SHA is read at this moment")
    ci.add_argument("--wait", type=int, default=0, help="seconds to wait for checks to finish (default 0: one look)")
    ci.add_argument("--interval", type=int, default=30)
    tv = sub.add_parser("trust-provenance-verify", help="Trust Provenance: offline verification of a trust-provenance.json against its artifacts (exit 0 consistent, 2 otherwise)")
    tv.add_argument("--manifest", required=True)
    tv.add_argument("--artifact-root", required=True)
    tv.add_argument("--pinned-commit", required=True)
    tv.add_argument("--repo-id-pin", type=int, required=True)
    tv.add_argument("--profile", default=None, help="optional profile file whose sha256 must equal profile_sha256")
    hp = sub.add_parser("handoff-pack", help="Human Review Package: write ONE deterministic archive of a verified dual run for the human Mac (reads local files only; exit 0 ok, 2 refused)")
    hp.add_argument("--run-dir", required=True, help="the dual run --out directory (dual-ingest/analyze-ingest output)")
    hp.add_argument("--plan", required=True)
    hp.add_argument("--decision", default=None)
    hp.add_argument("--trust-record", required=True, help="JSON written by `trust-check --out`")
    hp.add_argument("--package", required=True)
    hp.add_argument("--target-commit", required=True, help="40 hex executed commit")
    hp.add_argument("--repo-id-pin", type=int, required=True)
    hp.add_argument("--manifest-dir", default=None)
    hp.add_argument("--state-dir", default=None)
    hp.add_argument("--profile", default=None, help="gateway profile file; its sha256 goes into profile_sha256")
    hp.add_argument("--profile-sha256", default=None, help="expected sha256 (64 hex) of the profile file; refused when it differs from the file or from the sha256 in the trust record")
    hp.add_argument("--partial", action="store_true", help="the run dir may cover only some ids of the decision (for example one RESUME directory); without it the archive ids must equal analyze_or_resume of --decision")
    hp.add_argument("--repo-dir", default=None, help="clone whose HEAD is read before and after and whose data/site-data/index.json is the main index (default: cwd)")
    hp.add_argument("--out", required=True, help="new archive path; refused if it exists or lies inside the clone work tree")
    hv = sub.add_parser("handoff-verify", help="Human Mac: safe deterministic verification of a handoff archive (exit 0 consistent, 1 rejected, 2 cannot start). Not a publication approval, not a Write Gate pass")
    hv.add_argument("--archive", required=True)
    hv.add_argument("--expect-repo-id", type=int, required=True)
    hv.add_argument("--expect-commit", required=True)
    hv.add_argument("--expect-run-id", default=None)
    hv.add_argument("--expect-update-id", action="append", default=None, help="the update id(s) the archive must hold, exactly (set equality): repeat the flag or give a comma list; a multi-update archive needs all of its ids")
    hv.add_argument("--expect-package", default=None)
    hv.add_argument("--expect-profile-sha256", default=None, help="64 hex sha256 of the gateway profile the human approved; rejected when the archive records another value")
    hv.add_argument("--out-dir", default=None, help="new directory for the verified files; written only when verification passes")
    hv.add_argument("--report", default=None, help="new file for the verification report (separate from the original provenance)")
    hv.add_argument("--max-entries", type=int, default=None)
    hv.add_argument("--max-file-bytes", type=int, default=None)
    hv.add_argument("--max-total-bytes", type=int, default=None)
    hr = sub.add_parser("handoff-refetch", help="Human Mac: independent refetch of the primary sources named by a verified handoff (GET only). Exit 0 INDEPENDENTLY_MATCHED, 1 HUMAN_DECISION_REQUIRED or NOT_VERIFIED, 2 cannot start. Not an approval, not a Write Gate pass")
    hr.add_argument("--verified-dir", required=True, help="handoff-verify --out-dir")
    hr.add_argument("--handoff-report", required=True, help="handoff-verify --report (must say HANDOFF_CONSISTENT for the same archive)")
    hr.add_argument("--package", required=True)
    hr.add_argument("--environment-label", default=None, help="operator declared label of this machine; recorded as REPORTED, never trusted")
    hr.add_argument("--report", required=True, help="new file for the independent verification report (separate from the original provenance)")
    hr.add_argument("--files-dir", default=None, help="test seam: read files from <DIR>/<commit>/<path> and API lists from <DIR>/api/ instead of GitHub")
    dc = sub.add_parser("delivery-check", help="Human Mac: READ-ONLY check of your own clone before you commit and open the PR yourself (candidate B). Exit 0 DELIVERY_READY_FOR_HUMAN, 1 BLOCKED_*, 2 cannot start (also a missing or unknown --update-id). Writes nothing to the clone, never changes the Write Gate")
    dc.add_argument("--verified-dir", required=True)
    dc.add_argument("--handoff-report", required=True)
    dc.add_argument("--refetch-report", required=True)
    dc.add_argument("--repo-dir", required=True, help="your own clone of the tracker repository")
    dc.add_argument("--definition", required=True, help="docs/ops/scheduled-tasks/<package>.json")
    dc.add_argument("--mode", required=True, choices=HD.MODES)
    dc.add_argument("--update-id", default=None, help="one PR per update; required when the archive holds several")
    dc.add_argument("--base", default="origin/main", help="the fetched base: pass the 40-hex commit of origin/main (git rev-parse origin/main after git fetch origin main); printed as base= in the output")
    dc.add_argument("--out-dir", default=None, help="new directory (outside any git work tree) for pr-body.md and delivery-plan.json")
    kr = sub.add_parser("kiro-run", help="explicit Kiro path (package kiro only; default DRY_RUN, EXECUTE is refused while a Kiro source is disabled): plan.json to Decision, Permission Gate, analysis input, run-targets-verify and a dry-run delivery plan. With a source enabled it sends metered GitHub GET requests through the hardened transport and writes the local Kiro run state; no model call, no remote write")
    _kiro_args(kr)
    rd = sub.add_parser("run-state-decide", help="Scheduled Task: compare plan.json with the committed run state; decides skip, deliver-only, resume or analyze (no AI when nothing needs it)")
    rd.add_argument("--plan", required=True, help="plan.json of `plan` or `analyze-prepare`")
    rd.add_argument("--state-root", default=RUNS.DEFAULT_STATE_ROOT)
    rd.add_argument("--bundle-dir", default=None, help="the --out directory of analyze-prepare: stored manifest hashes are compared with the bundles built now")
    rd.add_argument("--open-pr-branch", action="append", default=None, help="open PR branch name (repeatable, read only)")
    rd.add_argument("--scheduled-definition", default=None, metavar="PATH",
                    help="Scheduled Task run: the plan must carry exactly the session.session_cap of this definition (source SCHEDULED_SESSION_CAP, explicit this_run list), "
                    "and no more than that many items may need AI (cumulative, resumed items included); otherwise exit 2")
    rd.add_argument("--out", default=None, help="write run-decision.json here")
    rp = sub.add_parser("run-state-persist", help="Scheduled Task: copy the manifest, outputs, record and gate result of one update into the committed run state (never overwrites different bytes)")
    rp.add_argument("--package", required=True)
    rp.add_argument("--update-id", required=True)
    rp.add_argument("--plan", required=True, help="plan.json: the candidate content hash of the update names the state directory")
    rp.add_argument("--out", required=True, help="the dual run --out directory")
    rp.add_argument("--manifest-dir", default=None, help="directory of <update_id>.input-manifest.json")
    rp.add_argument("--state-root", default=RUNS.DEFAULT_STATE_ROOT)
    rr = sub.add_parser("run-state-restore", help="Scheduled Task resume: rebuild the dual run directory from the committed state (bundle from manifest-rebuild first); registers the stored outputs, calls no model")
    for x in (rr,):
        x.add_argument("--package", required=True)
        x.add_argument("--update-id", required=True)
        x.add_argument("--plan", required=True)
        x.add_argument("--out", required=True, help="the dual run --out directory holding analysis-input/<update_id>.json from manifest-rebuild")
        x.add_argument("--state-root", default=RUNS.DEFAULT_STATE_ROOT)
    rv = sub.add_parser("run-state-verify", help="Scheduled Task: offline check of every persisted run state under --state-root")
    rv.add_argument("--state-root", default=RUNS.DEFAULT_STATE_ROOT)
    rv.add_argument("--package", default=None)
    sc_ = sub.add_parser("scheduled-compose", help="Scheduled Task: the effective prompts and arguments of a package = the common run-prompt.md plus docs/ops/scheduled-task-parameters/<package>.json (state root, source-acquisition request limit, prompt additions). Read only; registers nothing; a package without parameters gets the common prompts unchanged")
    sc_.add_argument("--package", required=True)
    sc_.add_argument("--work", required=True, help="absolute <WORK> directory of the run")
    sc_.add_argument("--state-root", default=None, help="checked against the parameter state root (a mismatch is refused)")
    sc_.add_argument("--request-budget", type=int, default=None, help="checked against the parameter source-acquisition limit (a mismatch is refused)")
    sc_.add_argument("--out", default=None, help="new directory outside the repository for composed.json, agent-prompt.md and integration-prompt.md")
    sd_ = sub.add_parser("scheduled-daily-plan", help="Unified daily Scheduled Task: the packages found in packages/*/package.json with their sub-definition, session cap, state root, request budget and composed commands. Read only; registers nothing; one package that cannot be built is reported with its problem code and does not hide the others")
    sd_.add_argument("--work", required=True, help="absolute <WORK> directory of the run")
    a = ap.parse_args(argv)
    if a.cmd == "scheduled-daily-plan":
        if not os.path.isabs(a.work):
            print("scheduled-daily-plan refused: --work must be an absolute path", file=sys.stderr)
            return 2
        print(json.dumps(SP.daily_plan(a.work), indent=2, sort_keys=True))
        return 0
    if a.cmd == "scheduled-compose":
        try:
            res = SP.compose(a.package, a.work, state_root=a.state_root, request_budget=a.request_budget)
            if a.out:
                SP.write(res, a.out)
        except (SP.ParamsError, OSError, ValueError) as e:
            print("scheduled-compose refused: %s" % str(e)[:300], file=sys.stderr)
            return 2
        print(json.dumps({k: v for k, v in res.items() if k not in ("agent_prompt", "integration_prompt")}, indent=2, sort_keys=True))
        return 0
    if a.cmd == "kiro-run" and a.max_input_chars is not None and not a.manual_run:
        print("--max-input-chars needs --manual-run: a scheduled run keeps the daily input budget", file=sys.stderr)
        return 2
    if a.cmd in ("plan", "analyze-prepare", "kiro-run") and getattr(a, "package", "kiro") == "kiro":
        rc = _enforce_params(a)
        if rc:
            return rc
    if a.cmd in ("run-state-decide", "run-state-persist", "run-state-restore", "run-state-verify"):
        return _run_state(a)
    if a.cmd == "run-targets-verify":
        return _run_targets_verify(a)
    if a.cmd == "kiro-run":
        if a.max_input_chars is not None and not 1000 <= a.max_input_chars <= AG.MAX_INPUT_CHARS_CEILING:
            print("--max-input-chars must be between 1000 and %d" % AG.MAX_INPUT_CHARS_CEILING, file=sys.stderr)
            return 2
        from . import kiro_cli  # lazy: the only place the default CLI loads Kiro code (explicit subcommand)
        return kiro_cli.run(a, _run_targets_verify, use_gh=True, gh_max_launches=getattr(a, "launch_cap", None))  # GitHub REST sources of Kiro go through the existing gh path
    if a.cmd == "scheduled-check":
        try:
            probs = SC.verify_actual_origin_file(a.definition, a.repo, a.origin_url, a.repo_dir)
        except (OSError, ValueError) as e:
            probs = ["definition unreadable: %s" % str(e)[:80]]
        try:
            from . import generator_contracts as GC
            GC.require_current_prompt_contract()
        except GC.ContractError as e:
            probs.append("prompt contract: %s" % e)
        for p in probs:
            print("scheduled-check %s: %s" % (SC.FAILURE_CODE, p), file=sys.stderr)
        print("scheduled-check %s" % ("FAILED (%d problem(s))" % len(probs) if probs else "PASSED"))
        return 2 if probs else 0
    if a.cmd == "trust-check":
        return _trust_check(a)
    if a.cmd == "ci-status":
        return _ci_status(a)
    if a.cmd == "trust-provenance-verify":
        return _trust_provenance_verify(a)
    if a.cmd == "handoff-pack":
        return _handoff_pack(a)
    if a.cmd == "handoff-verify":
        return _handoff_verify(a)
    if a.cmd == "handoff-refetch":
        return _handoff_refetch(a)
    if a.cmd == "delivery-check":
        return _delivery_check(a)
    if a.cmd == "verify-refs":
        return _verify_refs(a)
    if a.cmd == "analysis-size":
        return _analysis_size(a)
    if a.cmd in ("agent-check", "coverage-report", "dual-workspace", "dual-collect"):
        return _workspace_cmds(a)
    if a.cmd == "approval-check":
        from . import approval_check as AC
        src = AC.live_comment_source(a.repo, os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")) if a.live else None
        errs = AC.check(str(PC.CANONICAL_DATA_DIR), a.registry or AC.REGISTRY, comment_source=src)
        for code, detail in errs:
            print("approval-check REJECTED %s: %s" % (code, detail), file=sys.stderr)
        print("approval-check %s (%s)" % ("FAILED (%d problem(s))" % len(errs) if errs else "PASSED", "live comments" if a.live else "committed comment evidence"))
        return 1 if errs else 0
    if a.cmd == "publish-check":
        # The test seam needs both the flag and an environment variable, so a stray flag alone cannot disable the rule.
        allow = a.allow_any_dir_for_tests and os.environ.get("ADP_TEST_ALLOW_ANY_DIR") == "1"
        prev = None
        if a.previous_index:
            try:
                prev = read_json(a.previous_index)
            except (OSError, ValueError) as e:
                print("publish-check REJECTED PREVIOUS_INDEX_UNREADABLE: %s" % str(e)[:80], file=sys.stderr)
                return 1
        snap = None
        if a.inventory_snapshot:
            try:
                snap = read_json(a.inventory_snapshot)
            except (OSError, ValueError) as e:
                print("publish-check REJECTED SNAPSHOT_UNREADABLE: %s" % str(e)[:80], file=sys.stderr)
                return 1
        errs = PC.check_published(a.dir, allow_any_dir=allow, previous_index=prev, inventory_snapshot=snap, merge_context=a.merge_context)
        if a.base_ref:
            errs = errs + PC.check_updates(a.dir, a.base_ref)
        for code, detail in errs:
            print("publish-check REJECTED %s: %s" % (code, detail), file=sys.stderr)
        if a.merge_context == "pr" and not errs:
            for uid in PC.pending_merge_ids(a.dir):
                print("publish-check PENDING_MERGE %s: valid, approved only by the human merge into main" % uid)
        print("publish-check %s" % ("FAILED (%d problem(s))" % len(errs) if errs else "PASSED"))
        return 1 if errs else 0
    now = utc_now()
    if a.cmd in ("manifest-build", "manifest-verify", "manifest-rebuild", "manifest-bind"):
        return _manifest(a, now)
    if a.cmd in ("inventory", "backfill-init", "backfill-run", "backfill-complete", "backfill-skip", "backfill-status"):
        return _backfill(a, now)
    if a.cmd in ("dual-prepare", "dual-register-run", "dual-integration-prepare"):
        return _dual_local(a, now)
    if a.cmd in ("analyze-prepare", "analyze-ingest", "dual-ingest"):
        return _agentic(a, now)
    if a.cmd == "deliver":
        return _deliver(a, now)
    if a.cmd == "plan":
        return _plan(a, now)
    reg = Registry.load(now=now)
    overrides = []
    if a.local_enable:
        reg, overrides = PL.local_enable(read_json(REGISTRY_PATH), a.package, now)
    cfg, gate_cfg = load_package(a.package, reg)
    if a.max_pages < 1:
        ap.error("--max-pages must be at least 1")
    client = A.GhApiClient(include_headers=True)
    remote, target = None, "NONE"
    published, open_prs, orphans, origin = None, None, None, "LOCAL_DATA_DIR"
    if a.repo:
        # The remote main branch is the canonical published state. A read failure stops the run (exit 2).
        try:
            st = RS.load_remote_state(client, a.repo)
        except RS.RemoteStateError as e:
            print("package=%s state=FAILED reason_code=%s (remote published state unreadable, no summary written)" % (
                a.package, e.code), file=sys.stderr)
            return 2
        published, open_prs, orphans = st["published"], st["open_prs"], st["orphan_branches"]
        origin = "REMOTE_MAIN:%s" % a.repo
    if a.repo:
        # enabled=True allows reads; env={} means ADP_ENABLE_REMOTE_WRITES is never seen, so every write is refused.
        remote = D.GhApiRemote(a.repo, A.GhApiClient._run, enabled=True, env={})
        target = "REAL_REMOTE_READ_ONLY:" + a.repo
    if published is None:
        published = _load_published(a)
        if published is None:
            return 2
    adapters = PL.github_adapters(reg, a.package, client, a.mode, a.max_pages, set(published))
    try:
        s = PL.run_package(reg, cfg, gate_cfg, adapters, now, a.out, remote=remote,
                           published=published, overrides=overrides, delivery_target=target, open_prs=open_prs,
                           orphan_branches=orphans, refresh_mode=a.mode, max_pages=a.max_pages, published_origin=origin)
    except D.DeliveryError as e:
        # Fails closed: no run-summary.json is written, so the non-zero exit is the failure signal.
        print("package=%s state=FAILED reason_code=%s (remote read failed, no summary written)" % (a.package, e.code),
              file=sys.stderr)
        return 2
    print("package=%s state=%s outcome=%s gate=%s delivery=%s records=%d" % (
        s["package"], s["package_state"], s["outcome"], s["gate_verdict"], s["delivery"], len(s["records"])))
    return 0


def _load_published(a):
    """Local published state, or None after printing the identity stop code (clean exit 2 instead of a traceback)."""
    try:
        return PL.load_published(a.data_dir)
    except ID.IdentityError as e:
        print("published state unreadable: reason_code=%s (%s)" % (e.code, e), file=sys.stderr)
        return None


def _is_manual_kiro(a):
    """True for a manual (backfill) run of package kiro: --manual-run, or plan/analyze-prepare without --scheduled-definition. Scheduled runs use the daily values."""
    return getattr(a, "package", None) == "kiro" and (bool(getattr(a, "manual_run", False)) or not getattr(a, "scheduled_definition", None))


def _resolve_session_cap(a, cfg):
    """OPS-003 A: the session cap of this run. With --scheduled-definition it comes from the definition and a conflicting
    --session-cap is refused. Raises ValueError (caller exits 2). None: manual run without an explicit cap (system max)."""
    path = getattr(a, "scheduled_definition", None)
    if path is None:
        return a.session_cap
    try:
        definition = read_json(path)
    except (OSError, ValueError) as e:
        raise ValueError("scheduled definition unreadable (%s)" % type(e).__name__)
    cap = LIM.cap_from_definition(definition, cfg["id"], cfg["max_updates_per_session"])
    if a.session_cap is not None and a.session_cap != cap:
        raise ValueError("--session-cap %s differs from the definition's session_cap %s" % (a.session_cap, cap))
    return cap


def _enforce_params(a):
    """Runtime enforcement of docs/ops/scheduled-task-parameters/kiro.json (exit 2, never a silent pass). Scheduled path: kiro-run (always), plan and analyze-prepare
    with --scheduled-definition, deliver. Plan and analyze-prepare without --scheduled-definition are manual runs (as documented); --manual-run is the explicit
    manual mode of the others. Package aidlc never reaches this function with parameters (no parameter file): its behavior is unchanged."""
    cmd = a.cmd
    if cmd in ("plan", "analyze-prepare") and not getattr(a, "scheduled_definition", None):
        return 0
    state_root = getattr(a, "state_root", None)
    if cmd == "deliver":
        sd = getattr(a, "state_dir", None)
        state_root = os.path.dirname(os.path.abspath(sd)) if sd and os.path.basename(os.path.abspath(sd)) == "runs" else None
    try:
        SP.enforce("kiro", cmd, state_root, getattr(a, "request_budget", None), getattr(a, "composed", None), manual=getattr(a, "manual_run", False))
    except (SP.ParamsError, OSError, ValueError) as e:
        print("%s refused: reason_code=%s %s. Nothing was requested." % (cmd, getattr(e, "code", "PARAMS_INVALID"), str(e)[:300]), file=sys.stderr)
        return 2
    return 0


def _plan(a, now):
    pkg = a.package
    try:
        reg = Registry.load_with_overlay(pkg, getattr(a, "state_root", None), now) if pkg == "kiro" else Registry.load(now=now)  # the in-process Pilot overlay hook (registry.set_pilot_overlay) is for package kiro only
    except ValueError as e:
        print("plan refused: %s" % e, file=sys.stderr)
        return 2
    overrides = []
    if a.local_enable:
        reg, overrides = PL.local_enable(read_json(REGISTRY_PATH), a.package, now)
    cfg, _ = load_package(a.package, reg)
    cfg = run_view(cfg, _is_manual_kiro(a))
    if a.max_pages < 1:
        print("--max-pages must be at least 1", file=sys.stderr)
        return 2
    try:
        session_cap = _resolve_session_cap(a, cfg)
        LIM.effective_session_cap(cfg["max_updates_per_session"], session_cap)
    except ValueError as e:
        print("--session-cap: %s" % e, file=sys.stderr)
        return 2
    finish = None
    if pkg == "kiro":  # the same lazy hook form as kiro-run: Kiro requests go through the hardened transport, never `gh`
        from . import kiro_cli
        try:
            client, finish = kiro_cli.plan_client(a, reg, now, use_gh=True, gh_max_launches=getattr(a, "launch_cap", None))
        except kiro_cli.NS.RunStopped as e:  # a saved 403/429 stop: nothing is requested until a human acknowledges it
            print("plan refused: %s (resume_at_epoch=%s via %s). Nothing was requested." % (e, e.resume.get("resume_at_epoch"), e.resume.get("source")), file=sys.stderr)
            return 1
        except (kiro_cli.KRS.KiroRunStateError, kiro_cli.NT.NetError, ValueError, OSError) as e:
            print("plan refused: %s" % e, file=sys.stderr)
            return 2
        gh = A.GhApiClient(include_headers=True) if a.repo else None  # own-repo state endpoints are not registry sources
        if gh is not None:
            gh = client.count_state_client(gh)  # counted as state_check requests, apart from the source acquisition requests
    else:
        client = gh = A.GhApiClient(include_headers=True)
    try:
        rc = _plan_collect(a, now, reg, cfg, overrides, session_cap, client, gh)
    finally:
        saved = True
        if finish is not None:
            try:
                finish()
            except Exception as e:  # noqa: BLE001 - reported below, the original exception (if any) is kept
                saved = False
                print("plan: request state not saved: %s" % e, file=sys.stderr)
    return rc if saved else 2


def _plan_collect(a, now, reg, cfg, overrides, session_cap, client, gh):
    published, open_prs, orphans, origin = None, None, None, "LOCAL_DATA_DIR"
    if a.repo:
        try:
            st = RS.load_remote_state(gh, a.repo)
        except RS.RemoteStateError as e:
            print("package=%s state=FAILED reason_code=%s (remote published state unreadable)" % (a.package, e.code), file=sys.stderr)
            return 2
        published, open_prs, orphans = st["published"], st["open_prs"], st["orphan_branches"]
        origin = "REMOTE_MAIN:%s" % a.repo
    if published is None:
        published = _load_published(a)
        if published is None:
            return 2
    pkg = a.package
    if pkg == "kiro":  # WP9: the GitHub adapters plus the kiro.dev Markdown index and feed adapter (lazy hook, as for the other Kiro code)
        from . import kiro_cli
        adapters = kiro_cli._adapters(reg, client, cfg.get("initial_tag_pages") or 1)
    else:
        adapters = PL.github_adapters(reg, a.package, client, "initial", a.max_pages, set(published), tag_pages=cfg.get("initial_tag_pages"))
    s = PL.plan_only(reg, cfg, adapters, now, a.out, published=published, open_prs=open_prs, orphan_branches=orphans,
                     overrides=overrides, published_origin=origin, session_cap=session_cap)
    print("package=%s state=%s outcome=%s to_process=%d" % (s["package"], s["package_state"], s["outcome"], len(s["to_process"])))
    return 0


def _ci_status(a):
    from . import ci_status as CI
    try:
        sha = a.sha if a.sha else CI.pr_head_sha(TR.default_api, a.repo, a.pr)
        res = CI.check_sha(TR.default_api, a.repo, sha, wait_s=a.wait, interval_s=a.interval)
    except CI.CiError as e:
        print("ci_status=UNREADABLE reason_code=%s" % e.code)
        return 2
    print("ci_status=%s sha=%s requests=%d %s" % (res["state"], res["sha"], res["requests"],
                                                  " ".join("%s=%s" % kv for kv in sorted(res["checks"].items()))))
    return {"CI_PASSED": 0, "CI_FAILED": 1}.get(res["state"], 3)


def _runtime_check(a):
    try:
        definition = read_json(a.definition)
    except (OSError, ValueError):
        definition = None
    rec = TR.evaluate_runtime_gate(definition, a.repo, a.repo_dir)
    print("runtime_gate=%s head=%s remote_main_tip=%s reasons=%s" % (
        rec["verdict"], rec["head"], rec["remote_main_tip"], ",".join(rec["reasons"]) or "-"))
    print(TR.DELIVERY_NOTE)
    if a.out:
        write_json(a.out, rec)
    return 0 if rec["verdict"] == TR.RUNTIME_PASS else 2


def _trust_check(a):
    if a.runtime:
        return _runtime_check(a)
    try:
        definition = read_json(a.definition)
    except (OSError, ValueError):
        print("trust_state=UNKNOWN_GATEWAY verdict=FAIL_UNKNOWN_GATEWAY reason=DEFINITION_UNREADABLE")
        print("write_gate=BLOCKED")
        return 2
    rec = TR.evaluate_read_gate(definition, a.repo, a.repo_dir, pinned_commit=a.pinned_commit, repo_id_pin=a.repo_id_pin,
                                profile_path=a.profile, delivery_mode=a.delivery_mode,
                                profile_sha256=a.profile_sha256)
    print("trust_state=%s id_state=%s verdict=%s reasons=%s" % (
        rec["trust_state"], rec.get("id_state"), rec["verdict"], ",".join(rec["reasons"]) or "-"))
    print("api_endpoint=NOT_VERIFIABLE (the gh API real connection target cannot be confirmed)")
    print("write_gate=%s" % rec["write_gate"])
    if a.out:
        write_json(a.out, rec)
    return 0 if rec["verdict"] in TR.READ_PASS else 2


def _handoff_pack(a):
    repo_dir = a.repo_dir or os.getcwd()
    to_stdout = a.out == "-"
    log = sys.stderr if to_stdout else sys.stdout

    def head():
        code, out = TR.default_run(["git", "rev-parse", "HEAD"], repo_dir)
        return out.strip().lower() if code == 0 else None
    try:
        root = TR._git_work_tree_root(repo_dir)
        if root is None or (not to_stdout and (TR._is_inside(a.out, root) or os.path.lexists(a.out))):
            raise HO.HandoffError("OUT_NOT_ALLOWED")
        before = head()
        if before != a.target_commit.lower():
            raise HO.HandoffError("HEAD_NOT_TARGET_COMMIT")
        ip = os.path.join(repo_dir, "data", "site-data", "index.json")
        main_index = read_json(ip) if os.path.isfile(ip) else None
        psha = pid = None
        if a.profile_sha256 is not None and not TR.SHA256_RE.match(str(a.profile_sha256).lower()):
            raise HO.HandoffError("PROFILE_SHA256_MISMATCH")
        if a.profile:
            with open(a.profile, "rb") as f:
                psha = sha256_bytes(f.read())
            pid = (read_json(a.trust_record) or {}).get("profile_id")
        # head_after is read again after every input file was read by build_handoff
        files, man, _prov = HO.build_handoff(a.run_dir, a.plan, a.trust_record, a.package, a.target_commit, a.repo_id_pin, iso(utc_now()),
                                             decision_path=a.decision, manifest_dir=a.manifest_dir, state_dir=a.state_dir, main_index=main_index,
                                             head_after=before, profile_sha256=psha, profile_id=pid,
                                             expected_profile_sha256=a.profile_sha256, partial=a.partial)
        if head() != before:
            raise HO.HandoffError("HEAD_CHANGED")
        data = HO.write_archive(files)
        if to_stdout:
            sys.stdout.buffer.write(data)  # for `| gpg --encrypt`: no plaintext archive on disk; every message goes to stderr
            sys.stdout.buffer.flush()
        else:
            HO.write_new_file(a.out, data)
    except HO.HandoffError as e:
        print("handoff-pack REFUSED %s" % e.code, file=log)
        return 2
    except (OSError, ValueError, KeyError, TypeError) as e:
        print("handoff-pack REFUSED INPUT_UNREADABLE (%s)" % type(e).__name__, file=log)
        return 2
    print("handoff-pack OK archive_sha256=%s files=%d updates=%d delivery_files=%d" % (
        sha256_bytes(data), len(files), len(man["updates"]), len(man["delivery"])), file=log)
    print("note=the archive is private audit material; it is not a publication approval", file=log)
    return 0


def _handoff_verify(a):
    if not TR.SHA_RE.match(a.expect_commit.lower()):
        print("handoff-verify cannot start: --expect-commit must be 40 hex")
        return 2
    if a.report and (os.path.lexists(a.report) or is_inside_git_repo(os.path.abspath(a.report))):
        print("handoff-verify cannot start: --report must be a new file outside any git work tree")
        return 2
    lim = HO.make_limits(a.max_entries, a.max_file_bytes, a.max_total_bytes)
    expect_ids = None
    if a.expect_update_id is not None:
        expect_ids = [x.strip() for v in a.expect_update_id for x in v.split(",")]
        if not all(expect_ids):
            print("handoff-verify cannot start: --expect-update-id has an empty id")
            return 2
    rep = HO.verify_handoff(a.archive, a.expect_repo_id, a.expect_commit, a.expect_run_id, expect_ids, a.expect_package,
                            a.out_dir, lim, expect_profile_sha256=a.expect_profile_sha256)
    if a.report:
        try:
            HO.write_new_file(a.report, (json.dumps(rep, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8"))
        except OSError:
            print("handoff-verify cannot write the report")
            return 2
    if rep["problems"]:
        print("handoff-verify %s problems=%s" % (rep["verdict"], ",".join(rep["problems"])))
    else:
        print("handoff-verify %s" % rep["verdict"])
    print("write_gate=BLOCKED publication_approval=NONE")
    print("note=" + rep["note"])
    return 1 if rep["problems"] else 0


def _read_report(path):
    try:
        d = read_json(path)
        return d if isinstance(d, dict) else None
    except (OSError, ValueError):
        return None


def _new_report_path_ok(path):
    return not (os.path.lexists(path) or is_inside_git_repo(os.path.abspath(path)))


def _handoff_refetch(a):
    """Exit 0: INDEPENDENTLY_MATCHED. Exit 1: HUMAN_DECISION_REQUIRED or NOT_VERIFIED. Exit 2: cannot start. GET only; nothing is written
    except the new --report file."""
    pkg = a.package
    if pkg == "kiro" and not a.files_dir:  # an offline --files-dir needs no request; live reads would bypass the transport
        return _use_the_metered_command("handoff-refetch")
    if not _new_report_path_ok(a.report):
        print("handoff-refetch cannot start: --report must be a new file outside any git work tree")
        return 2
    env = HR.environment_problems()
    if env:
        print("handoff-refetch REFUSED ENVIRONMENT_NOT_CANONICAL (%s); this is a heuristic check, not proof of a trusted environment" % ",".join(env))
        return 2
    try:
        _files, man, probs = HR.load_verified(a.verified_dir)
    except HR.RefetchError as e:
        print("handoff-refetch cannot start: %s" % e.code)
        return 2
    rep_in = _read_report(a.handoff_report)
    if probs or not HR.report_bound_to(rep_in, man["manifest_sha256"]) or rep_in.get("verdict") != HO.VERDICT_CONSISTENT or rep_in.get("problems"):
        print("handoff-refetch cannot start: HANDOFF_NOT_VERIFIED")
        return 2
    if man["package"] != a.package:
        print("handoff-refetch cannot start: PACKAGE_MISMATCH")
        return 2
    now = utc_now()
    reg = Registry.load(now=now)
    cfg, gate_cfg = load_package(a.package, reg)
    client = HR.files_dir_client(a.files_dir) if a.files_dir else A.GhApiClient(include_headers=True)
    try:
        rep = HR.independent_refetch(a.verified_dir, client, reg, cfg, gate_cfg, now, a.environment_label)
        HO.write_new_file(a.report, (json.dumps(rep, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8"))
    except HR.RefetchError as e:
        print("handoff-refetch cannot start: %s" % e.code)
        return 2
    except OSError:
        print("handoff-refetch cannot write the report")
        return 2
    for u in rep["updates"]:
        for name, c in u["checks"].items():
            print("handoff-refetch %s %s %s%s" % (u["update_id"], name, c["status"], " " + c["code"] if c["code"] else ""))
    print("handoff-refetch %s counts=%s" % (rep["overall"], json.dumps(rep["counts"], sort_keys=True)))
    print("write_gate=BLOCKED (unchanged) api_endpoint=%s" % rep["api_endpoint"])
    print("note=" + rep["note"])
    return 0 if rep["overall"] == HR.OVERALL_MATCHED else 1


def _delivery_check(a):
    """Read-only on --repo-dir. Exit 0: DELIVERY_READY_FOR_HUMAN. Exit 1: BLOCKED_*. Exit 2: cannot start. Nothing here runs a git write,
    a push or a PR command; the commands are printed as text for the human."""
    if a.out_dir and (os.path.lexists(a.out_dir) or is_inside_git_repo(os.path.abspath(a.out_dir))):
        print("delivery-check cannot start: --out-dir must be a new directory outside any git work tree")
        return 2
    if a.mode == "plan" and not a.out_dir:
        print("delivery-check cannot start: --mode plan needs --out-dir (pr-body.md and delivery-plan.json)")
        return 2
    if HD.base_ref_problem(a.base):
        print("delivery-check cannot start: BASE_REF_INVALID (--base must be a plain ref name or a 40-hex commit)")
        return 2
    hrep, rrep = _read_report(a.handoff_report), _read_report(a.refetch_report)
    if hrep is None or rrep is None:
        print("delivery-check cannot start: a report is unreadable")
        return 2
    try:
        res = HD.delivery_check(a.verified_dir, hrep, rrep, a.repo_dir, a.definition, a.mode, a.update_id, a.base)
    except HR.RefetchError as e:
        print("delivery-check cannot start: %s" % e.code)
        return 2
    print("delivery-check %s" % res["verdict"])
    for code, detail in res["problems"]:
        print("problem %s: %s" % (code, detail))
    print("write_gate=%s human_gate=%s" % (res["write_gate"], res["human_gate"]))
    if a.mode != "plan":
        print("base=%s base_sha=%s%s" % (a.base, res["base_sha"], " commit=%s" % res["head_sha"] if a.mode == "post-commit" and not res["problems"] else ""))
    print("note=" + res["note"])
    if res["verdict"] == "BLOCKED_UPDATE_ID_REQUIRED":
        return 2  # one PR per update: without a valid --update-id there is no delivery set to check
    plan = res["plan"]
    if plan and a.out_dir:
        try:
            body = os.path.join(os.path.abspath(a.out_dir), "pr-body.md")
            HO.write_new_file(body, HD.pr_body_text(plan).encode("utf-8"), 0o600)
            q = shlex.quote
            opts = " ".join("%s %s" % (k, q(os.path.abspath(v))) for k, v in (
                ("--verified-dir", a.verified_dir), ("--handoff-report", a.handoff_report), ("--refetch-report", a.refetch_report),
                ("--repo-dir", a.repo_dir), ("--definition", a.definition))) + " --update-id " + q(plan["update_id"])
            doc = HD.plan_document(plan, a.verified_dir, a.repo_dir, body, opts)
            HO.write_new_file(os.path.join(os.path.abspath(a.out_dir), "delivery-plan.json"),
                              (json.dumps(doc, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8"), 0o600)
        except OSError:
            print("delivery-check cannot write the out dir")
            return 2
        print("branch=%s files=%d" % (plan["branch"], len(plan["files"])))
        if a.mode == "plan":
            print("files: " + " ".join(f["path"] for f in plan["files"]))
            for c in doc["commands"]:
                print("  " + c)
        print("pr-body.md and delivery-plan.json written to the out dir. The commands in delivery-plan.json are text for you to run yourself.")
    return 0 if not res["problems"] else 1


def _trust_provenance_verify(a):
    try:
        manifest = read_json(a.manifest)
        psha = None
        if a.profile:
            with open(a.profile, "rb") as f:
                psha = sha256_bytes(f.read())
    except (OSError, ValueError):
        print("trust-provenance-verify FAILED problems=MANIFEST_UNREADABLE")
        return 2
    probs = TR.verify_provenance_manifest(manifest, a.artifact_root, a.pinned_commit, a.repo_id_pin, psha)
    print("trust-provenance-verify %s" % ("FAILED problems=" + ",".join(probs) if probs else "PASSED"))
    print("note=self-consistency only: id_state, repo_numeric_id and manifest_sha256 are values inside the manifest "
          "and are not independent proof of authenticity or of who the communication partner was")
    return 2 if probs else 0


def _write_authorization(a):
    """Write Gate verdict for a real --execute. The actual origin (fetch and every push URL) must be the tracker
    repository, read from the definition in the repository root (fail closed when unreadable). The gh API real
    connection target cannot be confirmed, and the trusted-human, approval reference, target commit, file list, quality
    gate and human gate conditions are not supplied here, so the verdict is always BLOCKED today (never
    WRITE_CONDITIONS_MET, and not NOT_VERIFIABLE either: that needs every other condition to hold)."""
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    try:
        definition = read_json(os.path.join(root, "docs", "ops", "scheduled-tasks", "%s.json" % a.package))
        problems = SC.verify_actual_origin(definition, a.repo, None, None)
    except (OSError, ValueError):
        return "BLOCKED"
    if problems:
        return "BLOCKED"
    record = {"trust_state": "CANONICAL_GITHUB", "verdict": "PASS_CANONICAL"}
    conditions = {"canonical_fetch_url": True, "canonical_push_urls": True, "delivery_mode": "EXECUTE",
                  "writes_env": os.environ.get(D.WRITE_ENV), "execute_flag": True,
                  "api_endpoint_verification": TR.real_api_endpoint_verification()}
    return TR.evaluate_write_gate(record, conditions)


def _delivery_gate(a):
    """Delivery Gate verdict for a real --execute (Draft PR creation only). The old Write Gate (_write_authorization) stays
    for the recovery path and is always BLOCKED; the normal scheduled path uses TR.evaluate_delivery_gate."""
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    try:
        definition = read_json(os.path.join(root, "docs", "ops", "scheduled-tasks", "%s.json" % a.package))
    except (OSError, ValueError):
        definition = None
    return TR.evaluate_delivery_gate(definition, a.repo, root, bool(a.execute), os.environ.get(D.WRITE_ENV), bool(a.expect_dual))


def _deliver(a, now):
    """Exit 0: dry run ok, delivered, or pending (nothing to create). Exit 1: a record or the delivery failed or was refused.
    Exit 2: could not start (remote state unreadable, writes not enabled, unreadable input)."""
    reg = Registry.load(now=now)
    pkg = a.package
    qgate = None
    if (getattr(a, "batch", False) or getattr(a, "update_id", None)) and pkg != "kiro":
        print("package=%s delivery=REFUSED reason_code=BATCH_ONLY_FOR_KIRO (--batch and --update-id are Kiro Historical Backfill options; nothing was written)" % pkg, file=sys.stderr)
        return 2
    if getattr(a, "also_out", None) and (not getattr(a, "batch", False) or pkg != "kiro"):
        print("package=%s delivery=REFUSED reason_code=ALSO_OUT_NEEDS_BATCH (--also-out adds run directories to a kiro --batch delivery; nothing was written)" % pkg, file=sys.stderr)
        return 2
    if getattr(a, "update_id", None) and not getattr(a, "batch", False):
        print("package=%s delivery=REFUSED reason_code=UPDATE_ID_NEEDS_BATCH (--update-id selects the members of a --batch delivery; nothing was written)" % pkg, file=sys.stderr)
        return 2
    if pkg == "kiro":  # the same lazy hook form as run-targets-verify
        from . import kiro_cli  # lazy: the Kiro Draft PR contract (PUBLISH permission, plan binding) applies to this command too
        qgate = kiro_cli.quality_gate
        try:
            why = kiro_cli.deliver_guard(a, reg, now)
        except (OSError, ValueError) as e:
            why = ["KIRO_GUARD_ERROR:%s" % type(e).__name__]
        if why:
            print("package=kiro delivery=REFUSED reason_code=KIRO_DELIVERY_CONTRACT (%s; nothing was written)" % ",".join(why), file=sys.stderr)
            return 2
        a.cmd = "deliver"
        rc = _enforce_params(a)  # after the delivery contract: a run that passes it must still carry the composed product parameters
        if rc:
            return rc
    if a.local_enable:
        reg, _ = PL.local_enable(read_json(REGISTRY_PATH), a.package, now)
    cfg, gate_cfg = load_package(a.package, reg)
    if a.execute and os.environ.get(D.WRITE_ENV) != "1":
        print("package=%s delivery=REFUSED reason_code=REMOTE_WRITES_NOT_ENABLED (--execute needs %s=1; nothing was written)" % (
            a.package, D.WRITE_ENV), file=sys.stderr)
        return 2
    write_auth = None
    if a.execute:
        gate = _delivery_gate(a)
        if gate["verdict"] != TR.DELIVERY_PASS:
            print("package=%s delivery=REFUSED reason_code=DELIVERY_GATE_BLOCKED (%s; nothing was written)" % (
                a.package, ",".join(gate["reasons"]) or "-"), file=sys.stderr)
            return 2
        write_auth = "WRITE_CONDITIONS_MET"  # Draft PR creation only; GhApiRemote still limits paths and branches
    client = A.GhApiClient(include_headers=True)
    try:
        st = RS.load_remote_state(client, a.repo)
    except RS.RemoteStateError as e:
        print("package=%s state=FAILED reason_code=%s (remote published state unreadable, nothing delivered)" % (a.package, e.code), file=sys.stderr)
        return 2
    # Reads need enabled=True. Writes are possible only with --execute (the env check above already passed).
    extra = {"write_authorization": write_auth} if write_auth is not None else {}
    remote = D.GhApiRemote(a.repo, A.GhApiClient._run, enabled=True, env=os.environ if a.execute else {}, **extra)
    try:
        base_tip = remote.main_tip()
        state_keys = None
        if a.state_keys_plan:
            state_keys = {c["update_id"]: c["content_sha256"] for c in read_json(a.state_keys_plan).get("candidates", [])
                          if c.get("record_content_sha256") and c["record_content_sha256"] != c["content_sha256"]}
        res = DR.run_delivery(reg, gate_cfg, a.out, now, remote, st["published"], st["open_prs"], execute=a.execute, base_tip=base_tip, expect_dual=a.expect_dual, state_dir=a.state_dir, package=a.package, state_keys=state_keys,
                              quality_gate=qgate, batch=bool(getattr(a, "batch", False)), only_ids=getattr(a, "update_id", None),
                              extra_dirs=getattr(a, "also_out", None))
    except (D.DeliveryError, OSError, ValueError) as e:
        print("package=%s delivery=FAILED reason_code=%s (no result written)" % (a.package, getattr(e, "code", "UNREADABLE_INPUT")), file=sys.stderr)
        return 2
    res["repo"], res["published_origin"] = a.repo, "REMOTE_MAIN:%s" % a.repo
    write_json(os.path.join(a.out, "delivery-result.json"), res)
    for r in res["results"]:
        print("deliver update_id=%s state=%s reason_code=%s branch=%s pr=%s" % (
            r["update_id"], r["state"], r["reason_code"], r["branch"], r.get("pr_url")) + (" detail=%s" % r["detail"] if r.get("detail") else ""))
    print("package=%s mode=%s delivery=%s gate=%s results=%d" % (a.package, res["mode"], res["overall"], res["gate_verdict"], len(res["results"])))
    return res["exit_code"]


def _run_state(a):
    """Exit 0: decision written or state consistent. Exit 1: a candidate is STOPPED (corrupt or stale state) or a state problem was found. Exit 2: could not start."""
    try:
        if a.cmd == "run-state-decide":
            plan = read_json(a.plan)
            if not isinstance(plan, dict):
                raise ValueError("plan must be a JSON object")
            bundles = {}
            if a.bundle_dir:
                for c in plan.get("candidates", []):
                    bp = os.path.join(a.bundle_dir, "analysis-input", c["update_id"] + ".json")
                    if os.path.isfile(bp):
                        bundles[c["update_id"]] = AG.input_sha256(read_json(bp))
            expected = None
            if a.scheduled_definition:
                pkg = plan.get("package") if isinstance(plan, dict) else None
                if not isinstance(pkg, str) or not pkg.strip():
                    raise ValueError("plan has no valid package (a non-empty string is required with --scheduled-definition)")
                cfg_d, _ = load_package(pkg, Registry.load(now=utc_now()))
                if cfg_d.get("id") != pkg:
                    raise ValueError("plan package %r does not match the loaded package %r" % (pkg, cfg_d.get("id")))
                expected = _resolve_session_cap(argparse.Namespace(scheduled_definition=a.scheduled_definition, session_cap=None), cfg_d)
            res = RUNS.decide(plan, a.state_root, bundles, a.open_pr_branch or (), expected)
            if a.out:
                write_json(a.out, res)
            print("run-state package=%s outcome=%s counts=%s" % (res["package"], res["outcome"], json.dumps(res["counts"], sort_keys=True)))
            return 1 if res["stopped"] else 0
        if a.cmd == "run-state-restore":
            cand = next((c for c in read_json(a.plan).get("candidates", []) if c["update_id"] == a.update_id), None)
            if cand is None:
                print("run-state-restore: %s is not in the plan" % a.update_id, file=sys.stderr)
                return 2
            na = RUNS.restore(a.state_root, a.package, a.update_id, cand["content_sha256"], a.out, utc_now())
            print("run-state-restore update_id=%s next=%s" % (a.update_id, ",".join(na) or "NONE"))
            return 0
        if a.cmd == "run-state-persist":
            plan = read_json(a.plan)
            cand = next((c for c in plan.get("candidates", []) if c["update_id"] == a.update_id), None)
            if cand is None:
                print("run-state-persist: %s is not in the plan" % a.update_id, file=sys.stderr)
                return 2
            files = RUNS.files_from_dual_out(a.out, a.manifest_dir, a.update_id)
            dm = DU.load_manifest(a.out) if os.path.isfile(os.path.join(a.out, DU.MANIFEST_FILE)) else None
            # A re-analysed candidate: the plan's content_sha256 is the run-state key and record_content_sha256 the hash its record keeps. Absent in every other plan.
            st = RUNS.persist(a.state_root, a.package, a.update_id, cand["content_sha256"], files, utc_now(), dual_manifest=dm,
                              record_content_sha256=cand.get("record_content_sha256"))
            print("run-state-persist update_id=%s stage=%s next=%s" % (a.update_id, st["stage"], ",".join(st["next_actions"]) or "NONE"))
            return 0
        bad = 0
        base = os.path.join(a.state_root, a.package) if a.package else a.state_root
        for root, dirs, files in os.walk(base):
            dirs.sort()
            if RUNS.STATE_FILE in files:
                probs = RUNS.verify_item(root)
                print("run-state-verify %s %s" % (os.path.relpath(root, a.state_root), "OK" if not probs else "FAILED " + ",".join(probs[:3])))
                bad += bool(probs)
        print("run-state-verify %s" % ("FAILED (%d item(s))" % bad if bad else "PASSED"))
        return 1 if bad else 0
    except (RUNS.RunStateError, OSError, ValueError, KeyError) as e:
        print("%s failed: %s" % (a.cmd, str(e)[:160]), file=sys.stderr)
        return 2


def _analysis_size(a):
    """Exit 0 always when the report could be produced (it is a metric), 2 when an input cannot be read."""
    from . import quality as Q
    try:
        load_package(a.package, Registry.load(now=utc_now()))
        out = read_json(a.output)
        chars = a.changelog_chars
        if chars is None and a.bundle:
            chars = Q.bundle_changelog_chars(read_json(a.bundle))
    except Exception as e:  # unreadable input, unknown package: report and stop
        print("analysis-size: %s" % str(e)[:120], file=sys.stderr)
        return 2
    rep = Q.analysis_size(out, chars)
    rep["package"] = a.package
    if a.out:
        write_json(a.out, rep)
    for lang in ("ja", "en"):
        e = rep["languages"][lang]
        print("analysis-size %s body_chars=%d changelog_chars=%s ratio=%s guideline=%s layers=%s repeated=%d near_dup=%d" % (
            lang, e["body_chars"], chars, e.get("ratio", "-"), e.get("guideline_position", "-"), json.dumps(e["by_layer"], sort_keys=True),
            rep["repetition"][lang]["exact_repeated_sentences"], rep["repetition"][lang]["near_duplicate_sentences"]))
    print("analysis-size metric_only=true (an indicator, not a publication condition)")
    return 0


def _verify_refs(a):
    """Exit 0: every git reference matches at its pinned commit. Exit 1: some reference mismatches, has no pin or could not be read.
    Exit 2: could not start. Read-only: GET only, nothing written except the optional --out report."""
    now = utc_now()
    reg = Registry.load(now=now)
    cfg, _ = load_package(a.package, reg)
    repo, changelog = cfg["repository"], cfg.get("changelog_file", "CHANGELOG.md")
    src = next((s for s in reg.sources(a.package) if "repos/%s/contents/%s" % (repo, changelog) in s["endpoints"]), None)
    if src is None or src["eligibility_status"] != "ELIGIBLE" or AG._forbidden(src["source_id"]):
        print("verify-refs: no eligible git-files source for %s" % a.package, file=sys.stderr)
        return 2
    pins = {}
    for p in a.pin or []:
        uid, _, sha = p.partition("=")
        if not PIN.COMMIT_RE.match(sha):
            print("verify-refs: --pin needs UPDATE_ID=<40 hex commit>", file=sys.stderr)
            return 2
        pins[uid] = sha
    files = list(a.detail or [])
    if a.site_data:
        files += sorted(glob.glob(os.path.join(a.site_data, "updates", "*.json")))
    if not files:
        print("verify-refs: nothing to verify (--site-data or --detail)", file=sys.stderr)
        return 2
    cache = {}
    client = A.GhApiClient()

    def read_file(commit, path):
        key = (commit, path)
        if key not in cache:
            if a.files_dir:
                with open(os.path.join(a.files_dir, commit, path), "rb") as f:
                    raw = f.read()
                cache[key] = (PIN.raw_lines(raw), PIN.git_blob_sha(raw))
            else:
                pf = PIN.fetch_pinned_file(client, src, repo, path, commit, cfg.get("supplement_path_prefixes", []), cfg.get("supplement_paths", []))
                cache[key] = (pf.lines, pf.blob_sha)
        return cache[key]

    results = []
    for fn in files:
        results += PIN.verify_detail(read_json(fn), lambda uid, ref: pins.get(uid), read_file, repo)
    summary = PIN.summarize(results)
    report = {"schema_version": "adp-verify-refs/v1", "package": a.package, "repository": repo, "checked_at": iso(now),
              "read_only": True, "summary": summary, "results": results}
    if a.out:
        write_json(a.out, report)
    for r in results:
        print("verify-refs %s %s %s %s%s" % (r["update_id"], r["ref_id"], r["status"], r.get("commit", "-")[:12],
                                           " -> line %s" % r["correct_file_line"] if r.get("correct_file_line") not in (None, r.get("stored_file_line")) else ""))
    print("verify-refs summary %s" % json.dumps(summary, sort_keys=True))
    return 0 if set(summary) <= {"MATCH", "NON_GIT"} else 1


def _backfill(a, now):
    """inventory (network, read-only), backfill-* (local files). Exit 0 ok, 1 not fully successful, 2 refused or cannot run."""
    try:
        if a.cmd == "inventory" and a.package:
            if a.package != BK.PACKAGE:
                print("inventory --package: only %s has a backfill inventory" % BK.PACKAGE, file=sys.stderr)
                return 2
            if not a.human_start or not a.plan or not a.state_root:
                print("inventory --package kiro refused: needs --plan, --state-root and %s" % BF.HUMAN_START_FLAG, file=sys.stderr)
                return 2
            from . import kiro_cli  # lazy: the metered Kiro transport
            return kiro_cli.inventory(a, now)
        if a.cmd == "inventory":
            snap = INV.build_snapshot(INV.UrllibFetch(), now, a.repo, a.max_pages)
            os.makedirs(a.out_dir, exist_ok=True)
            write_json(os.path.join(a.out_dir, "aidlc-inventory-snapshot.json"), snap)
            with open(os.path.join(a.out_dir, "aidlc-inventory-report.md"), "w", encoding="utf-8") as f:
                f.write(INV.render_report(snap))
            print("inventory status=%s versions=%d %s" % (snap["status"], len(snap["versions"]), json.dumps(snap["counts"], sort_keys=True)))
            return 0 if snap["status"] == "COMPLETE" else 1
        if a.cmd == "backfill-status":
            st = BF.load_state(a.work_dir)
            if st is None:
                print("backfill-status: no state in %s" % a.work_dir, file=sys.stderr)
                return 2
            if BK.is_state(st):  # WP10: the same counts, plus the split by category and the launch estimate of the work still to do
                print(json.dumps({"counts": BF.status_counts(st), "by_category": BK.status_by_category(st), "done_means": BK.DONE_MEANS, "estimate": BK.estimate(st)}, indent=2, sort_keys=True))
                return 0
            print(json.dumps({"counts": BF.status_counts(st), "estimate": BF.estimate(st)}, indent=2, sort_keys=True))
            return 0
        if not a.human_start:
            print("%s refused: a historical backfill runs only when a human starts it explicitly (%s)" % (a.cmd, BF.HUMAN_START_FLAG), file=sys.stderr)
            return 2
        if a.cmd == "backfill-init":
            with open(a.snapshot, "rb") as f:
                raw = f.read()
            if BK.is_snapshot(raw):
                st = BK.init_state(a.work_dir, BK.load_inventory(a.snapshot), now, sha256_bytes(raw), a.version)
                print("backfill-init items=%d %s" % (len(st["items"]), json.dumps(BF.status_counts(st)["by_status"], sort_keys=True)))
                return 0
            st = BF.init_state(a.work_dir, INV.load_snapshot(a.snapshot), now, sha256_bytes(raw), a.version)
            print("backfill-init items=%d %s" % (len(st["items"]), json.dumps(BF.status_counts(st)["by_tier"], sort_keys=True)))
            return 0
        if a.cmd == "backfill-skip":
            it = BK.skip_item(a.work_dir, a.version, a.code, a.ref, a.note, now)
            print("backfill-skip version=%s status=%s error=%s" % (it["version"], it["status"], it["error"]))
            return 0
        if a.cmd == "backfill-run" and BK.is_state(BF.load_state(a.work_dir)):
            r = BK.process_batch(a.work_dir, now, a.batch_size, retry_failed=a.retry_failed, ids=a.version, snapshot_sha256=sha256_bytes(open(a.snapshot, "rb").read()))
            print("backfill-run processed=%d remaining=%d batch=%s" % (len(r["processed"]), r["remaining"], (r["batch"] or {}).get("batch")))
            return 0
        if a.cmd == "backfill-complete" and BK.is_state(BF.load_state(a.work_dir)):
            it = BK.complete_item(a.work_dir, a.version, a.out, now)
            print("backfill-complete version=%s status=%s%s" % (it["version"], it["status"], " error=%s" % it["error"] if it["error"] else ""))
            return 0 if it["status"] == "DONE" else 1
        if a.cmd == "backfill-run":
            r = BF.process_batch(a.work_dir, INV.load_snapshot(a.snapshot), now, a.batch_size, clock=utc_now, retry_failed=a.retry_failed, versions=a.version,
                             snapshot_sha256=sha256_bytes(open(a.snapshot, "rb").read()))
            print("backfill-run processed=%d duplicates_skipped=%d remaining=%d" % (len(r["processed"]), len(r["skipped_duplicates"]), r["remaining"]))
            return 0
        cr = {"value": a.credits, "source": a.credits_source} if a.credits is not None and a.credits_source else None
        it = BF.complete_item(a.work_dir, a.version, a.out, now, clock=utc_now, credits=cr, agent_seconds=a.agent_seconds, revision=a.revision, input_manifest_dir=a.input_manifest_dir)
        print("backfill-complete version=%s status=%s%s" % (it["version"], it["status"], " error=%s" % it["error"] if it["error"] else ""))
        return 0 if it["status"] == "DONE" else 1
    except (BF.BackfillError, INV.InventoryError, OSError, ValueError) as e:
        print("%s failed: %s" % (a.cmd, e), file=sys.stderr)
        return 2


def _manifest(a, now):
    """manifest-*: the only network use is the registry-scoped Contents API read of the pinned file (manifest-build, manifest-rebuild)."""
    try:
        if a.cmd == "manifest-verify":
            m = read_json(a.manifest)
            errs = IM.verify_manifest(m)
            if not errs and a.dual_out:
                errs = IM.verify_bindings(m, a.dual_out, allow_legacy=a.generation_contract)
            for c, d in errs:
                print("manifest-verify %s: %s" % (c, d), file=sys.stderr)
            print("manifest-verify %s" % ("FAILED (%d problem(s))" % len(errs) if errs else "PASSED"))
            return 1 if errs else 0
        if a.cmd == "manifest-bind":
            m = IM.bind_outputs(read_json(a.manifest), a.dual_out)
            write_json(a.out or a.manifest, m)
            print("manifest-bind update_id=%s manifest_sha256=%s" % (m["identity"]["update_id"], m["manifest_sha256"]))
            return 0
        reg = Registry.load(now=now)
        client = A.GhApiClient(include_headers=True)
        if a.cmd == "manifest-build":
            bundle = read_json(a.bundle)
            cfg, gate_cfg = load_package(bundle["package"], reg)
            sec = bundle["changelog_section"]
            pf = None if IM.is_web_bundle(bundle) else PIN.fetch_pinned_file(client, reg.get(sec["source_id"]), sec["repo"], sec["path"], sec["commit_sha"],
                                       cfg.get("supplement_path_prefixes", []), cfg.get("supplement_paths", []))
            m = IM.build_manifest(bundle, pf, reg, cfg, gate_cfg, a.max_input_chars, a.allow_input_budget_tail)
            write_json(a.out, m)
            print("manifest-build update_id=%s input_bundle_sha256=%s" % (m["identity"]["update_id"], m["input_bundle_sha256"]))
            return 0
        m = read_json(a.manifest)
        cfg, gate_cfg = load_package(m["identity"]["package"], reg)
        bundle, rep = IM.rebuild_bundle(m, client, reg, cfg, gate_cfg, now)
        write_json(a.out, bundle)
        if a.report:
            write_json(a.report, rep)
        print("manifest-rebuild update_id=%s MATCH input_bundle_sha256=%s" % (rep["update_id"], rep["rebuilt_input_bundle_sha256"]))
        return 0
    except (IM.ManifestError, A.AdapterError, PIN.PinError, DU.DualError, OSError, ValueError, KeyError) as e:
        print("%s FAILED: %s" % (a.cmd, str(e)[:240]), file=sys.stderr)
        return 1


def _dual_local(a, now):
    """dual-prepare, dual-register-run, dual-integration-prepare: local files only, no network, no model. Exit 0 ok, 1 refused, 2 cannot run."""
    try:
        if a.cmd == "dual-prepare":
            m = DU.dual_prepare(a.out, now, a.dual_run_id)
            print("dual-prepare dual_run_id=%s updates=%d" % (m["dual_run_id"], len(m["updates"])))
            return 0
        if a.cmd == "dual-register-run":
            m = DU.register_run(a.out, a.role, a.status, now, a.session_ref, a.failure, a.revision, a.reason)
            print("dual-register-run run_id=%s status=%s" % (m["runs"][a.role]["run_id"], a.status))
            return 0
        s = DU.dual_integration_prepare(a.out, now)
    except (DU.DualError, OSError, ValueError) as e:
        print("%s failed: %s" % (a.cmd, e), file=sys.stderr)
        return 2
    for r in s["results"]:
        print("dual-integration-prepare update_id=%s result=%s" % (r["update_id"], r["result"]))
        for e in r["errors"]:
            print("  - %s" % e, file=sys.stderr)
    return 0 if all(r["result"] == "READY" for r in s["results"]) else 1


def _kiro_args(p):
    """Arguments of kiro-run. Kept here (no Kiro import) so that building the parser never loads a Kiro module."""
    p.add_argument("--plan", required=True, help="plan.json of package kiro")
    p.add_argument("--state-root", required=True, help="a directory named kiro-*; the Kiro run state lives below it (never the AI-DLC state root)")
    p.add_argument("--scheduled-definition", required=True, metavar="PATH", help="docs/ops/scheduled-tasks/kiro.json (read only)")
    p.add_argument("--mode", choices=("DRY_RUN", "EXECUTE"), default="DRY_RUN")
    p.add_argument("--open-pr-branch", action="append", default=[], help="open PR branch (repeatable); any adp/ branch carries every analysis and delivery over")
    p.add_argument("--request-budget", type=int, default=None, help="the SOURCE-ACQUISITION hard limit of the Run: requests to the Kiro source repositories allowed for this state root (not a limit on all requests; state_check and delivery are counted apart), ONE number kept in the Kiro Run State by the first process (default 60); a later process cannot change it (a different value is refused), absent means the stored one")
    p.add_argument("--launch-cap", type=int, default=None, help="package kiro only: the most gh api launches THIS command may start for the Kiro GitHub sources (1 to 9; counted per launch and refused before the launch; absent means only the request budget limits it). The cap is per command, so give each command its share")
    p.add_argument("--agent-launches", type=int, default=None, help="measured number of agent launches of this run (reported apart from the requests); absent means NOT_MEASURED")
    p.add_argument("--credits", type=float, default=None, help="measured credits of this run (reported apart from the requests); absent means NOT_MEASURED")
    p.add_argument("--max-input-chars", type=int, default=None, help="raise the bundle budget (default %d, ceiling %d) to read a larger CHANGELOG section whole (the same option as analyze-prepare; pass the same value to manifest-build)" % (AG.MAX_INPUT_CHARS, AG.MAX_INPUT_CHARS_CEILING))
    p.add_argument("--composed", default=None, metavar="DIR", help="the --out of scheduled-compose (required unless --manual-run): state root, budget and prompt additions are checked against docs/ops/scheduled-task-parameters/kiro.json")
    p.add_argument("--manual-run", action="store_true", help="explicit manual run (the Pilot): the product parameters are not enforced")
    _backfill_batch_args(p)
    p.add_argument("--out", required=True)


def _backfill_batch_args(p):
    p.add_argument("--backfill-work-dir", default=None, metavar="DIR", help="package kiro, manual backfill only: the --work-dir of backfill-init/backfill-run. The targets are exactly the items of its batch.json "
                   "(1 to 25) and the analysis cap is the batch size instead of 3. Needs %s and (kiro-run) --manual-run; every other gate is unchanged" % BF.HUMAN_START_FLAG)
    p.add_argument(BF.HUMAN_START_FLAG, dest="human_start", action="store_true", help="required with --backfill-work-dir: a human explicitly starts the batch")


def _decision_for(a, cfg_pkg, cfg):
    """(validated decision targets, session cap) for --decision/--run-decision with a scheduled definition. Raises ValueError or RunStateError."""
    cap = _resolve_session_cap(argparse.Namespace(scheduled_definition=a.scheduled_definition, session_cap=None), cfg)
    if getattr(a, "backfill_work_dir", None):  # WP10: the cap of a human-started manual backfill batch is its size (kiro only, 1 to 25)
        from . import backfill_kiro as BK
        if cfg_pkg != "kiro" or not getattr(a, "human_start", False):
            raise ValueError("--backfill-work-dir is for package kiro and needs %s" % BF.HUMAN_START_FLAG)
        try:
            cap = len(BK.load_batch(a.backfill_work_dir)[0])
        except BF.BackfillError as e:
            raise ValueError(str(e))
    decision = read_json(getattr(a, "run_decision", None) or a.decision)
    return RUNS.validate_decision(decision, cfg_pkg, cap), decision, cap


def _run_targets_verify(a):
    """Exit 0: the bundles equal the approved targets (ids, content hashes, cap, no duplicates, ANALYZE/RESUME disjoint). 1: mismatch.
    2: decision, plan or definition unreadable or invalid. Local files only. Writes nothing."""
    try:
        plan = read_json(a.plan)
        decision = read_json(a.decision)
        pkg = decision.get("package") if isinstance(decision, dict) else None
        if not isinstance(pkg, str) or not isinstance(plan, dict) or plan.get("package") != pkg:
            raise ValueError("decision and plan do not name the same package")
        cfg, _ = load_package(pkg, Registry.load(now=utc_now()))
        a.run_decision = None
        targets, decision, cap = _decision_for(a, pkg, cfg)
    except (OSError, ValueError) as e:  # RunStateError is a ValueError
        print("run-targets-verify INVALID: %s" % str(e)[:200], file=sys.stderr)
        return 2
    problems = []
    if decision["plan_sha256"] != RUNS.plan_sha256(plan):
        problems.append("the decision belongs to another plan (plan_sha256 differs)")
    analyze, resume = targets["analyze"], targets["resume"]
    now_hashes = {c.get("update_id"): c.get("content_sha256") for c in plan.get("candidates") or [] if isinstance(c, dict)}
    for uid, h in sorted({**analyze, **resume}.items()):
        if uid not in now_hashes:
            problems.append("%s of the decision is not a candidate of the plan" % uid)
        elif now_hashes[uid] != h:
            problems.append("%s: the decision's content hash differs from the plan's candidate" % uid)
    if set(analyze) & set(resume):
        problems.append("an id is both ANALYZE and RESUME")
    if pkg == "kiro":
        from . import kiro_cli  # lazy: only a package=kiro decision reaches Kiro code
        bf_ids = None
        if getattr(a, "backfill_work_dir", None):
            from . import backfill_kiro as BK
            bf_ids = BK.load_batch(a.backfill_work_dir)[0]
        problems += kiro_cli.extra_target_checks(decision, plan, targets, BK.BATCH_MAX if bf_ids else None, bf_ids)
    if len(set(analyze) | set(resume)) > cap:
        problems.append("more targets than the session cap %d" % cap)

    def check_bundle(path, uid, expected_sha, sidecar=None):
        try:
            b = read_json(path)
        except (OSError, ValueError):
            problems.append("bundle of %s unreadable" % uid)
            return
        if not isinstance(b, dict) or b.get("update_id") != uid:
            problems.append("bundle %s.json carries another update_id" % uid)
        elif pkg == "kiro":  # origin hash (bundle) and re-analysis target (decision) are separate values: checked through the target sidecar
            problems.extend(kiro_cli.bundle_problems(uid, expected_sha, b, sidecar, plan))
        elif (b.get("candidate") or {}).get("content_sha256") != expected_sha:
            problems.append("bundle of %s has a different content hash than the decision" % uid)

    adir = os.path.join(a.analyze_dir, "analysis-input")
    have = sorted(f[:-5] for f in os.listdir(adir) if f.endswith(".json")) if os.path.isdir(adir) else []
    if set(have) != set(analyze):
        problems.append("analyze bundles %s differ from the approved ANALYZE ids %s" % (have, sorted(analyze)))
    for uid in sorted(set(have) & set(analyze)):
        check_bundle(os.path.join(adir, uid + ".json"), uid, analyze[uid], os.path.join(a.analyze_dir, "kiro-target", uid + ".json"))
    rdirs = sorted(d for d in os.listdir(a.resume_root) if os.path.isdir(os.path.join(a.resume_root, d))) if a.resume_root and os.path.isdir(a.resume_root) else []
    if set(rdirs) != set(resume):
        problems.append("resume directories %s differ from the approved RESUME ids %s" % (rdirs, sorted(resume)))
    for uid in sorted(resume):
        bp = os.path.join(a.resume_root or "", uid, "analysis-input", uid + ".json")
        if os.path.isfile(bp):
            check_bundle(bp, uid, resume[uid], os.path.join(a.resume_root or "", uid, "kiro-target", uid + ".json"))
        else:
            problems.append("resume bundle of %s is missing" % uid)
        rin = os.path.join(a.resume_root or "", uid, "analysis-input")
        if os.path.isdir(rin) and sorted(os.listdir(rin)) != [uid + ".json"]:
            problems.append("resume directory of %s holds another bundle" % uid)
    for p in problems:
        print("run-targets-verify MISMATCH: %s" % p, file=sys.stderr)
    if problems:
        print("run-targets-verify FAILED (%d problem(s)) analyze=%d resume=%d" % (len(problems), len(analyze), len(resume)))
        return 1
    print("run-targets-verify OK analyze=%d resume=%d" % (len(analyze), len(resume)))
    return 0


def _use_the_metered_command(cmd):
    print("%s refused: Kiro requests are metered and their 403/429 stop is persisted only by kiro-run and plan (--state-root); this command would use gh. Use kiro-run." % cmd,
          file=sys.stderr)
    return 2


def _analyze_prepare_run(a, now, reg, cfg, gate_cfg, overrides, client, gh, session_cap, expected_hashes):
    published, open_prs, orphans = None, None, None
    if a.repo:
        try:
            st = RS.load_remote_state(gh, a.repo)
        except RS.RemoteStateError as e:
            print("package=%s state=FAILED reason_code=%s (remote published state unreadable)" % (a.package, e.code), file=sys.stderr)
            return 2
        published, open_prs, orphans = st["published"], st["open_prs"], st["orphan_branches"]
    if published is None:
        published = _load_published(a)
        if published is None:
            return 2
    pkg = a.package
    if pkg == "kiro":  # WP9: the GitHub adapters plus the kiro.dev Markdown index and feed adapter (lazy hook, as for the other Kiro code)
        from . import kiro_cli
        adapters = kiro_cli._adapters(reg, client, cfg.get("initial_tag_pages") or 1)
    else:
        adapters = PL.github_adapters(reg, a.package, client, "initial", a.max_pages, set(published), tag_pages=cfg.get("initial_tag_pages"))
    try:
        s = AG.prepare(reg, cfg, gate_cfg, adapters, now, a.out, select=a.select, latest_stable=a.latest_stable,
                       published=published, open_prs=open_prs, orphan_branches=orphans, max_input_chars=a.max_input_chars,
                       overrides=overrides, supplements=a.supplement, session_cap=session_cap,
                       expected_hashes=expected_hashes)
    except AG.AgenticError as e:
        print("analyze-prepare failed: %s" % e, file=sys.stderr)
        return 2
    print("package=%s state=%s selected=%s" % (s["package"], s["package_state"], ",".join(s["selected"]) or "none"))
    return 0


def _agentic(a, now):
    pkg = a.package
    reg = Registry.load(now=now)
    overrides = []
    if a.local_enable:
        reg, overrides = PL.local_enable(read_json(REGISTRY_PATH), a.package, now)
    cfg, gate_cfg = load_package(a.package, reg)
    cfg = run_view(cfg, _is_manual_kiro(a))
    if a.cmd == "analyze-prepare":
        if a.max_pages < 1 or (a.latest_stable is not None and a.latest_stable < 1):
            print("--max-pages and --latest-stable must be at least 1", file=sys.stderr)
            return 2
        expected_hashes = None
        if a.scheduled_definition and not a.run_decision:
            print("analyze-prepare refused: a scheduled run needs --run-decision (the targets are the ones run-state-decide approved, never reselected)", file=sys.stderr)
            return 2
        if a.run_decision and not a.scheduled_definition:
            print("analyze-prepare refused: --run-decision needs --scheduled-definition", file=sys.stderr)
            return 2
        if a.run_decision and a.latest_stable is not None:
            print("analyze-prepare refused: --latest-stable must not be combined with --run-decision", file=sys.stderr)
            return 2
        if a.latest_stable is None:
            a.latest_stable = 1
        if a.run_decision:
            try:
                targets, decision, _cap = _decision_for(a, cfg["id"], cfg)
                allowed = {**targets["analyze"], **targets["resume"]}
                if a.select:
                    a.select = list(dict.fromkeys(a.select))
                    out_of = [u for u in a.select if u not in allowed]
                    if out_of:
                        raise ValueError("not in analyze_or_resume of the decision: %s" % ", ".join(out_of))
                else:
                    a.select = list(targets["analyze"])
                    if not a.select:
                        raise ValueError("the decision has no ANALYZE item (RESUME items need --select <update_id>)")
                expected_hashes = {u: allowed[u] for u in a.select}
            except (OSError, ValueError) as e:  # RunStateError is a ValueError
                print("analyze-prepare refused: %s" % str(e)[:200], file=sys.stderr)
                return 2
        try:
            session_cap = _resolve_session_cap(a, cfg)
            effective, _ = LIM.effective_session_cap(cfg["max_updates_per_session"], session_cap)
            if a.select:
                a.select = list(dict.fromkeys(a.select))  # repeated --select values count once
                if session_cap is not None:
                    LIM.check_selection(len(a.select), effective)
            # --latest-stable is an upper bound only; prepare checks the chosen set against the effective cap
        except ValueError as e:
            print("analyze-prepare refused: %s" % e, file=sys.stderr)
            return 2
        if a.max_input_chars is not None and not 1000 <= a.max_input_chars <= AG.MAX_INPUT_CHARS_CEILING:
            print("--max-input-chars must be between 1000 and %d" % AG.MAX_INPUT_CHARS_CEILING, file=sys.stderr)
            return 2
        finish = None
        if pkg == "kiro":
            # Kiro requests go through the metered transport (cumulative budget, Permission Gate per request, persisted 403/429 stop), never `gh`.
            # The PROCESS gate and the state root are checked before any client, request or file exists.
            from . import kiro_cli  # lazy: default AI-DLC commands never import a kiro_* module
            if not getattr(a, "state_root", None):
                print("analyze-prepare refused: --state-root is required for package kiro (the request budget and a 403/429 stop are kept there)", file=sys.stderr)
                return 2
            refusals = kiro_cli.permission_refusals(kiro_cli.scope_source_ids({}, reg), kiro_cli.PG.STAGE_PROCESS, reg, now)
            if refusals:
                print("analyze-prepare refused: %s (PERMISSION_REFUSED; nothing was requested or written)" % ",".join(
                    "%s:%s" % (r["source_id"] or "-", r["code"]) for r in refusals), file=sys.stderr)
                return 1
            try:
                client, finish = kiro_cli.plan_client(a, reg, now, use_gh=True, gh_max_launches=getattr(a, "launch_cap", None))
            except kiro_cli.NS.RunStopped as e:
                print("analyze-prepare refused: %s (resume_at_epoch=%s via %s). Nothing was requested." % (e, e.resume.get("resume_at_epoch"), e.resume.get("source")), file=sys.stderr)
                return 1
            except (kiro_cli.KRS.KiroRunStateError, kiro_cli.NT.NetError, ValueError, OSError) as e:
                print("analyze-prepare refused: %s" % e, file=sys.stderr)
                return 2
            gh = A.GhApiClient(include_headers=True) if a.repo else None  # own-repo state endpoints are not registry sources
            if gh is not None:
                gh = client.count_state_client(gh)  # counted as state_check requests, apart from the source acquisition requests
        else:
            client = gh = A.GhApiClient(include_headers=True)
        try:
            rc = _analyze_prepare_run(a, now, reg, cfg, gate_cfg, overrides, client, gh, effective if session_cap is not None else None, expected_hashes)
            if finish is not None and rc == 0 and client.stopped:  # a 403/429 is a stop for Kiro, not a quiet empty selection
                print("analyze-prepare stopped: ACCESS_RESTRICTED (the stop is saved in the state root; a human acknowledges it)", file=sys.stderr)
                rc = 1
        finally:
            if finish is not None:
                try:
                    finish()
                except Exception as e:  # noqa: BLE001 - reported; the original result is kept
                    print("analyze-prepare: request state not saved: %s" % e, file=sys.stderr)
                    return 2
        return rc
    remote, open_prs, origin = None, None, "LOCAL_DATA_DIR"
    if a.repo:
        # Same source of truth as analyze-prepare: the remote main branch. A read failure stops the run (exit 2).
        try:
            st = RS.load_remote_state(A.GhApiClient(include_headers=True), a.repo)
        except RS.RemoteStateError as e:
            print("package=%s state=FAILED reason_code=%s (remote published state unreadable)" % (a.package, e.code), file=sys.stderr)
            return 2
        published, open_prs, origin = st["published"], st["open_prs"], "REMOTE_MAIN:%s" % a.repo
        remote = D.GhApiRemote(a.repo, A.GhApiClient._run, enabled=True, env={})
    else:
        published = _load_published(a)
        if published is None:
            return 2
    if a.cmd == "dual-ingest":
        qgate, pkg = None, a.package
        if pkg == "kiro":  # the same lazy hook form as deliver
            from . import kiro_cli  # lazy: the Kiro Quality Gate entry (scope declaration waivers only; run_gate itself is unchanged)
            qgate = kiro_cli.quality_gate
        try:
            s = DU.dual_ingest(reg, cfg, gate_cfg, a.out, now, input_manifest_dir=a.input_manifest_dir, remote=remote, published=published, open_prs=open_prs, overrides=overrides,
                               published_origin=origin, quality_gate=qgate)
        except (DU.DualError, OSError, ValueError) as e:
            print("dual-ingest failed: %s" % e, file=sys.stderr)
            return 2
        for r in s["dual"]["refused"]:
            print("dual-ingest update_id=%s result=DUAL_REFUSED" % r["update_id"], file=sys.stderr)
            for e in r["errors"]:
                print("  - %s" % e, file=sys.stderr)
        print("package=%s accepted=%d gate=%s dual_refused=%d" % (s["package"], len(s["accepted"]), s["gate_verdict"], len(s["dual"]["refused"])))
        return 0 if s["accepted"] and s["gate_verdict"] in ("PASS", "REVIEW") and not s["failed_dual"] else 1
    s = AG.ingest(reg, cfg, gate_cfg, a.out, now, remote=remote, published=published, open_prs=open_prs, overrides=overrides,
                  published_origin=origin)
    print("package=%s accepted=%d gate=%s results=%s" % (
        s["package"], len(s["accepted"]), s["gate_verdict"], ",".join("%s:%s" % (r["update_id"], r["result"]) for r in s["results"])))
    return 0 if s["accepted"] and s["gate_verdict"] in ("PASS", "REVIEW") else 1


if __name__ == "__main__":
    sys.exit(main())
