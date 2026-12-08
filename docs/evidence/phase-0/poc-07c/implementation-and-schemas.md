# POC-07C-2 / R1 implementation files, schemas and external contract (full text)

Regenerated in POC-07C-2-R1 by concatenating the files as they exist in the working tree. The five schemas and the contract were NOT changed by R1: their SHA-256 values equal those in `artifact-sha256.pre-r1.txt`. The Python sources changed; their pre-R1 hashes are in that file and the pre-fix behaviour is recorded in `r18-pre-fix-reproduction.txt`.

## Implementation files

| File | Lines | Role |
|---|---|---|
| scripts/poc-07c/strict.py | 316 | strict JSON loader (size, depth, number-length limits), date/run_id/SHA primitives, schema lint (positions, value types), StrictValidator (subclass of POC-04D schema_lite.Validator, exceptions become failures) |
| scripts/poc-07c/integrity.py | 857 | S1/S2 checks with count/size limits, Validation Result and anchor structure validation, restricted path-template grammar, evaluate_result and publication_decision (always refuses), synthetic data generation |
| tests/poc-07c/test_c2.py | 1516 | data-driven tests: original suite (510 cases) and the R1 suite (180 cases) with a per-case recorder |
| scripts/poc-07c/schemas/adp-anchor-v1.schema.json | 33 | JSON schema |
| scripts/poc-07c/schemas/adp-contract-v1.schema.json | 57 | JSON schema |
| scripts/poc-07c/schemas/adp-evidence-v1.schema.json | 46 | JSON schema |
| scripts/poc-07c/schemas/adp-manifest-v1.schema.json | 35 | JSON schema |
| scripts/poc-07c/schemas/adp-validation-result-v1.schema.json | 76 | JSON schema |
| scripts/poc-07c/contract/integrity-contract.poc.json | 19 | PoC external contract |

## Schemas (full text)

### scripts/poc-07c/schemas/adp-anchor-v1.schema.json

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "adp-anchor/v1 (POC-07C-2). Structure only. A structurally valid anchor does not establish authenticity (C-4).",
  "type": "object",
  "additionalProperties": false,
  "required": ["schema_version", "anchor_type", "run_id", "base_commit_sha", "head_commit_sha", "manifest_sha256", "manifest_bytes", "changed_paths_digest", "verifier_code_commit_sha", "issuer", "issued_at_utc"],
  "properties": {
    "schema_version": { "const": "adp-anchor/v1" },
    "anchor_type": { "enum": ["TRANSPORT", "TRUSTED"] },
    "run_id": { "type": "string", "pattern": "^[0-9]{8}T[0-9]{6}Z-[0-9a-f]{8}\\Z" },
    "base_commit_sha": { "$ref": "#/definitions/commit_sha" },
    "head_commit_sha": { "type": ["string", "null"], "pattern": "^[0-9a-f]{40}\\Z" },
    "manifest_sha256": { "$ref": "#/definitions/sha256" },
    "manifest_bytes": { "type": "integer", "minimum": 1, "maximum": 1048576 },
    "changed_paths_digest": { "$ref": "#/definitions/sha256" },
    "verifier_code_commit_sha": { "type": ["string", "null"], "pattern": "^[0-9a-f]{40}\\Z" },
    "issuer": {
      "type": "object",
      "additionalProperties": false,
      "required": ["kind", "id"],
      "properties": {
        "kind": { "enum": ["agent_process", "github_actions", "human_out_of_band"] },
        "id": { "type": "string", "minLength": 1, "maxLength": 100 }
      }
    },
    "issued_at_utc": { "$ref": "#/definitions/utc" }
  },
  "definitions": {
    "sha256": { "type": "string", "pattern": "^[0-9a-f]{64}\\Z" },
    "commit_sha": { "type": "string", "pattern": "^[0-9a-f]{40}\\Z" },
    "utc": { "type": "string", "pattern": "^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z\\Z" }
  }
}
```

### scripts/poc-07c/schemas/adp-contract-v1.schema.json

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "adp-contract/v1 (POC-07C-2). External contract: the only source of required/optional artifact definitions. Control file publication is disabled in Phase 1.",
  "type": "object",
  "additionalProperties": false,
  "required": ["schema_version", "contract_id", "publish_root", "manifest_path", "required", "optional", "evidence_kinds", "allow_incomplete_collection", "control_files_enabled", "protected_paths", "max_files", "max_bytes_per_file"],
  "properties": {
    "schema_version": { "const": "adp-contract/v1" },
    "contract_id": { "type": "string", "pattern": "^[a-z0-9][a-z0-9-]{2,60}\\Z" },
    "publish_root": { "type": "string", "minLength": 1, "maxLength": 200 },
    "manifest_path": { "type": "string", "minLength": 1, "maxLength": 200 },
    "required": {
      "type": "array",
      "minItems": 1,
      "maxItems": 20,
      "items": {
        "type": "object",
        "additionalProperties": false,
        "required": ["path", "kind", "schema"],
        "properties": {
          "path": { "type": "string", "minLength": 1, "maxLength": 200 },
          "kind": { "enum": ["evidence", "data", "doc"] },
          "schema": { "type": "string", "pattern": "^[a-z0-9-]{1,40}/v[0-9]{1,3}\\Z" }
        }
      }
    },
    "optional": {
      "type": "array",
      "maxItems": 20,
      "items": {
        "type": "object",
        "additionalProperties": false,
        "required": ["path_regex", "kind"],
        "properties": {
          "path_regex": { "type": "string", "minLength": 1, "maxLength": 300 },
          "kind": { "enum": ["evidence", "data", "doc"] }
        }
      }
    },
    "evidence_kinds": {
      "type": "array",
      "minItems": 1,
      "maxItems": 3,
      "items": { "enum": ["collected_summary", "delivery_report", "smoke"] }
    },
    "allow_incomplete_collection": { "type": "boolean" },
    "control_files_enabled": { "type": "array", "maxItems": 0, "items": { "type": "string" } },
    "protected_paths": {
      "type": "array",
      "minItems": 1,
      "maxItems": 20,
      "items": { "type": "string", "minLength": 2, "maxLength": 100 }
    },
    "max_files": { "type": "integer", "minimum": 1, "maximum": 20 },
    "max_bytes_per_file": { "type": "integer", "minimum": 1, "maximum": 1048576 }
  }
}
```

