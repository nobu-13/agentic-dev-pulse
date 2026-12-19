"""Package configuration: packages/<id>/package.json and packages/<id>/quality.json.

A package config names its sources (all must exist in the Source Registry under the same package id), the prerelease
policy and the Quality Gate config. It cannot enable anything: only sources.json enables a source.
"""
import os
import re

from . import division as DV
from . import gate as G
from . import pinning as PIN
from . import plan as P
from .util import REPO_ROOT, read_json

PACKAGES_DIR = REPO_ROOT / "packages"
OFFICIAL_SITE_HOSTS = ("kiro.dev",)
DEFAULT_PRERELEASE_POLICY = "EXCLUDE_MVP"
SUPPLEMENT_EXTENSIONS = (".md", ".ts")  # exact supplement_paths only; the file type is not a license to widen a prefix


class PackageError(ValueError):
    def __init__(self, errors):
        self.errors = list(errors)
        super().__init__("; ".join("%s: %s" % e for e in self.errors[:10]))


def validate_package(cfg, quality, reg, dir_name=None):
    errs = []
    if cfg.get("schema_version") != "adp-package/v1":
        errs.append(("SCHEMA_VERSION", "expected adp-package/v1"))
    pid = cfg.get("id")
    if not isinstance(pid, str) or not pid:
        return errs + [("ID", "missing id")]
    if dir_name is not None and dir_name != pid:
        errs.append(("ID_DIR_MISMATCH", "%s in directory %s" % (pid, dir_name)))
    for k in ("product", "repository_note", "languages", "source_ids", "max_updates_per_session"):
        if k not in cfg:
            errs.append(("MISSING_FIELD", k))
    if errs:
        return errs
    # Default is stable-only: prereleases are excluded unless a package sets UNDECIDED (kept PENDING for a human).
    if cfg.get("prerelease_policy", DEFAULT_PRERELEASE_POLICY) not in P.PRERELEASE_POLICIES:
        errs.append(("PRERELEASE_POLICY", cfg["prerelease_policy"]))
    if sorted(cfg["languages"]) != ["en", "ja"]:
        errs.append(("LANGUAGES", "must be en and ja"))
    if not isinstance(cfg["max_updates_per_session"], int) or cfg["max_updates_per_session"] < 1:
        errs.append(("MAX_UPDATES", "positive integer required"))
    reg_ids = {s["source_id"] for s in reg.sources(pid)}
    if set(cfg["source_ids"]) != reg_ids:
        errs.append(("SOURCE_IDS", "differ from the registry: %s" % sorted(set(cfg["source_ids"]) ^ reg_ids)))
    for sid in cfg["source_ids"]:
        if reg.has(sid) and reg.get(sid)["package_id"] != pid:
            errs.append(("SOURCE_WRONG_PACKAGE", sid))
    # WP9: an enabled official site source is no longer refused here. The registry validation (RESOLVED prohibition_review, eligibility, owner record)
    # and the Permission Gate decide, as for every other source.
    for pre in cfg.get("supplement_path_prefixes", []):
        if not (isinstance(pre, str) and pre.endswith("/") and re.match(r"^[A-Za-z0-9._/-]+$", pre) and ".." not in pre and not pre.startswith("/")):
            errs.append(("SUPPLEMENT_PREFIX", "must be a relative directory path ending in /: %s" % str(pre)[:40]))
    for pth in cfg.get("supplement_paths", []):
        if not (isinstance(pth, str) and not pth.endswith("/") and re.match(r"^[A-Za-z0-9._/-]+$", pth) and ".." not in pth
                and not pth.startswith("/") and pth.lower().endswith(SUPPLEMENT_EXTENSIONS)):
            errs.append(("SUPPLEMENT_PATH", "must be an exact relative .md or .ts file path (no prefix, no trailing /): %s" % str(pth)[:60]))
    if "supplement_max_files" in cfg:
        n = cfg["supplement_max_files"]
        if not isinstance(n, int) or isinstance(n, bool) or not 1 <= n <= PIN.SUPPLEMENT_MAX_FILES_CEILING:
            errs.append(("SUPPLEMENT_MAX_FILES", "integer from 1 to %d required" % PIN.SUPPLEMENT_MAX_FILES_CEILING))
    if cfg.get("per_update_publishability", "PACKAGE_COMPLETE") not in ("PACKAGE_COMPLETE", "EVIDENCE_BASED"):
        errs.append(("PER_UPDATE_PUBLISHABILITY", "PACKAGE_COMPLETE or EVIDENCE_BASED"))
    if cfg.get("whole_product_coverage") is not False:
        errs.append(("COVERAGE_CLAIM", "whole_product_coverage must be false"))
    if quality.get("prerelease_policy", cfg.get("prerelease_policy", DEFAULT_PRERELEASE_POLICY)) != cfg.get("prerelease_policy", DEFAULT_PRERELEASE_POLICY):
        errs.append(("QUALITY_POLICY_MISMATCH", "quality.json prerelease_policy differs from package.json"))
    rules = cfg.get("candidate_rules")
    if rules is not None:
        pats = rules.get("product_tag_patterns") if isinstance(rules, dict) else None
        if not isinstance(pats, list) or not pats or not all(isinstance(x, str) for x in pats):
            errs.append(("CANDIDATE_RULES", "product_tag_patterns must be a non-empty list of regular expressions"))
        else:
            for x in pats:
                try:
                    re.compile(x)
                except re.error:
                    errs.append(("CANDIDATE_RULES", "invalid pattern: %s" % x[:60]))
        if isinstance(rules, dict) and rules.get("order", "PRIORITY") != "PRIORITY":
            errs.append(("CANDIDATE_RULES", "order must be PRIORITY"))
        if isinstance(rules, dict) and rules.get("stable_evidence") not in (None, "CHANGELOG_SECTION"):
            errs.append(("CANDIDATE_RULES", "stable_evidence must be CHANGELOG_SECTION when present"))
    so = cfg.get("source_order")
    if so is not None and (not isinstance(so, list) or any(x not in cfg["source_ids"] for x in so) or len(set(so)) != len(so)):
        errs.append(("SOURCE_ORDER", "must list distinct source_ids of this package"))
    tp = cfg.get("initial_tag_pages")
    if tp is not None and (not isinstance(tp, int) or isinstance(tp, bool) or tp < 1):
        errs.append(("INITIAL_TAG_PAGES", "positive integer required"))
    ov = cfg.get("source_role_overrides", {})
    if not isinstance(ov, dict):
        errs.append(("SOURCE_ROLE_OVERRIDES", "must be an object"))
    else:
        for sid, role in ov.items():
            if sid not in cfg["source_ids"] or role not in ("AUXILIARY", "REQUIRED"):
                errs.append(("SOURCE_ROLE_OVERRIDE", "%s: only a source of this package can be made AUXILIARY or REQUIRED" % str(sid)[:60]))
    official_ids = {s["source_id"] for s in reg.sources(pid) if any(h in e for e in s["endpoints"] for h in OFFICIAL_SITE_HOSTS)}
    errs += DV.validate_divisions(cfg, official_ids)
    try:
        G.resolve_severity(quality)
    except G.ConfigError as e:
        errs.append(("QUALITY_CONFIG", str(e)))
    return errs


