import { describe, expect, it } from "vitest";
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { publishedRecordDigests } from "../src/lib/product-view";
import { SITE_ROOT } from "./helpers";

/**
 * Parity of the REAL view's TypeScript digest rules with the Python publication contract (review 2026-12-17-064542, issue 6).
 * `publishedItemProblems` re-implements the marker digest checks of publish_check. On every published record of data/site-data
 * (files written by Python, checked by `adp publish-check`), the TypeScript digests must equal the Python ones and the marker values.
 */
const ROOT = path.resolve(SITE_ROOT, "..");
const UPDATES = path.join(ROOT, "data", "site-data", "updates");

const PY = `
import json, sys
sys.path.insert(0, "src")
from adp import publish_check as P
out = {}
for f in sys.argv[1:]:
    d = json.load(open(f, encoding="utf-8"))
    out[f] = {"record": P.review_digest(d["record"]), "target": P.approved_review_digest(d["record"])}
print(json.dumps(out))
`;

describe("REAL view digest rules equal the Python publication contract on the published data", () => {
  const files = fs.readdirSync(UPDATES).filter((f) => f.endsWith(".json")).map((f) => path.join(UPDATES, f)).sort();
  const py: Record<string, { record: string; target: string }> = JSON.parse(execFileSync("python3", ["-c", PY, ...files], { cwd: ROOT, encoding: "utf8", maxBuffer: 1 << 26 }));
  it("covers the published records", () => {
    expect(files.length).toBeGreaterThan(0);
  });
  it.each(files.map((f) => [path.basename(f), f]))("%s: TypeScript digests equal Python's and the marker's", (_n, f) => {
    const ts = publishedRecordDigests(f);
    expect(ts).not.toBeNull();
    expect(ts).toEqual(py[f]);
    const detail = JSON.parse(fs.readFileSync(f, "utf8"));
    if ("metadata_only_record" in detail) return; // bound by its own metadata-only digest in Python; the REAL view refuses these records
    const marker = detail.human_review;
    if (marker?.reviewed_record_sha256 !== undefined) expect(ts!.record).toBe(marker.reviewed_record_sha256);
    if (marker?.approved_review_digest !== undefined) expect(ts!.target).toBe(marker.approved_review_digest);
  });
});