### scripts/poc-07c/schemas/adp-evidence-v1.schema.json

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "adp-evidence/v1 (POC-07C-2). Collected facts only: no verification result, no manifest reference.",
  "type": "object",
  "additionalProperties": false,
  "required": ["schema_version", "run_id", "executed_at_utc", "base_commit_sha", "evidence_kind", "evidence_class", "collection"],
  "properties": {
    "schema_version": { "const": "adp-evidence/v1" },
    "run_id": { "type": "string", "pattern": "^[0-9]{8}T[0-9]{6}Z-[0-9a-f]{8}\\Z" },
    "executed_at_utc": { "$ref": "#/definitions/utc" },
    "base_commit_sha": { "$ref": "#/definitions/commit_sha" },
    "evidence_kind": { "enum": ["collected_summary", "delivery_report", "smoke"] },
    "evidence_class": { "enum": ["SYNTHETIC", "PRODUCTION"] },
    "sources": {
      "type": "array",
      "maxItems": 20,
      "items": {
        "type": "object",
        "additionalProperties": false,
        "required": ["source_url", "retrieved_at", "raw_sha256", "content_sha256"],
        "properties": {
          "source_url": { "type": "string", "minLength": 9, "maxLength": 500 },
          "retrieved_at": { "$ref": "#/definitions/utc" },
          "raw_sha256": { "$ref": "#/definitions/sha256" },
          "content_sha256": { "$ref": "#/definitions/sha256" },
          "http_status": { "type": "integer", "minimum": 100, "maximum": 599 }
        }
      }
    },
    "collection": {
      "type": "object",
      "additionalProperties": false,
      "required": ["status", "failures"],
      "properties": {
        "status": { "enum": ["complete", "partial", "failed"] },
        "failures": { "type": "array", "maxItems": 20, "items": { "type": "string", "maxLength": 200 } }
      }
    },
    "run_manifest_sha256": { "$ref": "#/definitions/sha256" }
  },
  "definitions": {
    "sha256": { "type": "string", "pattern": "^[0-9a-f]{64}\\Z" },
    "commit_sha": { "type": "string", "pattern": "^[0-9a-f]{40}\\Z" },
    "utc": { "type": "string", "pattern": "^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z\\Z" }
  }
}
```

### scripts/poc-07c/schemas/adp-manifest-v1.schema.json

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "adp-manifest/v1 (POC-07C-2). Artifact list and integrity data only: no verification block, no required-artifact definition, no self entry.",
  "type": "object",
  "additionalProperties": false,
  "required": ["schema_version", "run_id", "base_commit_sha", "generated_at_utc", "contract_sha256", "files"],
  "properties": {
    "schema_version": { "const": "adp-manifest/v1" },
    "run_id": { "type": "string", "pattern": "^[0-9]{8}T[0-9]{6}Z-[0-9a-f]{8}\\Z" },
    "base_commit_sha": { "$ref": "#/definitions/commit_sha" },
    "generated_at_utc": { "$ref": "#/definitions/utc" },
    "contract_sha256": { "$ref": "#/definitions/sha256" },
    "files": {
      "type": "array",
      "minItems": 1,
      "maxItems": 20,
      "items": {
        "type": "object",
        "additionalProperties": false,
        "required": ["path", "sha256", "bytes", "kind"],
        "properties": {
          "path": { "type": "string", "minLength": 1, "maxLength": 200 },
          "sha256": { "$ref": "#/definitions/sha256" },
          "bytes": { "type": "integer", "minimum": 1, "maximum": 1048576 },
          "kind": { "enum": ["evidence", "data", "doc"] }
        }
      }
    }
  },
  "definitions": {
    "sha256": { "type": "string", "pattern": "^[0-9a-f]{64}\\Z" },
    "commit_sha": { "type": "string", "pattern": "^[0-9a-f]{40}\\Z" },
    "utc": { "type": "string", "pattern": "^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z\\Z" }
  }
}
```

