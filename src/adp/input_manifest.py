"""Reproducible Input Manifest (adp-input-manifest/v1): rebuild the same Input Bundle after the temp workspace is gone.

The Input Bundle (adp-agentic-input/v1) lives in a temp directory and holds CHANGELOG line excerpts, so it is never committed. The manifest is the
public, text-free record that is enough to rebuild it: the commit-pinned official file (repository, path, commit SHA, blob SHA), the extraction
range and its hashes, the public release or tag metadata the bundle embeds, the generator identity and its fingerprint, the serialization
conditions and the ORIGINAL fetch metadata (fetched_at and transport values) that the bundle carries. The rebuild calls the real generator
(adp.agentic.build_analysis_input) with those fixed values and compares the result with `input_bundle_sha256`.

Rules kept here:
  - Nothing is guessed or searched. A rebuild either reproduces `input_bundle_sha256` or fails closed with a reason code.
  - `original_fetch` is what the first run recorded. It is never rewritten. A rebuild writes its own metadata into a separate report
    (`rebuilt_at`, status of the rebuild fetch); it never forges a fetch time.
  - Transport response hashes (the hash of a list page response) are kept apart from analysis target hashes (blob SHA, section hashes, release
    metadata content hash). The transport hash of a Release list page covers response bytes that include Release Notes bodies (out of licence);
    it is carried only because the bundle format embeds it, and it is NOT an identifier of the analysis input.
  - No CHANGELOG text, no API response and no credential is stored.
  - The output bindings (Agent A, Agent B, Integration input and output hashes) are checked against the files, never relaxed.
"""
import ast
import copy
import dataclasses
import hashlib
import inspect
import os
from urllib.parse import urlsplit

from . import agentic as AG
from . import analysis as AN
from . import collection as C
from . import dual as DU
from . import generator_contracts as GC
from . import inventory as INV
from . import pinning as PIN
from . import schema
from . import util
from .adapters import Candidate
from .util import canonical_json, iso, parse_iso, read_json, sha256_text, write_json

SCHEMA_VERSION = "adp-input-manifest/v1"
SCHEMA_FILE = "adp-input-manifest.schema.json"
GENERATOR_ID = "adp.agentic.build_analysis_input"
GENERATOR_VERSION = "adp-bundle-generator/1"
MANIFEST_SUFFIX = ".input-manifest.json"
TRANSPORT_NOTE = ("Hash of the HTTP list page response as received. Transport value only: it is carried because the bundle embeds it. "
                  "It is not an analysis target hash and never identifies an analysis input.")
WEB_GENERATOR_ID = "adp.kiro_web.build_entry_input"
WEB_GENERATOR_VERSION = "adp-kiro-entry-bundle-generator/1"
WEB_GENERATOR_FILE = "kiro_web.py"
WEB_GENERATOR_FUNCS = ("build_entry_input", "entry_key", "category_of")
WEB_META_BASIS = ("sha256 of the kiro.dev Markdown index or feed entry metadata (adp.kiro_web.make_candidate). Metadata only; the entry page "
                  "itself is identified by analysis_target.changelog content_sha256 and raw_file_sha256.")
RELEASE_META_BASIS = ("sha256 of canonical JSON of {tag_name, published_at, prerelease, draft, html_url} for a Release, or {name, commit} "
                      "for a tag. Metadata only; never a Release Notes body.")
SERIALIZATION = {
    "bundle_hash": "sha256(canonical_json(bundle)) = adp.agentic.input_sha256",
    "canonical_json": "json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(',', ':')), UTF-8",
    "file_text": "UTF-8 decode, CRLF and CR folded to LF, no other normalization before the generator reads lines (pinning.fetch_pinned_file)",
    "changelog_content_sha256": "sha256(adp.util.normalize_text(file text)): NFC, LF, no trailing spaces, at most one blank line in a row",
    "line_numbers": "1-based, equal to GitHub line numbers at the pinned commit",
    "section_sha256": "pinning.range_sha256 of the lines of the extraction range: non-blank lines, stripped, joined by LF",
    "timestamps": "UTC, YYYY-MM-DDTHH:MM:SSZ",
}
OUTPUT_KEYS = ("dual_run_id", "agent_a_output_sha256", "agent_b_output_sha256", "integration_input_sha256", "integration_output_sha256")
_GEN_FUNCS = (AG.build_analysis_input, AG.build_chunks, AG._units, AG._section, AG.status_line, AG.tag_only_classification, AG._src_ref,
              AG.pinned_changelog_candidate, AG.input_sha256, util.canonical_json, util.normalize_text, util.iso)


GENERATOR_FINGERPRINT_SCOPE = ("source text of the functions in _GEN_FUNCS and the listed constants only; helpers outside that list are not covered "
                               "and formatting or comment edits inside a listed function change it; the rebuild hash check is authoritative")


