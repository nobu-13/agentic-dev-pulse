"""Versioned glossary of product terms (Phase 1.1 WP6). Every definition needs an official source or it is UNVERIFIED_DEFINITION.

A definition is a verbatim quote of the official documentation, read at a pinned commit. Nothing here invents or paraphrases a definition.
A term whose definition has no verified source is listed with status UNVERIFIED_DEFINITION, carries no definition text and is never rendered as
fact (`renderable`). The Japanese text is a translation of the quote and is labelled as unreviewed until a person has checked it.
"""
import re

from .util import read_json, REPO_ROOT, sha256_text

VERIFIED, UNVERIFIED = "VERIFIED_OFFICIAL", "UNVERIFIED_DEFINITION"
STATUSES = (VERIFIED, UNVERIFIED)
QUOTE_SCOPES = ("ENTRY", "OPENING")
REQUIRED_TERMS = ("AI-DLC", "Harness", "Unit", "Bolt", "Intent", "Scope", "Gate", "Guard Policy", "Phase", "Construction", "Conductor",
                  "Native Install", "Copy Channel")
READING_STATUSES = ("REVIEW_REQUIRED", "REVIEWED")
SCHEMA = "adp-glossary/v1"
_SHA1 = re.compile(r"^[0-9a-f]{40}$")


def load(package_id):
    """packages/<package_id>/glossary.json, or None for a package that has no glossary (only AI-DLC has one)."""
    path = REPO_ROOT / "packages" / package_id / "glossary.json"
    return read_json(path) if path.is_file() else None


def validate(doc, required=REQUIRED_TERMS):
    """List of problems. Empty means every entry is either verified with a source or marked UNVERIFIED_DEFINITION without a definition."""
    errs = []
    if doc.get("schema_version") != SCHEMA:
        errs.append("schema_version must be %s" % SCHEMA)
    if not doc.get("glossary_version"):
        errs.append("glossary_version missing")
    seen = set()
    for e in doc.get("entries") or []:
        t = e.get("term")
        if not t:
            errs.append("entry without term")
            continue
        if t in seen:
            errs.append("%s: duplicate term" % t)
        seen.add(t)
        st = e.get("status")
        if st not in STATUSES:
            errs.append("%s: status must be one of %s" % (t, ", ".join(STATUSES)))
        elif st == VERIFIED:
            src = e.get("source") or {}
            if not (src.get("url") or "").startswith("https://") or not _SHA1.match(src.get("commit") or "") or not src.get("path"):
                errs.append("%s: VERIFIED_OFFICIAL needs source.url (https), source.commit (40 hex) and source.path" % t)
            q = e.get("definition_en")
            if not q:
                errs.append("%s: VERIFIED_OFFICIAL needs definition_en" % t)
            elif e.get("definition_en_sha256") != sha256_text(q):
                errs.append("%s: definition_en_sha256 does not match definition_en" % t)
            if not (e.get("applicability") or {}).get("observed_in_version"):
                errs.append("%s: applicability.observed_in_version missing" % t)
            if e.get("quote_scope") not in QUOTE_SCOPES:
                errs.append("%s: quote_scope must be one of %s (ENTRY: the whole official entry, OPENING: only its opening sentence or sentences)" % (t, ", ".join(QUOTE_SCOPES)))
            if e.get("definition_ja") and e.get("definition_ja_status") not in ("TRANSLATION_OF_OFFICIAL_UNREVIEWED", "REVIEWED"):
                errs.append("%s: definition_ja needs definition_ja_status" % t)
            if e.get("reading_ja") and e.get("reading_ja_status") not in READING_STATUSES:
                errs.append("%s: reading_ja needs reading_ja_status (one of %s); a reading is a reader aid, never a definition" % (t, ", ".join(READING_STATUSES)))
        else:
            if e.get("reading_ja"):
                errs.append("%s: UNVERIFIED_DEFINITION must not carry a reading_ja" % t)
            if e.get("definition_en") or e.get("definition_ja"):
                errs.append("%s: UNVERIFIED_DEFINITION must not carry a definition text" % t)
    for t in required:
        if t not in seen:
            errs.append("%s: required term missing" % t)
    return errs


def renderable(doc):
    """Entries a page may show as a definition. Unverified terms are excluded."""
    return [e for e in doc.get("entries") or [] if e.get("status") == VERIFIED and e.get("definition_en") and not validate_entry(e)]


def validate_entry(e):
    return validate({"schema_version": SCHEMA, "glossary_version": "x", "entries": [e]}, required=())
