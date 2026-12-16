"""Generator contract registry: which generator generation shaped an artifact, and what the current publication standard is.

Two questions are kept apart:

  1. Generation-time contract: was an old artifact (bundle, Integration input) produced under a contract that is known, pinned to a fixed git
     commit and still reproducible? The registry lists every known generation with its fingerprints. A stored manifest is verified against the
     entry it NAMES (by fingerprint). An unknown fingerprint is rejected. No stored hash is rewritten and no hash check is relaxed: the
     Integration input is rebuilt from the bundle and the A/B outputs under the registered contract and must equal the bound hash exactly.
  2. Current publication quality: every candidate is judged by the latest Quality Gate (full content review) and the Publication Gate. An
     older Quality Gate, or a gate with content review off, is refused (`require_latest_quality_gate`).

New analyses use the CURRENT generation only (the strict path of adp.input_manifest.require_manifests_by_update). Legacy generations are
accepted only when a caller asks for generation-time verification explicitly. The registry is data about the code: a test pins that the
CURRENT entry equals what the code computes now, so a change of dual.REQUIREMENTS without a new generation entry is detected.
"""
import contextlib
import copy
import json
import os
import threading

from . import agentic as AG
from . import dual as DU
from . import gate as G
from . import quality as Q
from .util import canonical_json, sha256_text

LATEST_QUALITY_GATE = {"gate_version": "adp-gate/2", "content_review": True}
LEGACY, CURRENT = "LEGACY", "CURRENT"
# Requirements appended after generation 1 (content improvement WP3, commit 8cb990d). Generation 1 is the list without them.
_GEN2_ADDED_REQUIREMENTS = 7

GENERATIONS = (
    {"generation": "integration-gen-1", "status": LEGACY, "commit": "4fbc8eff081003f20a3dd9c581dcfa27e176123f",
     "integration_input_schema": "adp-dual-integration-input/v1", "prompt_version": "agentic-analysis-prompt/v3",
     "integration_fingerprint_sha256": "079813d4f9d2379b8fe9fe315088b91af42d5b168d4751057a4631ea7a999fde",
     "requirements": "REQUIREMENTS without the last %d entries" % _GEN2_ADDED_REQUIREMENTS, "complexity_section": False,
     "note": "Integration generator of the 27 analyzed records ingested before the content improvement task."},
    {"generation": "integration-gen-2", "status": CURRENT, "commit": "8cb990d77084d521d97fec98ea6fd619af755427",
     "integration_input_schema": "adp-dual-integration-input/v1", "prompt_version": "agentic-analysis-prompt/v3",
     "integration_fingerprint_sha256": "43e869dd36f4604fac93ae7ac45b21e64ff6dd750431f9b98fb19f5c524e5296",
     "requirements": "REQUIREMENTS as in the current code", "complexity_section": True,
     "note": "Evidence-first requirements and the complexity-aware change unit worksheet (FEAT-004)."},
)
# The bundle generator (adp.input_manifest.generator_info) has one generation so far; its fingerprint is pinned here so that a change of
# the bundle generator without a registry entry is detected.
BUNDLE_GENERATIONS = (
    {"generation": "bundle-gen-1", "status": CURRENT, "commit": "4fbc8eff081003f20a3dd9c581dcfa27e176123f",
     "id": "adp.agentic.build_analysis_input", "version": "adp-bundle-generator/1",
     "fingerprint_sha256": "ed89a8c7d14e4ceced53010d5d87a81dd787836911e15608464eec4bc31ea33e"},
)


class ContractError(ValueError):
    def __init__(self, code, detail=""):
        self.code = code
        super().__init__("%s: %s" % (code, detail) if detail else code)


def integration_fingerprint(requirements, checklist=None):
    body = {"schema": DU.INTEGRATION_INPUT_SCHEMA, "classes": list(DU.CLASSES), "requirements": list(requirements),
            "semantic_checklist": DU.SEMANTIC_CHECKLIST if checklist is None else checklist, "prompt_version": AG.PROMPT_VERSION}
    return sha256_text(canonical_json(body))