class ManifestError(ValueError):
    """Fail-closed refusal. `code` is a stable reason code, the message carries no CHANGELOG text."""

    def __init__(self, code, detail=""):
        self.code = code
        super().__init__("%s: %s" % (code, detail) if detail else code)


# ------------------------------------------------------------------------------------------------- generator identity

def generator_info():
    """Identity of the bundle generator. The fingerprint hashes the source text of the functions in _GEN_FUNCS plus the constants it lists
    (GENERATOR_FINGERPRINT_SCOPE). It is a change detector for those functions, not a proof that nothing else can alter a bundle: helpers
    outside _GEN_FUNCS are not covered, and a comment or whitespace edit inside a listed function changes it and refuses every stored manifest.
    The authoritative check is the rebuild: the bundle hash must be reproduced from the pinned commit and blob."""
    src = "\n".join(inspect.getsource(f) for f in _GEN_FUNCS)
    consts = {"INPUT_SCHEMA": AG.INPUT_SCHEMA, "PROMPT_VERSION": AG.PROMPT_VERSION, "MAX_CHUNK_CHARS": AG.MAX_CHUNK_CHARS,
              "MAX_INPUT_CHARS": AG.MAX_INPUT_CHARS, "MAX_CHUNKS": AG.MAX_CHUNKS, "MAX_INPUT_CHARS_CEILING": AG.MAX_INPUT_CHARS_CEILING,
              "MAX_CHUNKS_RAISED": AG.MAX_CHUNKS_RAISED, "STATUS_JA": dict(AN.STATUS_JA)}
    return {"id": GENERATOR_ID, "version": GENERATOR_VERSION, "fingerprint_sha256": sha256_text(src + canonical_json(consts)),
            "input_schema": AG.INPUT_SCHEMA, "prompt_version": AG.PROMPT_VERSION,
            "limits": {k: consts[k] for k in ("MAX_CHUNK_CHARS", "MAX_INPUT_CHARS", "MAX_CHUNKS", "MAX_INPUT_CHARS_CEILING", "MAX_CHUNKS_RAISED")}}


def integration_generator_info():
    """Identity of what shapes the Integration input besides the bundle and the A/B outputs. A change here changes integration_input_sha256."""
    body = {"schema": DU.INTEGRATION_INPUT_SCHEMA, "classes": list(DU.CLASSES), "requirements": list(DU.REQUIREMENTS),
            "semantic_checklist": DU.SEMANTIC_CHECKLIST, "prompt_version": AG.PROMPT_VERSION}
    return {"schema": DU.INTEGRATION_INPUT_SCHEMA, "fingerprint_sha256": sha256_text(canonical_json(body))}


# ------------------------------------------------------------------------------------------------- hashes of the manifest

def input_part(m):
    return {k: m[k] for k in ("identity", "analysis_target", "generator", "serialization", "bundle_inputs", "original_fetch",
                              "input_bundle_sha256")}


def input_manifest_sha256(m):
    return sha256_text(canonical_json(input_part(m)))


def manifest_sha256(m):
    return sha256_text(canonical_json({k: v for k, v in m.items() if k != "manifest_sha256"}))


def seal(m):
    """Set the two self hashes. They detect accidental or naive edits; they are not a signature (a forger who recomputes them is still
    stopped by the rebuild: the pinned file, its blob SHA and the bundle hash are checked against the official source)."""
    m["input_manifest_sha256"] = input_manifest_sha256(m)
    m["manifest_sha256"] = manifest_sha256(m)
    return m


# ------------------------------------------------------------------------------------------------- build

def _extraction(pf, version):
    lines = pf.text.split("\n")
    found = AG._section(pf.text, version)
    if not found:
        raise ManifestError("SECTION_NOT_FOUND", "no CHANGELOG section for %s at the pinned commit" % version)
    start, sec = found
    first, last = start + 1, start + len(sec)
    facts = INV.section_facts(pf.text, version)
    return lines, first, last, facts


def _stub_candidate(bi, changelog):
    c = bi["candidate"]
    return Candidate(c["update_id"], c["kind"], c["source_id"], c["canonical_key"], c["url"], c["title"], c["version"], c["published"],
                     c["content_sha256"], bi["transport"]["transport_response_sha256"], c["release_status"], c["origin"],
                     bi["transport"]["http_status"], commit_sha=changelog["commit_sha"] if c["kind"] == "tag" else None)


class _Collection:
    def __init__(self, block):
        self._block = block

    def collection_block(self):
        return copy.deepcopy(self._block)


