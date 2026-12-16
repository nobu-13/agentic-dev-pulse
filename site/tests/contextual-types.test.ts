// TDC WP2: type contract of claims[].contextual (reasoning, assumed_aws_context as {en, ja} strings; the two lists of {en, ja}).
// The Python side is adp.quality.contextual_type_findings (tests/adp/test_contextual_type_contract.py). Both refuse the same shapes.
import { beforeAll, describe, expect, it } from "vitest";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { contextualErrors, validateDetail } from "../src/lib/validate";
import { SITE_ROOT, build, type BuildResult } from "./helpers";

const DATA = path.resolve(SITE_ROOT, "../data/site-data");
const readJson = (p: string) => JSON.parse(fs.readFileSync(p, "utf8"));
const hasData = fs.existsSync(path.join(DATA, "index.json"));

/** The first approved record with a CONTEXTUAL_IMPACT claim that carries contextual. */
function sample(): { id: string; item: any; raw: any; idx: number } {
  const index = readJson(path.join(DATA, "index.json"));
  for (const item of index.items) {
    const raw = readJson(path.join(DATA, "updates", `${item.update_id}.json`));
    const idx = (raw.record.claims as any[]).findIndex((c) => c.classification === "CONTEXTUAL_IMPACT" && c.contextual);
    if (idx >= 0) return { id: item.update_id, item, raw, idx };
  }
  throw new Error("no CONTEXTUAL_IMPACT claim in data/site-data");
}

const loc = { en: "Reasoning text.", ja: "理由の文です。" };
const BAD_TEXT: Array<[string, unknown]> = [
  ["array of localized", [loc]],
  ["localized with array values", { en: ["Reasoning text."], ja: ["理由の文です。"] }],
  ["object values", { en: { t: 1 }, ja: { t: 1 } }],
  ["number", 42],
  ["boolean", true],
  ["null", null],
  ["number values", { en: 1, ja: 2 }],
  ["boolean values", { en: true, ja: false }],
  ["null values", { en: null, ja: null }],
  ["empty strings", { en: "", ja: " " }],
  ["plain string", "Reasoning text."],
  ["en only", { en: "Reasoning text." }],
];

describe.skipIf(!hasData)("contextual type contract (validateDetail)", () => {
  const s = sample();
  const clone = () => JSON.parse(JSON.stringify(s.raw));
  it("accepts the approved record as stored", () => expect(validateDetail(s.raw, s.item)).toEqual([]));
  for (const key of ["reasoning", "assumed_aws_context"]) {
    for (const [name, v] of BAD_TEXT) {
      it(`refuses ${key}: ${name}`, () => {
        const d = clone();
        d.record.claims[s.idx].contextual[key] = v;
        expect(validateDetail(d, s.item).join("\n")).toContain(`.contextual.${key}`);
      });
    }
    it(`refuses a missing ${key}`, () => {
      const d = clone();
      delete d.record.claims[s.idx].contextual[key];
      expect(validateDetail(d, s.item).join("\n")).toContain(`.contextual.${key}: missing`);
    });
  }
  for (const key of ["applicability_conditions", "unverified_items"]) {
    for (const [name, v] of BAD_TEXT) {
      it(`refuses an item of ${key}: ${name}`, () => {
        const d = clone();
        d.record.claims[s.idx].contextual[key] = [v];
        expect(validateDetail(d, s.item).join("\n")).toContain(`.contextual.${key}[0]`);
      });
    }
    for (const [name, v] of [["object", loc], ["string", "x"], ["null", null], ["number", 3]] as Array<[string, unknown]>) {
      it(`refuses ${key} that is not a list: ${name}`, () => {
        const d = clone();
        d.record.claims[s.idx].contextual[key] = v;
        expect(validateDetail(d, s.item).join("\n")).toContain(`.contextual.${key}: must be a list`);
      });
    }
    it(`accepts an empty ${key} list (type-correct; its weakness is a REVIEW finding of the Python gate)`, () => {
      const d = clone();
      d.record.claims[s.idx].contextual[key] = [];
      expect(validateDetail(d, s.item)).toEqual([]);
    });
  }
  it("accepts a claim without contextual (allowed omission) and refuses contextual: null or a list", () => {
    const d = clone();
    delete d.record.claims[s.idx].contextual;
    expect(validateDetail(d, s.item)).toEqual([]);
    for (const v of [null, [], "x", 1]) {
      const e = clone();
      e.record.claims[s.idx].contextual = v;
      expect(validateDetail(e, s.item).join("\n")).toContain(".contextual: must be an object");
    }
  });
  it("never stringifies: the helper reports and does not modify the value", () => {
    const c = { contextual: { ...s.raw.record.claims[s.idx].contextual, reasoning: [loc] } };
    const before = JSON.stringify(c);
    expect(contextualErrors(c, "x").length).toBeGreaterThan(0);
    expect(JSON.stringify(c)).toBe(before);
  });
});

describe.skipIf(!hasData)("contextual type contract, site build end to end", () => {
  let bad: BuildResult;
  let badLenient: BuildResult;
  let good: BuildResult;
  let s: ReturnType<typeof sample>;
  beforeAll(async () => {
    s = sample();
    const mk = (mut: (d: any) => void) => {
      const dir = fs.mkdtempSync(path.join(os.tmpdir(), "adp-ctx-"));
      fs.cpSync(DATA, dir, { recursive: true });
      const f = path.join(dir, "updates", `${s.id}.json`);
      const d = readJson(f);
      mut(d);
      fs.writeFileSync(f, JSON.stringify(d));
      return dir;
    };
    const badDir = mk((d) => { d.record.claims[s.idx].contextual.reasoning = [d.record.claims[s.idx].contextual.reasoning]; });
    bad = await build("ctx-bad", { data: badDir, base: "/", strict: true });
    badLenient = await build("ctx-bad-lenient", { data: badDir, base: "/" });
    good = await build("ctx-good", { data: mk(() => {}), base: "/", strict: true });
  }, 300_000);
  it("strict (the official publication build is strict): a one-item list in contextual.reasoning fails the build with the contract error", () => {
    expect(bad.status).not.toBe(0);
    expect(bad.log).toContain(".contextual.reasoning: must be an object with en and ja");
  });
  it("lenient (local and candidate preview builds): the record is skipped with the same warning and never rendered", () => {
    expect(badLenient.status, badLenient.log).toBe(0);
    expect(badLenient.log).toContain(`skipped ${s.id}`);
    expect(badLenient.log).toContain(".contextual.reasoning: must be an object with en and ja");
    expect(fs.existsSync(path.join(badLenient.out, "updates", s.id, "index.html"))).toBe(false);
  });
  it("the same data without the change builds", () => expect(good.status, good.log).toBe(0));
});