def lookup_integration(fingerprint):
    for g in GENERATIONS:
        if g["integration_fingerprint_sha256"] == fingerprint:
            return g
    return None


def current_integration():
    """The CURRENT entry, after checking that the code still computes exactly its pinned fingerprint."""
    cur = [g for g in GENERATIONS if g["status"] == CURRENT]
    if len(cur) != 1:
        raise ContractError("CONTRACT_REGISTRY_INVALID", "exactly one CURRENT integration generation is required")
    if integration_fingerprint(DU.REQUIREMENTS) != cur[0]["integration_fingerprint_sha256"]:
        raise ContractError("CONTRACT_REGISTRY_STALE", "dual.REQUIREMENTS or the checklist changed without a new registry generation")
    return cur[0]


def contract_params(entry):
    """Keyword arguments for adp.dual.build_integration_input that rebuild an Integration input under the entry's contract. The requirements
    of a LEGACY entry must reproduce its pinned fingerprint, otherwise the contract is not reproducible from this code and is refused."""
    if entry["status"] == CURRENT:
        current_integration()
        return {}
    reqs = list(DU.REQUIREMENTS[:-_GEN2_ADDED_REQUIREMENTS])
    if integration_fingerprint(reqs) != entry["integration_fingerprint_sha256"]:
        raise ContractError("CONTRACT_NOT_REPRODUCIBLE", "%s: the pinned requirements are not reproducible from this code" % entry["generation"])
    return {"contract": {"requirements": reqs, "semantic_checklist": copy.deepcopy(DU.SEMANTIC_CHECKLIST), "complexity_section": entry["complexity_section"]}}


def resolve_integration(bound_fingerprint, allow_legacy):
    """The registry entry for the fingerprint bound in a manifest. Unknown fingerprint: refused. LEGACY entry without allow_legacy: refused
    (the strict path used for new analyses)."""
    e = lookup_integration(bound_fingerprint)
    if e is None:
        raise ContractError("UNKNOWN_GENERATOR", "integration generator fingerprint %s is not registered" % str(bound_fingerprint)[:12])
    if e["status"] != CURRENT and not allow_legacy:
        raise ContractError("LEGACY_GENERATOR_NOT_ALLOWED", "%s is a legacy generation; new analyses use %s" % (e["generation"], current_integration()["generation"]))
    return e


def bundle_generation(info):
    """Registry entry of the bundle generator described by `info` (adp.input_manifest.generator_info form), or None."""
    for g in BUNDLE_GENERATIONS:
        if (g["id"], g["version"], g["fingerprint_sha256"]) == (info.get("id"), info.get("version"), info.get("fingerprint_sha256")):
            return g
    return None


def quality_gate_ruleset_sha256():
    """Hash of what makes the Quality Gate the latest one: version, default severities, locked checks and the content rules."""
    return sha256_text(canonical_json({"gate_version": G.GATE_VERSION, "severity": G.DEFAULT_SEVERITY, "locked_block": sorted(G.LOCKED_BLOCK),
                                       "content_rules": {k: list(v) for k, v in sorted(Q.CONTENT_RULES.items())},
                                       "default_content_review": G.DEFAULT_CONFIG["content_review"]}))


def require_latest_quality_gate(gate_version=None, content_review=True, ruleset_sha256=None):
    """Publication candidates get the latest Quality Gate. Refuses a different gate version, a gate with content review off and a rule set
    hash other than the one of this code. Raises ContractError; returns the latest descriptor otherwise."""
    if gate_version is not None and gate_version != G.GATE_VERSION:
        raise ContractError("QUALITY_GATE_DOWNGRADE", "gate version %s is not the latest %s" % (gate_version, G.GATE_VERSION))
    if not content_review:
        raise ContractError("QUALITY_GATE_DOWNGRADE", "content review is off; a publication candidate needs the latest content review")
    if ruleset_sha256 is not None and ruleset_sha256 != quality_gate_ruleset_sha256():
        raise ContractError("QUALITY_GATE_DOWNGRADE", "the gate rule set is not the latest one")
    return {"gate_version": G.GATE_VERSION, "content_review": True, "ruleset_sha256": quality_gate_ruleset_sha256()}