def _generate(manifest, pf, reg, cfg, gate_cfg):
    """Run the real generator with the values fixed in the manifest. Returns the bundle."""
    bi, ch, of = manifest["bundle_inputs"], manifest["analysis_target"]["changelog"], manifest["original_fetch"]
    cand = _stub_candidate(bi, ch)
    m = C.MergedCandidate(cand, list(bi["source_ids"]))
    cl = Candidate("changelog-file", "file", ch["source_id"], "changelog", "", cfg.get("changelog_file", "CHANGELOG.md"), None, None,
                   "0" * 64, None, "unknown", ch["origin"], None)
    pf = dataclasses.replace(pf, http_status=ch["original_http_status"])  # original value of the first fetch; the rebuild fetch goes to the report
    cl_pinned = AG.pinned_changelog_candidate(cl, pf)
    pin = {"commit_sha": ch["commit_sha"], "tag": cand.version, "file": pf, "problem": None}
    return AG.build_analysis_input(m, copy.deepcopy(bi["plan_decision"]), reg, _Collection(bi["collection"]), parse_iso(of["fetched_at"]),
                                   cfg, gate_cfg, cl_pinned, False, bi["max_input_chars"], pin=pin, supplements=[])


def is_web_bundle(bundle):
    """True for the Input Bundle of a kiro.dev entry page (kiro_web.build_entry_input): pin_status WEB_PAGE, no commit and no blob."""
    return (bundle.get("provenance") or {}).get("pin_status") == "WEB_PAGE" and (bundle.get("changelog_section") or {}).get("source_kind") == "WEB"


def is_web_manifest(m):
    return (m.get("analysis_target") or {}).get("changelog", {}).get("source_kind") == "WEB"


def web_generator_info():
    """Identity of the entry-page bundle generator (adp.kiro_web.build_entry_input). Same scope rule as generator_info."""
    src = "\n".join([_module_function_source(WEB_GENERATOR_FILE, n) for n in WEB_GENERATOR_FUNCS] +
                    [inspect.getsource(f) for f in (AG.build_chunks, AG._units, AG.input_sha256, util.canonical_json, util.iso)])
    consts = {"INPUT_SCHEMA": AG.INPUT_SCHEMA, "PROMPT_VERSION": AG.PROMPT_VERSION, "MAX_CHUNK_CHARS": AG.MAX_CHUNK_CHARS,
              "MAX_INPUT_CHARS": AG.MAX_INPUT_CHARS, "MAX_CHUNKS": AG.MAX_CHUNKS, "MAX_INPUT_CHARS_CEILING": AG.MAX_INPUT_CHARS_CEILING,
              "MAX_CHUNKS_RAISED": AG.MAX_CHUNKS_RAISED}
    return {"id": WEB_GENERATOR_ID, "version": WEB_GENERATOR_VERSION, "fingerprint_sha256": sha256_text(src + canonical_json(consts)),
            "input_schema": AG.INPUT_SCHEMA, "prompt_version": AG.PROMPT_VERSION,
            "limits": {k: consts[k] for k in ("MAX_CHUNK_CHARS", "MAX_INPUT_CHARS", "MAX_CHUNKS", "MAX_INPUT_CHARS_CEILING", "MAX_CHUNKS_RAISED")}}


def _module_function_source(filename, name):
    """Source text of a top-level function of a module next to this one, read with ast (no import: the common modules never import a
    product adapter, see test_adp_phase2_production_isolation)."""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), filename)
    with open(path, encoding="utf-8") as f:
        text = f.read()
    for node in ast.parse(text).body:
        if isinstance(node, ast.FunctionDef) and node.name == name:
            return ast.get_source_segment(text, node)
    raise ManifestError("GENERATOR_VERSION_MISMATCH", "generator function %s not found" % name)


