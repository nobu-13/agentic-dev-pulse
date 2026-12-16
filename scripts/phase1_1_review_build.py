#!/usr/bin/env python3
"""Isolated review build of the WP9 candidates. Never published, never deployed, never written into the repository.

Everything happens in a temporary directory: the candidate records are exported with adp.sitedata (preview flag, REVIEW_REQUIRED), the seven
metadata-only records (unchanged, no candidate change) are copied from the official site data, and the Astro site is built from that directory
with ADP_SITE_DATA pointing at it. The official data/site-data and site/dist are not touched.

Output safety (see docs/design/phase-1.1/content-quality-hardening/final-closure/script-safety-audit.md):
  * Without --out the script creates a private temporary directory (mode 0700, marker file) and deletes only that directory, unless --keep is given.
  * With --out DIR the path is validated BEFORE any mkdir, write or delete. DIR must not exist or must be an empty real directory, with an existing
    parent. It must be outside the repository, must not be the repository, an ancestor of it (its parent, /) or the home directory, must not contain
    '..', and no component may be a symbolic link. The script never deletes a --out directory, with or without --keep.
  * Rejected paths exit with status 2 and change nothing.

Usage: python3 scripts/phase1_1_review_build.py [--help] [--data-only] [--keep] [--out DIR]
  --help       print the usage and exit (builds nothing)
  --data-only  export the review site data and stop (no npm build)
The build output is for a reviewer's local inspection. Do not upload it as a Pages artifact.
"""
import argparse
import glob
import json
import os
import secrets
import shutil
import stat
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from adp import sitedata as SD  # noqa: E402

CAND = ROOT / "docs" / "evidence" / "phase-1.1" / "content-quality-hardening" / "candidates"  # old WP9 set: only read by recovery_r7_review_build.py, not by this build
REGISTRY = ROOT / "docs" / "ops" / "phase-1.1-final-defect-closure" / "canonical-candidate-registry.json"
OFFICIAL = ROOT / "data" / "site-data"

MARKER = ".adp-review-build-owner"
PROTECTED_NAMES = ("site", "data", "src", "docs", "scripts", "tests", "packages", "schemas", ".git", ".github")


class OutputRejected(Exception):
    """The requested output location is unsafe. Raised before anything is created, written or deleted."""


def _is_within(path, base):
    return path == base or base in path.parents


def validate_out(raw, root=ROOT, cwd=None, home=None):
    """Returns the absolute output path (symlink free, not resolved) or raises OutputRejected. Touches nothing (only lstat and scandir reads)."""
    if not isinstance(raw, str) or not raw.strip():
        raise OutputRejected("empty --out")
    if "\0" in raw:
        raise OutputRejected("NUL byte in --out")
    if ".." in Path(raw).parts:
        raise OutputRejected("path traversal ('..') is not allowed: %s" % raw)
    base = Path(cwd) if cwd else Path.cwd()
    lexical = Path(os.path.normpath(str(base / raw) if not os.path.isabs(raw) else raw))
    # Symlink defense: every existing component must be a real directory (or the final entry a real directory). Nothing is followed.
    cur = Path(lexical.anchor)
    for part in lexical.parts[1:]:
        cur = cur / part
        try:
            st = os.lstat(cur)
        except FileNotFoundError:
            if cur != lexical:
                raise OutputRejected("parent directory does not exist (parents are never created): %s" % cur.parent)
            break
        if stat.S_ISLNK(st.st_mode):
            raise OutputRejected("symbolic link in the path: %s" % cur)
        if not stat.S_ISDIR(st.st_mode):
            raise OutputRejected("not a directory: %s" % cur)
    # Protected locations, compared in lexical and resolved form (relative and absolute spellings meet here).
    roots = {Path(os.path.abspath(str(root))), Path(os.path.realpath(str(root)))}
    hm = {Path(os.path.realpath(str(home if home else Path.home()))), Path(os.path.abspath(str(home if home else Path.home())))}
    out_forms = {lexical, Path(os.path.realpath(str(lexical)))}
    for o in out_forms:
        for r in roots:
            if _is_within(o, r):
                raise OutputRejected("inside the repository root (%s): %s" % (r, o))
            if _is_within(r, o):
                raise OutputRejected("equal to or an ancestor of the repository root (%s): %s" % (r, o))
            for n in PROTECTED_NAMES:
                if _is_within(o, r / n) or _is_within(r / n, o):
                    raise OutputRejected("overlaps protected directory %s" % (r / n))
        for h in hm:
            if _is_within(h, o):
                raise OutputRejected("equal to or an ancestor of the home directory: %s" % o)
    if lexical.parent == lexical:
        raise OutputRejected("filesystem root")
    if os.path.lexists(lexical):
        if any(True for _ in os.scandir(lexical)):
            raise OutputRejected("directory exists and is not empty (existing directories are never reused or deleted): %s" % lexical)
    if not os.access(lexical.parent, os.W_OK | os.X_OK):
        raise OutputRejected("parent directory is not writable: %s" % lexical.parent)
    return lexical