# --- Publication contract generations (Phase 1.1) ---------------------------------------------------------------------------------
# Separate from the generator generations above: this one says which publication standard a record is judged by when the Publication
# Gate (adp.publish_check.check_published) looks at it.
#   publication-contract/1  The standard under which the 34 records in data/ were approved (before Phase 1.1). PHASE11_RULES did not exist.
#                           It applies ONLY to the exact revisions pinned in `legacy_approved_revisions.json` (update_id, content_sha256 and
#                           approved_review_digest). It is a closed list: nothing can be added by editing a record.
#   publication-contract/2  PHASE11_RULES BLOCK findings are publication errors. Every revision that is not pinned, every new article and every
#                           candidate is judged by it.
# An approval of a revision under contract 1 is NOT proof that the revision conforms to contract 2: it only records that a human accepted that
# exact revision under the older standard. It is honored for that exact revision and for no other (the marker digests bind it).
PUBLICATION_CONTRACT_LEGACY = "adp-publication-contract/1"
PUBLICATION_CONTRACT_CURRENT = "adp-publication-contract/2"
LEGACY_REVISIONS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "legacy_approved_revisions.json")
# The pinned PHASE11_RULES: ids and severities. A test and `phase11_ruleset_sha256` make a weakened or removed rule visible.
PINNED_PHASE11_RULES = {
    "MISSING_LANGUAGE_FIELD": "BLOCK", "UNINTENDED_LANGUAGE_FALLBACK": "BLOCK", "INVALID_CLASSIFICATION": "BLOCK",
    "SUMMARY_REFERENCE_MISMATCH": "BLOCK", "SOURCE_SCOPE_VIOLATION": "BLOCK", "UNAPPROVED_SOURCE_USE": "BLOCK", "EVIDENCE_MUTATED": "BLOCK",
    "AWS_IMPACT_CLASS_MISMATCH": "REVIEW",
}


def phase11_ruleset_sha256():
    return sha256_text(canonical_json({"contract": PUBLICATION_CONTRACT_CURRENT, "phase11_rules": dict(sorted(Q.PHASE11_RULES.items()))}))


def require_phase11_rules_unweakened():
    """Raises ContractError when PHASE11_RULES differs from the pinned ids and severities (a rule removed, added or downgraded needs a new
    contract generation, not an edit)."""
    if dict(Q.PHASE11_RULES) != PINNED_PHASE11_RULES:
        raise ContractError("PHASE11_RULES_CHANGED", "PHASE11_RULES differs from the pinned rule set of %s" % PUBLICATION_CONTRACT_CURRENT)
    return phase11_ruleset_sha256()


def load_legacy_revisions(path=None):
    """{(update_id, content_sha256, approved_review_digest)} of the revisions approved under publication-contract/1. Missing file: empty set."""
    try:
        with open(path or LEGACY_REVISIONS_PATH, encoding="utf-8") as f:
            doc = json.load(f)
    except FileNotFoundError:
        return set()
    if doc.get("contract") != PUBLICATION_CONTRACT_LEGACY:
        raise ContractError("LEGACY_REVISIONS_INVALID", "unexpected contract in the legacy revision list")
    return {(r["update_id"], r["content_sha256"], r["approved_review_digest"]) for r in doc.get("revisions", [])}