def _build_web_manifest(bundle, max_input_chars):
    """Manifest of the Input Bundle of a kiro.dev entry page. The page has no commit or blob, so the analysis target is the page itself: its URL, path,
    raw response hash and content hash (as recorded in the bundle at fetch time), the section range and the hash of the analyzed lines. No page text is
    stored. A rebuild is NOT supported (a page is not pinned to an immutable revision): rebuild_bundle refuses with REBUILD_NOT_SUPPORTED and a resume
    re-runs kiro-run instead. The bindings (bundle hash, A/B, Integration input and output) are checked exactly as for a tag bundle."""
    sec, cand = bundle["changelog_section"], bundle["candidate"]
    if not sec.get("found") or sec.get("truncated") or not sec.get("chunks") or sec.get("source_content_sha256") is None or not sec.get("path"):
        raise ManifestError("UNPINNED_BUNDLE", "the web bundle has no complete entry page section")
    refs = bundle["record_seed"]["source_references"]
    page = [r for r in refs if r.get("path") == sec["path"] and r["content_sha256"] == sec["source_content_sha256"]]
    meta_sids = [s for s in cand["source_ids"] if any(r["source_id"] == s and r.get("path") is None for r in refs)]
    if len(page) != 1 or not meta_sids:
        raise ManifestError("UNSUPPORTED_BUNDLE", "source references of the web bundle are incomplete")
    pr = page[0]
    r0 = next(r for r in refs if r["source_id"] == meta_sids[0] and r.get("path") is None)
    if any(r["retrieved_at"] != bundle["prepared_at"] for r in refs):
        raise ManifestError("UNSUPPORTED_BUNDLE", "retrieved_at differs from prepared_at")
    texts = [ln["text"] for ch in sec["chunks"] for ln in ch["lines"]]
    analyzed = PIN.range_sha256(texts)
    sr, ar = sec["section_range"], sec["analyzed_range"]
    m = {
        "schema_version": SCHEMA_VERSION,
        "identity": {"version": cand["version"] or bundle["update_id"], "update_id": bundle["update_id"], "package": bundle["package"],
                     "source_id": sec["source_id"], "repository": bundle["repository"]},
        "analysis_target": {
            "changelog": {
                "source_id": sec["source_id"], "source_kind": "WEB", "url": pr["url"], "repo": urlsplit(pr["url"]).hostname, "path": sec["path"],
                "commit_sha": None, "blob_sha": None, "raw_file_sha256": pr["raw_sha256"], "content_sha256": sec["source_content_sha256"],
                "origin": pr["origin"], "original_http_status": pr["http_status"],
                "extraction": {"section_range": {"first_line": sr["first_line"], "last_line": sr["last_line"]},
                               "analyzed_range": {"first_line": ar["first_line"], "last_line": ar["last_line"]},
                               "section_sha256": analyzed, "analyzed_range_sha256": analyzed, "inventory_section_sha256": analyzed,
                               "total_lines": sec["total_lines"], "nonblank_lines": sr["nonblank_lines"]}},
            "release_metadata": {"source_ids": list(meta_sids), "kind": cand["kind"], "content_sha256": cand["content_sha256"],
                                 "content_sha256_basis": WEB_META_BASIS}},
        "generator": web_generator_info(),
        "serialization": copy.deepcopy(SERIALIZATION),
        "bundle_inputs": {
            "candidate": {"update_id": bundle["update_id"], "kind": cand["kind"], "source_id": bundle["evidence_candidates"][0]["source_id"],
                          "canonical_key": cand["canonical_key"], "url": cand["url"], "title": cand["title"], "version": cand["version"],
                          "published": cand["published"], "content_sha256": cand["content_sha256"], "release_status": cand["release_status"],
                          "origin": r0["origin"]},
            "source_ids": list(cand["source_ids"]), "plan_decision": copy.deepcopy(bundle["plan_decision"]),
            "collection": copy.deepcopy(bundle["record_seed"]["collection"]), "max_input_chars": max_input_chars,
            "allowed_source_ids": list(bundle["allowed_source_ids"]), "quote_limit_chars": bundle["quote_limit_chars"],
            "transport": {"http_status": r0["http_status"], "transport_response_sha256": r0["raw_sha256"], "note": TRANSPORT_NOTE}},
        "original_fetch": {"fetched_at": bundle["prepared_at"],
                           "note": "Recorded at the first bundle build. Never rewritten. A kiro.dev entry page has no pinned revision: no rebuild."},
        "input_bundle_sha256": AG.input_sha256(bundle),
        "outputs": {k: None for k in OUTPUT_KEYS},
    }
    m["outputs"]["integration_generator"] = None
    return seal(m)


def budget_tail_problem(sec, max_input_chars):
    """None when a truncated CHANGELOG section may still get a manifest (manifest-build --allow-input-budget-tail): an explicit
    --max-input-chars was used, at least one chunk was read, and the only unread part is the INPUT_BUDGET tail that build_chunks reports.
    Otherwise the reason it may not."""
    if max_input_chars is None:
        return "an input budget tail is accepted only with an explicit --max-input-chars"
    rngs, ar, sr = sec.get("unanalyzed_ranges") or [], sec.get("analyzed_range"), sec.get("section_range")
    if not sec.get("chunks") or not ar or not sr or len(rngs) != 1 or rngs[0].get("reason") != "INPUT_BUDGET":
        return "the section is not one analyzed head plus one INPUT_BUDGET tail"
    if ar["first_line"] != sr["first_line"] or not ar["last_line"] < rngs[0]["first_line"] <= rngs[0]["last_line"] <= sr["last_line"]:
        return "the analyzed range is not the head of the section followed by the unanalyzed tail"
    return None


