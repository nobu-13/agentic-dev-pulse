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
import copy
import json
import os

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
    {"generation": "prompt-contract-v3-s", "status": CURRENT, "prompt_version": "agentic-analysis-prompt/v3", "commit": None,
     "instructions_sha256": "d6e3fee37a5262a48e50439685486221eebb266e591243573f4194b78b8ffd9e",
     "run_prompt_sha256": "cc1ca51893852c0e65a169a9754a160ebffd514f490cdf77ed057cee6ef61e9e",
     "output_schema_sha256": "58f730e21e54bc1b02f6e96ad423cd5e07b16ae44232e7e241e7c5835f187c87",
     "publication_contract": PUBLICATION_CONTRACT_CURRENT,
     "note": "Phase 1.1: section S appended (additive), basis_i18n and aws_impact_class optional in the schema. Applies to every new and correction "
             "candidate through adp.candidate_gate. Candidate for the wire identifier v4 once the human reviewer accepts the migration plan."},
)
PROMPT_CONTRACT_FILES = {"instructions_sha256": "docs/ops/agentic-analysis-instructions.md", "run_prompt_sha256": "docs/ops/scheduled-tasks/run-prompt.md",
                         "output_schema_sha256": "schemas/agentic-analysis.schema.json"}


def current_prompt_contract(root=None):
    """The CURRENT prompt contract entry, after checking that the files hash to its pinned values and that the wire identifier matches."""
    import hashlib
    root = root or os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    cur = [p for p in PROMPT_CONTRACTS if p["status"] == CURRENT]
    if len(cur) != 1:
        raise ContractError("PROMPT_CONTRACT_REGISTRY_INVALID", "exactly one CURRENT prompt contract is required")
    cur = cur[0]
    if cur["prompt_version"] != AG.PROMPT_VERSION or Q.STRICT_PROMPT != AG.PROMPT_VERSION:
        raise ContractError("PROMPT_CONTRACT_STALE", "PROMPT_VERSION or STRICT_PROMPT differs from the CURRENT prompt contract")
    for key, rel in PROMPT_CONTRACT_FILES.items():
        with open(os.path.join(root, rel), "rb") as f:
            if hashlib.sha256(f.read()).hexdigest() != cur[key]:
                raise ContractError("PROMPT_CONTRACT_STALE", "%s changed without a new prompt contract generation" % rel)
    return cur


def prompt_contract_stamp(entry=None):
    """The generation stamp written into source_metadata.analysis.prompt_contract: generation name plus the three pinned hashes."""
    entry = entry or current_prompt_contract()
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