# --- Prompt contract generations (final closure WP4) ------------------------------------------------------------------------------
# The wire identifier (adp.agentic.PROMPT_VERSION, stamped into bundles, outputs and records) is agentic-analysis-prompt/v3. Phase 1.1 appended
# section S to the instructions and two optional fields to the output schema: a semantic change. Bumping the wire identifier to v4 was checked
# and NOT done here, because in this code the identifier is also (1) the strict-mode switch (`bundle["prompt_version"] == PROMPT_VERSION` in
# adp.agentic and adp.dual, `Q.STRICT_PROMPT` in the Gate): every stored v3 bundle and record would fall to the looser legacy path, which opens
# the bypass this contract must prevent; (2) part of the pinned bundle and integration fingerprints above (bundle-gen-1, integration-gen-2) that
# committed evidence verifies against; (3) pinned by the Phase 2 golden tests. See docs/design/phase-1.1/content-quality-hardening/final-closure/
# prompt-contract-version.md. The semantic generations are registered here instead, bound to the bytes of the instruction text, the run prompt
# and the output schema. A text change without a new entry is detected by a test. Old evidence names the old generation and is not rewritten.
PROMPT_CONTRACTS = (
    {"generation": "prompt-contract-v3", "status": LEGACY, "prompt_version": "agentic-analysis-prompt/v3", "commit": "e2aea21c420b76867e6718f86115508d95a11359",
     "instructions_sha256": "f3717b5718f941a3fd6e129e9d8638baa08231e8084d8c5ca5f091beea157f06",
     "run_prompt_sha256": "46d6077b1c428dd292777fd1ea69f332159f03c79c40bea5bc0c63367e19c5d1",
     "output_schema_sha256": "933745eeabe086babb2e2078828277756ec39f15b2334aced550e574ea691f04",
     "publication_contract": PUBLICATION_CONTRACT_LEGACY,
     "note": "Instructions A to R as approved in Phase 1. The 34 approved records and their evidence were produced under it."},
    {"generation": "prompt-contract-v3-s", "status": LEGACY, "prompt_version": "agentic-analysis-prompt/v3", "commit": None,
     "instructions_sha256": "d6e3fee37a5262a48e50439685486221eebb266e591243573f4194b78b8ffd9e",
     "run_prompt_sha256": "cc1ca51893852c0e65a169a9754a160ebffd514f490cdf77ed057cee6ef61e9e",
     "output_schema_sha256": "58f730e21e54bc1b02f6e96ad423cd5e07b16ae44232e7e241e7c5835f187c87",
     "publication_contract": PUBLICATION_CONTRACT_CURRENT,
     "note": "Phase 1.1: section S appended (additive), basis_i18n and aws_impact_class optional in the schema. Applies to every new and correction "
             "candidate through adp.candidate_gate. Candidate for the wire identifier v4 once the human reviewer accepts the migration plan."},
    {"generation": "prompt-contract-v3-t", "status": LEGACY, "prompt_version": "agentic-analysis-prompt/v3", "commit": None,
     "instructions_sha256": "d6e3fee37a5262a48e50439685486221eebb266e591243573f4194b78b8ffd9e",
     "run_prompt_sha256": "d6d5d3eb652c7e3b631e1631455c55a7e368c99f50951badaeeda1e25cf4b89d",
     "output_schema_sha256": "58f730e21e54bc1b02f6e96ad423cd5e07b16ae44232e7e241e7c5835f187c87",
     "publication_contract": PUBLICATION_CONTRACT_CURRENT,
     "note": "OPS Hotfix (PR #20): the scheduled run prompt and both scheduled task definitions changed (session cap enforced by the code through "
             "--scheduled-definition, run-targets-verify, TARGET_SHA). Instructions and output schema are those of prompt-contract-v3-s. The wire "
             "identifier stays agentic-analysis-prompt/v3 (Option A)."},
    {"generation": "prompt-contract-v3-u", "status": CURRENT, "prompt_version": "agentic-analysis-prompt/v3", "commit": None,
     "instructions_sha256": "d6e3fee37a5262a48e50439685486221eebb266e591243573f4194b78b8ffd9e",
     "run_prompt_sha256": "45c23bf9ef0dc04ea71cf6c03a248674e04881c3e5195454b789c54ceceb6a1e",
     "output_schema_sha256": "58f730e21e54bc1b02f6e96ad423cd5e07b16ae44232e7e241e7c5835f187c87",
     "publication_contract": PUBLICATION_CONTRACT_CURRENT,
     "note": "Phase 1.1 final defect closure (C1): run-targets-verify issues a verification receipt, run-receipt-check is a pre-run step, and the "
             "later stages of a bound run directory refuse a missing or invalid receipt. The run prompt and both scheduled task definitions changed. "
             "Instructions and output schema are those of prompt-contract-v3-s and v3-t. The wire identifier stays agentic-analysis-prompt/v3 (Option A)."},
)
PROMPT_CONTRACT_FILES = {"instructions_sha256": "docs/ops/agentic-analysis-instructions.md", "run_prompt_sha256": "docs/ops/scheduled-tasks/run-prompt.md",
                         "output_schema_sha256": "schemas/agentic-analysis.schema.json"}