def build_manifest(bundle, pf, reg, cfg, gate_cfg, max_input_chars=None, allow_input_budget_tail=False):
    """Manifest of an existing bundle (`pf` is the PinnedFile read at the bundle's commit). The manifest is returned only when the real
    generator, fed with the manifest values alone, reproduces the bundle hash; otherwise ManifestError (nothing is persisted by this function).
    `max_input_chars` is the --max-input-chars used for the bundle (None: the default budget); the bundle does not record it.
    `allow_input_budget_tail` (WP10, a section longer than MAX_INPUT_CHARS_CEILING): accept a tag/release bundle whose section continues past
    the input budget (budget_tail_problem). The manifest then has an analyzed_range shorter than the section_range, both hashed from the
    pinned file, and the rebuild must still reproduce the bundle exactly; the bundle and the record keep the tail as an unanalyzed range.
    A kiro.dev entry page bundle (is_web_bundle, `pf` None) gets the text-free page manifest of _build_web_manifest instead."""
    if bundle.get("schema_version") == AG.INPUT_SCHEMA and not bundle.get("supplements") and is_web_bundle(bundle):
        return _build_web_manifest(bundle, max_input_chars)
    if bundle.get("schema_version") != AG.INPUT_SCHEMA or bundle.get("supplements"):
        raise ManifestError("UNSUPPORTED_BUNDLE", "only supplement-free %s bundles are supported" % AG.INPUT_SCHEMA)
    sec, cand = bundle["changelog_section"], bundle["candidate"]
    if not sec.get("found") or sec.get("commit_sha") is None or sec.get("blob_sha") is None:
        raise ManifestError("UNPINNED_BUNDLE", "the bundle has no complete commit-pinned CHANGELOG section")
    if sec.get("truncated"):
        why = budget_tail_problem(sec, max_input_chars) if allow_input_budget_tail else "the section does not fit the input budget"
        if why:
            raise ManifestError("UNPINNED_BUNDLE", "the bundle has no complete commit-pinned CHANGELOG section (%s)" % why)
    if (pf.commit_sha, pf.blob_sha, pf.path, pf.repo) != (sec["commit_sha"], sec["blob_sha"], sec["path"], sec["repo"]):
        raise ManifestError("PINNED_FILE_MISMATCH", "the fetched file is not the file the bundle names")
    refs = {r["source_id"]: r for r in bundle["record_seed"]["source_references"]}
    csid = sec["source_id"]
    meta_sids = [s for s in cand["source_ids"] if s in refs]
    if not meta_sids or csid not in refs:
        raise ManifestError("UNSUPPORTED_BUNDLE", "source references of the bundle are incomplete")
    r0, rc = refs[meta_sids[0]], refs[csid]
    if any((refs[s]["http_status"], refs[s]["raw_sha256"], refs[s]["origin"], refs[s]["retrieved_at"]) !=
           (r0["http_status"], r0["raw_sha256"], r0["origin"], r0["retrieved_at"]) for s in meta_sids):
        raise ManifestError("UNSUPPORTED_BUNDLE", "metadata references disagree")
    if r0["retrieved_at"] != bundle["prepared_at"] or rc["retrieved_at"] != bundle["prepared_at"]:
        raise ManifestError("UNSUPPORTED_BUNDLE", "retrieved_at differs from prepared_at")
    lines, first, last, facts = _extraction(pf, cand["version"])
    ar = sec["analyzed_range"]
    version = cand["version"]
    m = {
        "schema_version": SCHEMA_VERSION,
        "identity": {"version": version, "update_id": bundle["update_id"], "package": bundle["package"], "source_id": csid,
                     "repository": sec["repo"]},
        "analysis_target": {
            "changelog": {
                "source_id": csid, "repo": sec["repo"], "path": sec["path"], "commit_sha": sec["commit_sha"], "blob_sha": sec["blob_sha"],
                "raw_file_sha256": pf.raw_sha256, "content_sha256": sec["source_content_sha256"], "origin": rc["origin"],
                "original_http_status": rc["http_status"],
                "extraction": {"section_range": {"first_line": first, "last_line": last},
                               "analyzed_range": {"first_line": ar["first_line"], "last_line": ar["last_line"]},
                               "section_sha256": PIN.range_sha256(lines[first - 1:last]),
                               "analyzed_range_sha256": PIN.range_sha256(lines[ar["first_line"] - 1:ar["last_line"]]),
                               "inventory_section_sha256": facts["section_sha256"], "total_lines": sec["total_lines"],
                               "nonblank_lines": sec["section_range"]["nonblank_lines"]}},
            "release_metadata": {"source_ids": list(meta_sids), "kind": cand["kind"], "content_sha256": cand["content_sha256"],
                                 "content_sha256_basis": RELEASE_META_BASIS}},
        "generator": generator_info(),
        "serialization": copy.deepcopy(SERIALIZATION),
        "bundle_inputs": {
            "candidate": {"update_id": bundle["update_id"], "kind": cand["kind"], "source_id": bundle["evidence_candidates"][0]["source_id"],
                          "canonical_key": cand["canonical_key"], "url": cand["url"], "title": cand["title"], "version": version,
                          "published": cand["published"], "content_sha256": cand["content_sha256"], "release_status": cand["release_status"],
                          "origin": r0["origin"]},
            "source_ids": list(cand["source_ids"]), "plan_decision": copy.deepcopy(bundle["plan_decision"]),
            "collection": copy.deepcopy(bundle["record_seed"]["collection"]), "max_input_chars": max_input_chars,
            "allowed_source_ids": list(bundle["allowed_source_ids"]), "quote_limit_chars": bundle["quote_limit_chars"],
            "transport": {"http_status": r0["http_status"], "transport_response_sha256": r0["raw_sha256"], "note": TRANSPORT_NOTE}},
        "original_fetch": {"fetched_at": bundle["prepared_at"],
                           "note": "Recorded at the first bundle build. Never rewritten; a rebuild reports its own times separately."},
        "input_bundle_sha256": AG.input_sha256(bundle),
        "outputs": {k: None for k in OUTPUT_KEYS},
    }
    m["outputs"]["integration_generator"] = None
    seal(m)
    rebuilt = _generate(m, pf, reg, cfg, gate_cfg)
    if AG.input_sha256(rebuilt) != m["input_bundle_sha256"]:
        raise ManifestError("NOT_REPRODUCIBLE", "the generator with the manifest values does not reproduce the bundle hash; no manifest is issued")
    return m