def load_package(package_id, reg, packages_dir=None):
    """Returns (package_cfg, gate_config). Raises PackageError."""
    base = os.path.join(str(packages_dir or PACKAGES_DIR), package_id)
    cfg = read_json(os.path.join(base, "package.json"))
    quality = read_json(os.path.join(base, "quality.json"))
    errs = validate_package(cfg, quality, reg, package_id)
    if errs:
        raise PackageError(errs)
    gate_cfg = dict(quality)
    cfg = dict(cfg)
    cfg.setdefault("prerelease_policy", DEFAULT_PRERELEASE_POLICY)
    gate_cfg["prerelease_policy"] = cfg["prerelease_policy"]
    if cfg.get("per_update_publishability") == "EVIDENCE_BASED":
        gate_cfg["per_update_publishability"] = "EVIDENCE_BASED"  # only set when opted in: other packages' gate config is unchanged
    return cfg, gate_cfg


def run_view(cfg, backfill):
    """The package config a run sees. A manual, human-started backfill (backfill=True) takes the `backfill` section's max_updates_per_session and
    initial_tag_pages over the daily scheduled values; a scheduled run (backfill=False) never reads that section. Returns a new dict."""
    out = dict(cfg)
    if backfill and isinstance(cfg.get("backfill"), dict):
        for k in ("max_updates_per_session", "initial_tag_pages"):
            if k in cfg["backfill"]:
                out[k] = cfg["backfill"][k]
    return out