### scripts/poc-07c/schemas/adp-validation-result-v1.schema.json

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "adp-validation-result/v1 (POC-07C-2). Output of verifier code; separate from the data it verifies. Stage-dependent null rules (R10) are enforced semantically.",
  "type": "object",
  "additionalProperties": false,
  "required": ["schema_version", "stage", "target", "verifier", "contract", "started_at_utc", "finished_at_utc", "checks", "checks_digest", "integrity", "authenticity", "coverage"],
  "properties": {
    "schema_version": { "const": "adp-validation-result/v1" },
    "stage": { "enum": ["S1", "S2", "S3", "S4", "S5", "S6", "S7"] },
    "target": {
      "type": "object",
      "additionalProperties": false,
      "required": ["run_id", "base_commit_sha", "head_commit_sha", "manifest_sha256", "manifest_bytes"],
      "properties": {
        "run_id": { "type": "string", "pattern": "^[0-9]{8}T[0-9]{6}Z-[0-9a-f]{8}\\Z" },
        "base_commit_sha": { "$ref": "#/definitions/commit_sha" },
        "head_commit_sha": { "type": ["string", "null"], "pattern": "^[0-9a-f]{40}\\Z" },
        "manifest_sha256": { "type": ["string", "null"], "pattern": "^[0-9a-f]{64}\\Z" },
        "manifest_bytes": { "type": ["integer", "null"], "minimum": 1, "maximum": 1048576 }
      }
    },
    "verifier": {
      "type": "object",
      "additionalProperties": false,
      "required": ["name", "code_commit_sha", "executor"],
      "properties": {
        "name": { "type": "string", "minLength": 1, "maxLength": 100 },
        "code_commit_sha": { "$ref": "#/definitions/commit_sha" },
        "executor": { "enum": ["same_process", "separate_process", "github_actions"] }
      }
    },
    "contract": {
      "type": "object",
      "additionalProperties": false,
      "required": ["commit_sha", "sha256"],
      "properties": {
        "commit_sha": { "$ref": "#/definitions/commit_sha" },
        "sha256": { "$ref": "#/definitions/sha256" }
      }
    },
    "started_at_utc": { "$ref": "#/definitions/utc" },
    "finished_at_utc": { "$ref": "#/definitions/utc" },
    "checks": {
      "type": "array",
      "minItems": 1,
      "maxItems": 100,
      "items": {
        "type": "object",
        "additionalProperties": false,
        "required": ["id", "result", "detail"],
        "properties": {
          "id": { "type": "string", "minLength": 1, "maxLength": 100 },
          "result": { "enum": ["PASSED", "FAILED", "NOT_VERIFIED"] },
          "detail": { "type": "string", "maxLength": 500 }
        }
      }
    },
    "checks_digest": { "$ref": "#/definitions/sha256" },
    "integrity": { "enum": ["PASSED", "FAILED", "NOT_VERIFIED"] },
    "authenticity": { "enum": ["NOT_PROVEN", "TRUSTED_ANCHORED"] },
    "coverage": {
      "type": "object",
      "additionalProperties": false,
      "required": ["not_performed", "unsupported_schema_keywords"],
      "properties": {
        "not_performed": { "type": "array", "maxItems": 50, "items": { "type": "string", "maxLength": 200 } },
        "unsupported_schema_keywords": { "type": "array", "maxItems": 50, "items": { "type": "string", "maxLength": 100 } }
      }
    }
  },
  "definitions": {
    "sha256": { "type": "string", "pattern": "^[0-9a-f]{64}\\Z" },
    "commit_sha": { "type": "string", "pattern": "^[0-9a-f]{40}\\Z" },
    "utc": { "type": "string", "pattern": "^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z\\Z" }
  }
}
```

## External contract (full text)

### scripts/poc-07c/contract/integrity-contract.poc.json

```json
{
  "schema_version": "adp-contract/v1",
  "contract_id": "adp-integrity-contract-poc",
  "publish_root": "docs/evidence/runs/{run_id}/",
  "manifest_path": "docs/evidence/runs/{run_id}/MANIFEST.json",
  "required": [
    { "path": "docs/evidence/runs/{run_id}/evidence.json", "kind": "evidence", "schema": "adp-evidence/v1" },
    { "path": "docs/evidence/runs/{run_id}/data.json", "kind": "data", "schema": "adp-update-record/v1" }
  ],
  "optional": [
    { "path_regex": "^docs/evidence/runs/{run_id}/notes-[a-z0-9-]{1,40}\\.md\\Z", "kind": "doc" }
  ],
  "evidence_kinds": ["collected_summary", "delivery_report", "smoke"],
  "allow_incomplete_collection": false,
  "control_files_enabled": [],
  "protected_paths": ["docs/contracts/", "scripts/", "tests/", ".github/", ".kiro/"],
  "max_files": 20,
  "max_bytes_per_file": 1048576
}
```