# ------------------------------------------------------------------------------------------------- verify

def verify_manifest(m, check_generator=True):
    """Offline checks of the manifest itself. Returns a list of (code, detail); empty means consistent. Does not touch the network."""
    if not isinstance(m, dict):
        return [("MANIFEST_SCHEMA", "not an object")]
    errs = [("MANIFEST_SCHEMA", e) for e in schema.validate(m, SCHEMA_FILE)]
    if errs:
        return errs[:10]
    if m["input_manifest_sha256"] != input_manifest_sha256(m):
        errs.append(("MANIFEST_TAMPERED", "input_manifest_sha256 does not match the input part"))
    if m["manifest_sha256"] != manifest_sha256(m):
        errs.append(("MANIFEST_TAMPERED", "manifest_sha256 does not match the content"))
    ch, kind = m["analysis_target"]["changelog"], m["analysis_target"]["release_metadata"]["kind"]
    if is_web_manifest(m):
        if ch["commit_sha"] is not None or ch["blob_sha"] is not None or not ch.get("url") or kind not in ("changelog", "blog"):
            errs.append(("MANIFEST_SCHEMA", "a web entry manifest has a url, no commit and no blob, and an entry kind"))
    elif ch["commit_sha"] is None or ch["blob_sha"] is None or kind not in ("release", "tag") or "url" in ch:
        errs.append(("MANIFEST_SCHEMA", "a CHANGELOG manifest needs the pinned commit and blob SHA and a release or tag kind"))
    if check_generator:
        errs += verify_generator(m)
    return errs


def verify_generator(m):
    cur, g = (web_generator_info() if is_web_manifest(m) else generator_info()), m["generator"]
    errs = []
    for k in ("id", "version", "fingerprint_sha256", "input_schema", "prompt_version", "limits"):
        if g.get(k) != cur[k]:
            errs.append(("GENERATOR_VERSION_MISMATCH", "%s differs from the current generator" % k))
    if m["serialization"] != SERIALIZATION:
        errs.append(("SERIALIZATION_MISMATCH", "serialization conditions differ from the current ones"))
    return errs


def _fail(errs):
    if errs:
        raise ManifestError(errs[0][0], "; ".join("%s" % d for _, d in errs[:3]))


def fetch_pinned(manifest, client, reg, cfg):
    """Read the pinned file named by the manifest through the registry-scoped Contents API (commit and blob SHA are mandatory)."""
    ch = manifest["analysis_target"]["changelog"]
    try:
        return PIN.fetch_pinned_file(client, reg.get(ch["source_id"]), ch["repo"], ch["path"], ch["commit_sha"],
                                     cfg.get("supplement_path_prefixes", []), cfg.get("supplement_paths", []))
    except PIN.PinError as e:
        raise ManifestError("PINNED_FETCH_REFUSED", str(e)[:120])


def check_pinned(manifest, pf):
    """Compare the fetched file and the extraction with the manifest. Raises ManifestError with a specific code."""
    ch = manifest["analysis_target"]["changelog"]
    if pf.commit_sha != ch["commit_sha"] or (pf.repo, pf.path) != (ch["repo"], ch["path"]):
        raise ManifestError("COMMIT_MISMATCH", "the file was not read at the commit, repository and path of the manifest")
    if pf.blob_sha != ch["blob_sha"]:
        raise ManifestError("BLOB_SHA_MISMATCH", "blob SHA at the pinned commit differs from the manifest")
    if pf.raw_sha256 != ch["raw_file_sha256"]:
        raise ManifestError("BLOB_SHA_MISMATCH", "raw file hash differs from the manifest")
    ex = ch["extraction"]
    lines, first, last, facts = _extraction(pf, manifest["identity"]["version"])
    if {"first_line": first, "last_line": last} != ex["section_range"]:
        raise ManifestError("EXTRACTION_RANGE_MISMATCH", "section range is %d-%d, the manifest says %s-%s" % (
            first, last, ex["section_range"]["first_line"], ex["section_range"]["last_line"]))
    if PIN.range_sha256(lines[first - 1:last]) != ex["section_sha256"] or facts["section_sha256"] != ex["inventory_section_sha256"]:
        raise ManifestError("SECTION_HASH_MISMATCH", "section hash differs from the manifest")
    ar = ex["analyzed_range"]
    if PIN.range_sha256(lines[ar["first_line"] - 1:ar["last_line"]]) != ex["analyzed_range_sha256"]:
        raise ManifestError("SECTION_HASH_MISMATCH", "analyzed range hash differs from the manifest")


