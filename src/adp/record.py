"""Update record validation. v2 is the Phase 1 format. v1 (Phase 0) records still validate."""
from . import schema

CLAIM_ARRAYS_V1 = ("changes", "technical_impact", "security_considerations", "compatibility_considerations",
                   "known_limitations", "unknowns")


def validate_record(rec):
    """Returns a list of strings. Empty means valid."""
    if not isinstance(rec, dict):
        return ["$: record is not an object"]
    ver = rec.get("schema_version")
    if ver == "adp-update-record/v1":
        errs = schema.validate(rec, "v1")
    elif ver == "adp-update-record/v2":
        errs = schema.validate(rec, "update-record-v2.schema.json")
    else:
        return ["$.schema_version: unsupported %r" % (ver,)]
    if not errs:
        if rec["discussion"]["key"] != rec["update_id"]:
            errs.append("$.discussion.key: must equal update_id")
        if ver == "adp-update-record/v2":
            pkg = rec["package"]
            if not rec["update_id"].startswith(pkg + "-"):
                errs.append("$.update_id: must start with the package id and '-'")
            if rec.get("supersedes_content_sha256") and rec["supersedes_content_sha256"] == rec["content_sha256"]:
                errs.append("$.supersedes_content_sha256: equals content_sha256 (not an update)")
    return errs


def all_claims(rec):
    """v2: claims. v1: the claim arrays (normalized to a common shape)."""
    if rec.get("schema_version") == "adp-update-record/v2":
        return list(rec["claims"])
    out = []
    for k in CLAIM_ARRAYS_V1:
        for c in rec.get(k, []):
            out.append({"claim_id": c["claim_id"], "kind": c["type"], "evidence_refs": c.get("evidence_refs", []),
                        "text": {"ja": c["text_ja"], "en": c["text_en"]}, "basis": c.get("basis")})
    return out