def open_dir(path):
    """Creates path (one level, mode 0700) if missing, opens it without following links and returns (fd, (dev, ino))."""
    try:
        os.mkdir(path, 0o700)
    except FileExistsError:
        pass
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    st = os.fstat(fd)
    return fd, (st.st_dev, st.st_ino)


def still_same(path, ident):
    """TOCTOU check: the path is still the directory that was validated and opened (not replaced by a link or another directory)."""
    st = os.lstat(path)
    return stat.S_ISDIR(st.st_mode) and (st.st_dev, st.st_ino) == ident and os.path.realpath(path) == str(path)


def make_owned_temp():
    """Private temporary directory with a marker holding a random token. Only such a directory may ever be deleted by this script."""
    tmp_base = Path(os.path.realpath(tempfile.gettempdir()))
    validate_out(str(tmp_base / "adp-review-build-probe"))  # the temp location itself must be outside the repository and not a link
    path = Path(tempfile.mkdtemp(prefix="adp-review-build-", dir=str(tmp_base)))
    token = secrets.token_hex(16)
    fd, ident = open_dir(path)
    mfd = os.open(path / MARKER, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(mfd, "w") as f:
        f.write(token)
    return path, fd, ident, token, tmp_base


def delete_owned_temp(path, ident, token, tmp_base):
    """Deletes only the directory made by make_owned_temp, after re-checking identity, location and marker immediately before."""
    if not (still_same(path, ident) and path.parent == tmp_base and path.name.startswith("adp-review-build-")):
        print("not deleting %s: it is no longer the directory this script created" % path, file=sys.stderr)
        return False
    try:
        if (path / MARKER).read_text(encoding="utf-8") != token or os.path.islink(path / MARKER):
            raise ValueError
    except (OSError, ValueError):
        print("not deleting %s: ownership marker missing or different" % path, file=sys.stderr)
        return False
    shutil.rmtree(path)  # symlink-safe fd based implementation on Linux; errors are raised, never ignored
    return True


def canonical_candidates():
    """([(update_id, canonical candidate path or None)], registry): every update of the canonical candidate registry with the record path of its
    canonical_set candidate. Metadata-only updates have no candidate record of this kind (None); their official site data is shown."""
    reg = json.loads(REGISTRY.read_text(encoding="utf-8"))
    rows = []
    for u in sorted(reg["updates"], key=lambda x: x["update_id"]):
        canon = [c for c in u["candidates"] if c["state"] == "CANONICAL_REVIEW_CANDIDATE" and c["set"] == u["canonical_set"]]
        if len(canon) != 1:
            raise ValueError("%s: expected exactly one canonical candidate in set %s" % (u["update_id"], u["canonical_set"]))
        c = canon[0]
        rows.append((u["update_id"], None if u["kind"] == "METADATA_ONLY" else c["path"]))
    return rows


def load_candidates(candidates_dir=None):
    """Default: the registry canonical candidates. With candidates_dir: every DIR/*/record.candidate.json (a fixed fixture set, e.g. the WP9 evidence candidates)."""
    if candidates_dir is not None:
        return [json.loads(Path(f).read_text(encoding="utf-8")) for f in sorted(glob.glob(str(Path(candidates_dir) / "*" / "record.candidate.json")))]
    return [json.loads((ROOT / path).read_text(encoding="utf-8")) for _, path in canonical_candidates() if path]


def export_review_data(out_dir, now=None, candidates_dir=None):
    """Writes the review site data under out_dir (must not be inside the repository data or evidence trees). Returns the index."""
    out = Path(out_dir).resolve()
    for bad in (ROOT / "data", ROOT / "docs"):
        if bad in out.parents or out == bad:
            raise ValueError("review data must not be written under %s" % bad)
    now = now or datetime.now(timezone.utc)
    cands = load_candidates() if candidates_dir is None else load_candidates(candidates_dir)
    v2 = [c for c in cands if c.get("schema_version") == "adp-update-record/v2"]
    idx = SD.export_site_data(v2, str(out), now, states=("REVIEW_REQUIRED",), preview=True)
    # Metadata-only records have no candidate change; show their approved site view so the review build lists all 34 articles.
    official = json.loads((OFFICIAL / "index.json").read_text(encoding="utf-8"))
    cand_ids = {c["update_id"] for c in cands} if candidates_dir is not None else {uid for uid, _ in canonical_candidates()}
    for it in official["items"]:
        if it["update_id"] in cand_ids and it["update_id"] not in {i["update_id"] for i in idx["items"]}:
            idx["items"].append(it)
            shutil.copy(OFFICIAL / "updates" / (it["update_id"] + ".json"), out / "updates" / (it["update_id"] + ".json"))
    idx["items"].sort(key=lambda i: i["update_id"])
    (out / "index.json").write_text(json.dumps(idx, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return idx


def parse_args(argv):
    """--help prints the usage and exits before anything is built or written. Unknown options are an error, never a build."""
    ap = argparse.ArgumentParser(
        prog="phase1_1_review_build.py",
        description="Isolated review build of the WP9 candidates (never published, never deployed, never written into the repository). "
                    "The output is for a reviewer's local inspection. Do not upload it as a Pages artifact.")
    ap.add_argument("--data-only", action="store_true", help="export the review site data and stop (no npm build)")
    ap.add_argument("--keep", action="store_true", help="keep the temporary output directory (default: delete it after the build; a --out directory is never deleted)")
    ap.add_argument("--out", metavar="DIR", help="output directory: must not exist or be empty, outside the repository (default: a new temporary directory)")
    ap.add_argument("--candidates-dir", metavar="DIR", help="read DIR/*/record.candidate.json instead of the registry canonical candidates (default: registry canonical candidates)")
    return ap.parse_args(argv)


def main(argv):
    args = parse_args(argv)
    owned = None
    if args.out is not None:
        try:
            out = validate_out(args.out)  # before any mkdir, write or delete
        except OutputRejected as e:
            print("refused --out %r: %s" % (args.out, e), file=sys.stderr)
            return 2
        try:
            fd, ident = open_dir(out)
        except OSError as e:
            print("refused --out %r: cannot open it safely (%s)" % (args.out, e), file=sys.stderr)
            return 2
    else:
        try:
            out, fd, ident, token, tmp_base = make_owned_temp()
        except OutputRejected as e:
            print("refused temporary directory: %s" % e, file=sys.stderr)
            return 2
        owned = (out, ident, token, tmp_base)
    rc = 0
    try:
        data = out / "site-data"
        if not still_same(out, ident):
            print("output directory was replaced after validation; stopping", file=sys.stderr)
            return 2
        data.mkdir()
        idx = export_review_data(data, candidates_dir=args.candidates_dir)
        print("review data: %d items in %s (review only, not published)" % (len(idx["items"]), data))
        if not args.data_only:
            if not still_same(out, ident):
                print("output directory was replaced after validation; stopping", file=sys.stderr)
                return 2
            env = dict(os.environ, ADP_SITE_DATA=str(data), ADP_OUT_DIR=str(out / "dist"), ASTRO_TELEMETRY_DISABLED="1", XDG_CONFIG_HOME=str(out / "xdg"))
            for k in ("ADP_REQUIRE_PUBLISHED", "ADP_PREVIEW_DEPLOY", "PUBLIC_GA_MEASUREMENT_ID", "ADP_SITE_URL"):
                env.pop(k, None)
            rc = subprocess.run(["npm", "run", "build"], cwd=str(ROOT / "site"), env=env).returncode
            if not still_same(out, ident):  # the build wrote by path for minutes: do not report success for a swapped directory
                print("output directory was replaced during the build; the result is not trustworthy and was not reported as ok", file=sys.stderr)
                return 2
            print("review build %s: %s" % ("ok" if rc == 0 else "FAILED", out / "dist"))
    finally:
        os.close(fd)
        if owned and not args.keep:
            delete_owned_temp(*owned)
        else:
            print("kept (delete it yourself, do not deploy):", out)
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