def rebuild_bundle(manifest, client, reg, cfg, gate_cfg, now=None):
    """(bundle, report). Re-fetches the pinned file, verifies commit, blob SHA, range, section hash and generator, rebuilds with the manifest's
    fixed original runtime values and requires the bundle hash to equal `input_bundle_sha256`. Any difference raises ManifestError.
    The report holds the rebuild's own metadata; the manifest's original fetch metadata is not touched."""
    _fail(verify_manifest(manifest))
    if is_web_manifest(manifest):
        raise ManifestError("REBUILD_NOT_SUPPORTED", "a kiro.dev entry page has no pinned revision; run kiro-run again for this entry")
    pf = fetch_pinned(manifest, client, reg, cfg)
    check_pinned(manifest, pf)
    bundle = _generate(manifest, pf, reg, cfg, gate_cfg)
    got = AG.input_sha256(bundle)
    if got != manifest["input_bundle_sha256"]:
        raise ManifestError("INPUT_BUNDLE_HASH_MISMATCH", "rebuilt %s differs from the manifest %s" % (got[:12], manifest["input_bundle_sha256"][:12]))
    now = now or util.utc_now()
    report = {"schema_version": "adp-input-rebuild-report/v1", "update_id": manifest["identity"]["update_id"],
              "version": manifest["identity"]["version"], "result": "MATCH", "rebuilt_input_bundle_sha256": got,
              "manifest_input_bundle_sha256": manifest["input_bundle_sha256"], "manifest_sha256": manifest["manifest_sha256"],
              "rebuild": {"rebuilt_at": iso(now), "source": "live official source via the registry-scoped Contents API at the pinned commit",
                          "rebuild_fetch_http_status": pf.http_status, "blob_sha_verified": pf.blob_sha,
                          "rebuild_fetch_transport_sha256": pf.raw_sha256},
              "original_fetch_preserved": copy.deepcopy(manifest["original_fetch"]),
              "note": "rebuilt_at and the rebuild fetch are NOT the original fetch time; the bundle carries the original fetched_at from the manifest."}
    return bundle, report


# ------------------------------------------------------------------------------------------------- output bindings

def manifest_path(directory, update_id):
    return os.path.join(directory, update_id + MANIFEST_SUFFIX)


def bind_outputs(manifest, out_dir):
    """Copy of the manifest with the Agent A/B, Integration input and Integration output hashes read from a dual run directory. The input part
    (and so input_manifest_sha256) stays the same. Raises ManifestError when the directory does not belong to this manifest."""
    uid = manifest["identity"]["update_id"]
    man = DU.load_manifest(out_dir)
    upd = man["updates"].get(uid)
    if upd is None or upd["input_sha256"] != manifest["input_bundle_sha256"]:
        raise ManifestError("INPUT_BUNDLE_HASH_MISMATCH", "the dual run does not hold this bundle hash")
    outs = {}
    for role, key in (("A", "agent_a_output_sha256"), ("B", "agent_b_output_sha256"), ("INTEGRATION", "integration_output_sha256")):
        reg_ = man["runs"][role]["outputs"].get(uid)
        if reg_ is None:
            raise ManifestError("OUTPUT_NOT_REGISTERED", "%s output of %s is not registered" % (role, uid))
        p = os.path.join(out_dir, DU.ROLE_DIR[role], uid + ".json")
        if DU.output_sha256(read_json(p)) != reg_["output_sha256"]:
            raise ManifestError("OUTPUT_HASH_MISMATCH", "%s output file differs from the registered hash" % role)
        outs[key] = reg_["output_sha256"]
    ip = os.path.join(out_dir, "integration-input", uid + ".json")
    outs["integration_input_sha256"] = DU.integration_input_sha256(read_json(ip))
    m = copy.deepcopy(manifest)
    m["outputs"] = {"dual_run_id": man["dual_run_id"], **outs, "integration_generator": integration_generator_info()}
    return seal(m)