# Architecture simplification (Option B): the CURRENT entry above is a frozen stamp label (wire id v3 kept). Its three hashes identify the stamp that
# existing candidates and new analyses carry; they are NOT compared with the files on disk, so a prompt edit never needs a new generation. Old
# generations stay readable (stamp_problem, verify_historical_generation against git). No generation per prompt edit is created any more.
# Scheduled task definition hashes of the LEGACY generations only (read-only history, used by verify_historical_generation against the pinned
# commit, never against the disk). The CURRENT generation has no definition pin: editing a definition needs no new generation.
SCHEDULED_DEFINITION_PINS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "scheduled_definition_pins.json")


def _load_pin_file():
    with open(SCHEDULED_DEFINITION_PINS_PATH, encoding="utf-8") as f:
        return json.load(f)


SCHEDULED_DEFINITION_PINS = _load_pin_file()["generations"]  # {generation: {relative path: content sha256}}
_HISTORICAL_BLOBS = _load_pin_file()["historical_blobs"]  # {generation: {relative path: git blob sha at the pinned commit}}
# CURRENT -> LEGACY transition of prompt-contract-v3-s (a distinct record; the entry above keeps its hashes). prompt-contract-v3-s was the
# CURRENT generation in PR #19 (34fbe617). Its run prompt was changed by the OPS Hotfix (PR #20), so it no longer matches the disk. Its
# bytes are pinned by git blob SHA and content SHA-256 at the commit where it was current.
PROMPT_CONTRACT_TRANSITIONS = (
    {"generation": "prompt-contract-v3-s", "from_status": "CURRENT", "to_status": "LEGACY", "superseded_by": "prompt-contract-v3-t",
     "reason": "run-prompt.md and both scheduled task definition files changed by the OPS Hotfix; instructions and schema unchanged"},
    {"generation": "prompt-contract-v3-t", "from_status": "CURRENT", "to_status": "LEGACY", "superseded_by": "prompt-contract-v3-u",
     "reason": "run-prompt.md and both scheduled task definition files changed for the verification receipt step; instructions and schema unchanged"},
)
# Historical generations are verified against these pins in git history (or a fixture holding the same bytes), never against the disk. A
# pin that cannot be read is a failure (fail closed). Verification of a legacy generation never makes it CURRENT.
HISTORICAL_PINS = {
    "prompt-contract-v3": {"commit": "e2aea21c420b76867e6718f86115508d95a11359"},
    "prompt-contract-v3-s": {
        "commit": "34fbe617a8ed9fa690ea4e610ebc39aaf19c7032",
        "blobs": _HISTORICAL_BLOBS["prompt-contract-v3-s"]},
    # prompt-contract-v3-t was CURRENT from the OPS Hotfix (PR #20) until the verification receipt step; its bytes are the ones of this commit.
    "prompt-contract-v3-t": {
        "commit": "849cdd2842a850ae269c9a38e62f84200c0996c9",
        "blobs": _HISTORICAL_BLOBS["prompt-contract-v3-t"]},
}


def _git_blob(repo, commit, rel):
    import subprocess
    try:
        r = subprocess.run(["git", "-C", repo, "show", "%s:%s" % (commit, rel)], capture_output=True, timeout=60)
    except (OSError, subprocess.SubprocessError):
        return None
    return r.stdout if r.returncode == 0 else None


