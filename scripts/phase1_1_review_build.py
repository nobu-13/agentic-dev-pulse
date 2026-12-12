#!/usr/bin/env python3
"""Isolated review build of the WP9 candidates. Never published, never deployed, never written into the repository.

Everything happens in a temporary directory: the candidate records are exported with adp.sitedata (preview flag, REVIEW_REQUIRED), the seven
metadata-only records (unchanged, no candidate change) are copied from the official site data, and the Astro site is built from that directory
with ADP_SITE_DATA pointing at it. The official data/site-data and site/dist are not touched. The output directory is deleted unless --keep is given.

Usage: python3 scripts/phase1_1_review_build.py [--help] [--data-only] [--keep] [--out DIR]
  --help       print the usage and exit (builds nothing)
  --data-only  export the review site data and stop (no npm build)
The build output is for a reviewer's local inspection. Do not upload it as a Pages artifact.
"""
import argparse
import glob
import json
import os
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from adp import sitedata as SD  # noqa: E402

CAND = ROOT / "docs" / "evidence" / "phase-1.1" / "content-quality-hardening" / "candidates"
OFFICIAL = ROOT / "data" / "site-data"


def load_candidates():
    return [json.loads(Path(f).read_text(encoding="utf-8")) for f in sorted(glob.glob(str(CAND / "*" / "record.candidate.json")))]


def export_review_data(out_dir, now=None):
    """Writes the review site data under out_dir (must not be inside the repository data or evidence trees). Returns the index."""
    out = Path(out_dir).resolve()
    for bad in (ROOT / "data", ROOT / "docs"):
        if bad in out.parents or out == bad:
            raise ValueError("review data must not be written under %s" % bad)
    now = now or datetime.now(timezone.utc)
    cands = load_candidates()
    v2 = [c for c in cands if c.get("schema_version") == "adp-update-record/v2"]
    idx = SD.export_site_data(v2, str(out), now, states=("REVIEW_REQUIRED",), preview=True)
    # Metadata-only records have no candidate change; show their approved site view so the review build lists all 34 articles.
    official = json.loads((OFFICIAL / "index.json").read_text(encoding="utf-8"))
    cand_ids = {c["update_id"] for c in cands}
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
    ap.add_argument("--keep", action="store_true", help="keep the output directory (default: delete it after the build)")
    ap.add_argument("--out", metavar="DIR", help="output directory (default: a new temporary directory)")
    return ap.parse_args(argv)


def main(argv):
    args = parse_args(argv)
    keep = args.keep
    out = Path(args.out) if args.out else Path(tempfile.mkdtemp(prefix="adp-review-build-"))
    data = out / "site-data"
    data.mkdir(parents=True, exist_ok=True)
    idx = export_review_data(data)
    print("review data: %d items in %s (review only, not published)" % (len(idx["items"]), data))
    rc = 0
    if not args.data_only:
        env = dict(os.environ, ADP_SITE_DATA=str(data), ADP_OUT_DIR=str(out / "dist"), ASTRO_TELEMETRY_DISABLED="1", XDG_CONFIG_HOME=str(out / "xdg"))
        for k in ("ADP_REQUIRE_PUBLISHED", "ADP_PREVIEW_DEPLOY", "PUBLIC_GA_MEASUREMENT_ID", "ADP_SITE_URL"):
            env.pop(k, None)
        rc = subprocess.run(["npm", "run", "build"], cwd=str(ROOT / "site"), env=env).returncode
        print("review build %s: %s" % ("ok" if rc == 0 else "FAILED", out / "dist"))
    if not keep:
        shutil.rmtree(out, ignore_errors=True)
    else:
        print("kept (delete it yourself, do not deploy):", out)
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
