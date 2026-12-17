import { describe, expect, it } from "vitest";
import fs from "node:fs";
import path from "node:path";
import { FIXTURES } from "./helpers";
import { KIRO_NOT_COMPLETE_SENTENCE, kiroSyntheticProblems, kiroViewProblems } from "../src/lib/product-view";

// The Kiro view the Python shipped-config chain produces (tests/adp/test_adp_wp8a_kiro_view.py keeps this file equal to the generated output):
// shipped packages/kiro definition, synthetic responses, agent outputs, remote and approved Crew scope declaration. Judged here by the real site rules.
const FILE = path.join(FIXTURES, "kiro-synthetic", "view-shipped-chain.json");
const view = (): any => JSON.parse(fs.readFileSync(FILE, "utf8"));

describe("kiro view from the shipped-config chain", () => {
  it("passes the site view rules", () => expect(kiroViewProblems(view())).toEqual([]));
  it("passes the synthetic host and marker rules", () => expect(kiroSyntheticProblems(view())).toEqual([]));
  it("is a Crew only, not complete, synthetic view", () => {
    const v = view();
    expect(v.data_origin).toBe("SYNTHETIC");
    expect(v.whole_product_coverage).toBe(false);
    expect(v.items.length).toBeGreaterThan(0);
    expect(v.items.every((it: any) => it.division === "crew")).toBe(true);
    expect(JSON.stringify(v)).toContain(KIRO_NOT_COMPLETE_SENTENCE);
  });
  it("the site rules still reject a non-synthetic source host in it", () => {
    const v = view();
    v.items[0].source.url = "https://github.com/example-org/example-repo/releases/tag/v1.1.0";
    expect(kiroSyntheticProblems(v)).toContain(`KIRO_SYNTHETIC_SOURCE_HOST_NOT_SYNTHETIC:${v.items[0].update_id}`);
  });
});