def _git_blob_sha(data):
    import hashlib
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def verify_historical_generation(generation, repo=None, fixture_dir=None):
    """Verify a LEGACY prompt contract generation against its pinned commit (git object) or a fixture directory with the same relative paths.
    Returns {"generation", "verified": True, "source": "git"|"fixture", "files": {...}}. Raises ContractError HISTORICAL_UNAVAILABLE when the
    bytes cannot be read and HISTORICAL_MISMATCH when a content SHA-256 or blob SHA differs. The CURRENT generation is refused here: it is
    verified by current_prompt_contract. The result carries no authority to prepare, generate, run or deliver."""
    import hashlib
    entry = next((p for p in PROMPT_CONTRACTS if p["generation"] == generation), None)
    if entry is None:
        raise ContractError("HISTORICAL_UNKNOWN_GENERATION", str(generation)[:40])
    if entry["status"] != LEGACY:
        raise ContractError("HISTORICAL_NOT_LEGACY", "%s is not a legacy generation" % generation)
    pin = HISTORICAL_PINS.get(generation)
    if not pin:
        raise ContractError("HISTORICAL_UNAVAILABLE", "no historical pin for %s" % generation)
    repo = repo or os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    wants = {PROMPT_CONTRACT_FILES[k]: entry[k] for k in PROMPT_CONTRACT_FILES}
    wants.update(SCHEDULED_DEFINITION_PINS.get(generation, {}))
    out = {}
    for rel, want in sorted(wants.items()):
        if fixture_dir is not None:
            try:
                with open(os.path.join(fixture_dir, rel), "rb") as f:
                    data = f.read()
            except OSError:
                data = None
        else:
            data = _git_blob(repo, pin["commit"], rel)
        if data is None:
            raise ContractError("HISTORICAL_UNAVAILABLE", "%s at %s cannot be read" % (rel, pin["commit"][:8]))
        if hashlib.sha256(data).hexdigest() != want:
            raise ContractError("HISTORICAL_MISMATCH", "%s does not match the pinned content SHA-256 of %s" % (rel, generation))
        blob = pin.get("blobs", {}).get(rel)
        if blob is not None and _git_blob_sha(data) != blob:
            raise ContractError("HISTORICAL_MISMATCH", "%s does not match the pinned blob SHA of %s" % (rel, generation))
        out[rel] = {"content_sha256": want, "blob_sha": _git_blob_sha(data)}
    return {"generation": generation, "verified": True, "source": "fixture" if fixture_dir is not None else "git", "commit": pin["commit"], "files": out}


def current_prompt_contract(root=None):
    """The CURRENT prompt contract entry, after checking that the wire identifier matches. Since the architecture simplification (Option B) the
    run prompt, the scheduled task definitions and the instruction text are NOT hash-pinned on disk: a prompt edit is an ordinary Git change and
    needs no new generation. The CURRENT entry is a frozen stamp label that old and new artifacts carry; `root` is kept for callers and unused."""
    cur = [p for p in PROMPT_CONTRACTS if p["status"] == CURRENT]
    if len(cur) != 1:
        raise ContractError("PROMPT_CONTRACT_REGISTRY_INVALID", "exactly one CURRENT prompt contract is required")
    cur = cur[0]
    if cur["prompt_version"] != AG.PROMPT_VERSION or Q.STRICT_PROMPT != AG.PROMPT_VERSION:
        raise ContractError("PROMPT_CONTRACT_STALE", "PROMPT_VERSION or STRICT_PROMPT differs from the CURRENT prompt contract")
    return cur


def require_current_prompt_contract(root=None):
    """Entry check of every path that creates or moves new work (prepare, analyze-ingest, scheduled run, delivery): the CURRENT generation
    must be intact. Raises ContractError (PROMPT_CONTRACT_STALE and others); never relaxed for a legacy generation."""
    return current_prompt_contract(root)