def verify_bindings(manifest, out_dir, allow_legacy=False):
    """Offline check that the dual run directory still holds exactly what the manifest bound: the bundle, the A and B outputs, the
    Integration input (recomputed from the bundle and the two outputs) and the Integration output. Returns [(code, detail)].
    The Integration input is rebuilt under the contract of the registered generator generation the manifest names (adp.generator_contracts):
    the CURRENT one by default (new analyses). With allow_legacy=True a registered LEGACY generation is also accepted, which verifies an old
    artifact by its generation-time contract. An unregistered generator fingerprint is always refused; no hash comparison is relaxed."""
    errs = []
    uid, o = manifest["identity"]["update_id"], manifest["outputs"]
    if any(o.get(k) is None for k in OUTPUT_KEYS):
        return [("OUTPUTS_NOT_BOUND", "the manifest has no output hashes yet (run manifest-bind after the Integration run)")]
    try:
        bundle = read_json(os.path.join(out_dir, "analysis-input", uid + ".json"))
        man = DU.load_manifest(out_dir)
    except (OSError, ValueError, DU.DualError) as e:
        return [("DUAL_RUN_UNREADABLE", str(e)[:100])]
    if AG.input_sha256(bundle) != manifest["input_bundle_sha256"]:
        errs.append(("INPUT_BUNDLE_HASH_MISMATCH", "the bundle in analysis-input differs from the manifest"))
    if (man["updates"].get(uid) or {}).get("input_sha256") != manifest["input_bundle_sha256"]:
        errs.append(("INPUT_BUNDLE_HASH_MISMATCH", "the dual run manifest holds another bundle hash"))
    if man["dual_run_id"] != o["dual_run_id"]:
        errs.append(("DUAL_RUN_MISMATCH", "dual_run_id differs from the manifest"))
    files = {}
    for role, key in (("A", "agent_a_output_sha256"), ("B", "agent_b_output_sha256"), ("INTEGRATION", "integration_output_sha256")):
        try:
            files[role] = read_json(os.path.join(out_dir, DU.ROLE_DIR[role], uid + ".json"))
        except (OSError, ValueError):
            errs.append(("OUTPUT_MISSING", "%s output is missing or unreadable" % role))
            continue
        if DU.output_sha256(files[role]) != o[key]:
            errs.append(("OUTPUT_HASH_MISMATCH", "%s output differs from the hash in the manifest (swapped or changed)" % role))
    if "A" in files and "B" in files and not errs:
        try:
            params = GC.contract_params(GC.resolve_integration((o.get("integration_generator") or {}).get("fingerprint_sha256"), allow_legacy))
        except GC.ContractError:
            params = {}  # refused below; the hash is still compared with the current contract so that no problem is hidden
        inp, ierrs = DU.build_integration_input(out_dir, uid, bundle, man, **params)
        if ierrs:
            errs.append(("INTEGRATION_INPUT_UNBUILDABLE", "; ".join(ierrs[:3])))
        elif DU.integration_input_sha256(inp) != o["integration_input_sha256"]:
            errs.append(("INTEGRATION_INPUT_HASH_MISMATCH", "the Integration input rebuilt from the bundle and the A/B outputs differs from the manifest"))
        integ = files.get("INTEGRATION")
        if isinstance(integ, dict) and integ.get("integration_input_sha256") != o["integration_input_sha256"]:
            errs.append(("INTEGRATION_INPUT_HASH_MISMATCH", "the Integration output names another Integration input hash"))
    try:
        entry = GC.resolve_integration((o.get("integration_generator") or {}).get("fingerprint_sha256"), allow_legacy)
        if o["integration_generator"] != {"schema": entry["integration_input_schema"], "fingerprint_sha256": entry["integration_fingerprint_sha256"]}:
            raise GC.ContractError("UNKNOWN_GENERATOR", "recorded generator identity differs from its registry entry")
        GC.contract_params(entry)  # a LEGACY contract must be reproducible from this code, a CURRENT one must equal the code
        if entry["status"] == GC.CURRENT and o["integration_generator"] != integration_generator_info():
            raise GC.ContractError("CONTRACT_REGISTRY_STALE", "the current code does not compute the registered fingerprint")
    except GC.ContractError as e:
        errs.append(("INTEGRATION_GENERATOR_MISMATCH", "%s: a new Integration run is needed unless the generation is registered and verified by its own contract" % e))
    return errs


def require_manifests_by_update(manifest_dir, out_dir, allow_legacy=False):
    """{update_id: [problem, ...]} for every update of a dual run directory: a valid, bound, verified manifest must exist. Used by dual-ingest
    and backfill-complete for new analyses. It adds a requirement; every existing hash check stays as it is."""
    try:
        man = DU.load_manifest(out_dir)
    except (DU.DualError, OSError, ValueError) as e:
        return {"*": ["dual manifest unreadable: %s" % str(e)[:80]]}
    probs = {}
    for uid in man["updates"]:
        p = manifest_path(manifest_dir, uid)
        try:
            m = read_json(p)
        except (OSError, ValueError):
            probs[uid] = ["input manifest missing or unreadable (%s)" % os.path.basename(p)]
            continue
        errs = verify_manifest(m)
        if not errs:
            errs = verify_bindings(m, out_dir, allow_legacy)
        if not errs and m["identity"]["update_id"] != uid:
            errs = [("MANIFEST_IDENTITY", "manifest names another update")]
        if errs:
            probs[uid] = ["input manifest %s: %s" % (c, d) for c, d in errs[:5]]
    return probs


def require_manifests(manifest_dir, out_dir):
    """Flat list of problems (strings) of require_manifests_by_update."""
    return ["%s: %s" % (u, p) for u, ps in sorted(require_manifests_by_update(manifest_dir, out_dir).items()) for p in ps]