def legacy_compatible(stamp, want):
    """True when `stamp` names a registered LEGACY generation that carries its own registered stamp and differs from `want` only in run_prompt_sha256: same instructions and output
    schema hashes (stamp and registry entry) and the same publication contract. Plain v3 and any other difference are not compatible."""
    p = next((g for g in PROMPT_CONTRACTS if g["generation"] == stamp.get("generation")), None)
    cur = next((g for g in PROMPT_CONTRACTS if g["generation"] == want["generation"]), None)
    if p is None or cur is None or p["status"] != LEGACY:
        return False
    keys = ("instructions_sha256", "output_schema_sha256")
    # the stamp must be the genuine stamp of that LEGACY generation (its own registered run prompt hash), so a hash edited by hand is refused
    return (all(stamp.get(k) == want[k] == p[k] for k in keys) and stamp == prompt_contract_stamp(p)
            and p["publication_contract"] == cur["publication_contract"])


def stamp_problem(stamp, entry=None, accept_legacy=False):
    """Why a generation stamp is not the CURRENT one (unknown, forged, altered, older generation), or None. Pure comparison. With accept_legacy
    (Candidate Gate and final publication verification, which judge stored candidates) a LEGACY generation that differs only in the run prompt
    hash is compatible; new analyses (accept_legacy False) still require the CURRENT stamp."""
    entry = entry or current_prompt_contract()
    want = prompt_contract_stamp(entry)  # explicit entry: never the historical context
    if not isinstance(stamp, dict):
        return "no prompt contract stamp (current generation is %s)" % entry["generation"]
    if stamp == want:
        return None
    known = {p["generation"] for p in PROMPT_CONTRACTS}
    if stamp.get("generation") not in known:
        return "unknown prompt contract generation %s" % str(stamp.get("generation"))[:40]
    if accept_legacy and stamp.get("generation") != want["generation"] and legacy_compatible(stamp, want):
        return None
    if stamp.get("generation") != want["generation"]:
        return "prompt contract generation %s is not the current %s" % (str(stamp.get("generation"))[:40], want["generation"])
    return "prompt contract stamp hashes differ from the current %s" % want["generation"]


_HISTORICAL = threading.local()


@contextlib.contextmanager
def historical_verification(generation, repo=None, fixture_dir=None):
    """Generation-time verification context of ONE legacy generation (for tools and tests that reproduce or verify stored legacy artifacts).
    The generation is verified against its pinned commit first (verify_historical_generation: fail closed). Inside the block only
    `verification_entry()` and the default stamp of `prompt_contract_stamp()` follow the legacy generation; `current_prompt_contract`,
    `require_current_prompt_contract` and `stamp_problem` (used by prepare, analyze-ingest, scheduled run and delivery) ignore it, so a
    legacy verification can never make the legacy generation current. Not nestable."""
    verify_historical_generation(generation, repo, fixture_dir)
    if getattr(_HISTORICAL, "entry", None) is not None:
        raise ContractError("HISTORICAL_CONTEXT_NESTED", "a historical verification context is already active")
    _HISTORICAL.entry = next(p for p in PROMPT_CONTRACTS if p["generation"] == generation)
    try:
        yield _HISTORICAL.entry
    finally:
        _HISTORICAL.entry = None


def verification_entry():
    """The entry artifacts are verified against: the legacy generation inside `historical_verification`, otherwise the CURRENT one."""
    return getattr(_HISTORICAL, "entry", None) or current_prompt_contract()


def prompt_contract_stamp(entry=None):
    """The generation stamp written into source_metadata.analysis.prompt_contract: generation name plus the three pinned hashes."""
    entry = entry or verification_entry()
    return {"generation": entry["generation"], "instructions_sha256": entry["instructions_sha256"],
            "run_prompt_sha256": entry["run_prompt_sha256"], "output_schema_sha256": entry["output_schema_sha256"]}


# --- Approval-registry binding of publication contracts (final closure WP3) ------------------------------------------------------
# The fixed list above is no longer the only source of the legacy exemption. A revision is judged by publication-contract/1 only when BOTH hold:
#   (a) it is pinned in the closed list (update_id, content_sha256, approved_review_digest), and
#   (b) it is an item (update_id, review_digest) of the manifest of a registered human approval (docs/approvals/registry.json, the same
#       registry adp.approval_check binds the deploy to) whose manifest is mapped to publication-contract/1 below, with the manifest
#       SHA-256 equal in this table, in the registry entry and in the manifest file.
# The mapping is the extensible part: an approval that is not listed is judged by publication-contract/2, so a future approval needs no
# entry here and gets no exemption. A future contract generation adds an entry with its own contract value. Contract 1 is closed: the test
# suite pins that exactly one approval (the 34 records approved at cbbaa0a) maps to it. Any mismatch (registry entry missing or edited,
# manifest edited, hash differs) yields no legacy revision, i.e. fails toward the stricter contract.
APPROVAL_REGISTRY_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "docs", "approvals", "registry.json")
# Keyed by the manifest SHA-256 that the registry entry records (the approval id is a name chosen by the writer of the entry).
APPROVAL_PUBLICATION_CONTRACTS = {
    "196c319714053ff1e80ace3efcc1ebc6df3c3d0adfaf9d9021ef5ba52d3f981e": {
        "contract": PUBLICATION_CONTRACT_LEGACY, "manifest": "docs/evidence/phase-1/approved-content-registration/approval-manifest.json",
        "approval_target_head": "cbbaa0a01367e494cf1a5603d8486521b2f5565f", "expected_total": 34},
}


def approval_contract_for(entry):
    """Publication contract of a registered approval entry: the mapped value when its manifest, target and total match the pin, CURRENT for
    every other approval."""
    pin = APPROVAL_PUBLICATION_CONTRACTS.get((entry or {}).get("manifest_sha256"))
    if not pin or (entry.get("manifest"), entry.get("approval_target_head"), entry.get("expected_total")) != (
            pin["manifest"], pin["approval_target_head"], pin["expected_total"]):
        return PUBLICATION_CONTRACT_CURRENT
    return pin["contract"]


def registry_legacy_items(registry_path=None):
    """{(update_id, review_digest)} of the manifest items of every registered approval mapped to publication-contract/1, after checking the
    registry entry and the manifest file against the pinned manifest hash. Any problem: that approval contributes nothing (fail closed)."""
    import hashlib
    path = registry_path or APPROVAL_REGISTRY_PATH
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(path))))
    try:
        with open(path, encoding="utf-8") as f:
            reg = json.load(f)
    except (OSError, ValueError):
        return set()
    out = set()
    for e in reg.get("approvals") or []:
        if approval_contract_for(e) != PUBLICATION_CONTRACT_LEGACY:
            continue
        pin = dict(APPROVAL_PUBLICATION_CONTRACTS[e["manifest_sha256"]], manifest_sha256=e["manifest_sha256"])
        try:
            with open(os.path.join(root, pin["manifest"]), encoding="utf-8") as f:
                text = f.read()
        except OSError:
            continue
        if hashlib.sha256(text.encode("utf-8")).hexdigest() != pin["manifest_sha256"]:
            continue
        man = json.loads(text)
        items = man.get("items") or []
        if man.get("approval_target_head") != pin["approval_target_head"] or len(items) != pin["expected_total"]:
            continue
        out |= {(i.get("update_id"), i.get("review_digest")) for i in items}
    return out


def publication_contract_for(update_id, content_sha256, approved_review_digest, legacy=None, registry_items=None):
    """LEGACY only for a revision that is pinned in the closed legacy list AND is an item of a registered approval mapped to contract 1;
    CURRENT for everything else (fail toward the stricter contract). A new candidate is never in either set."""
    legacy = load_legacy_revisions() if legacy is None else legacy
    if (update_id, content_sha256, approved_review_digest) not in legacy:
        return PUBLICATION_CONTRACT_CURRENT
    registry_items = registry_legacy_items() if registry_items is None else registry_items
    return PUBLICATION_CONTRACT_LEGACY if (update_id, approved_review_digest) in registry_items else PUBLICATION_CONTRACT_CURRENT
