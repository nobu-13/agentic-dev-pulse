// Audit test (FEAT-003, WP3). Shows that a non-https URL in record data reaches an href.
// Regression test for F-SEC-01: a non-https URL in record data must never become an href.
import { describe, expect, it } from "vitest";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { FIXTURES, build, htmlFiles } from "./helpers";

function hrefs(out: string): string[] {
  const res: string[] = [];
  for (const f of htmlFiles(out)) {
    const html = fs.readFileSync(f, "utf8");
    for (const m of html.matchAll(/\shref="([^"]*)"/g)) res.push(m[1]);
  }
  return res;
}

async function poisonedBuild(name: string) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "adp-poison-"));
  fs.cpSync(path.join(FIXTURES, "many"), dir, { recursive: true });
  const f = path.join(dir, "updates", "aidlc-sample-01.json");
  const d = JSON.parse(fs.readFileSync(f, "utf8"));
  d.record.source_url = "javascript:alert(1)";
  d.record.evidence_references[0].url = "data:text/html,x";
  fs.writeFileSync(f, JSON.stringify(d));
  return await build(name, { data: dir, base: "/agentic-dev-pulse/" });
}

describe("untrusted URL in record data", async () => {
  const r = await poisonedBuild("poison-url");
  it("builds", () => expect(r.status, r.log).toBe(0));
  it("never renders a javascript: or data: href (F-SEC-01)", () => {
    const bad = hrefs(r.out).filter((h) => /^\s*(javascript|data|vbscript):/i.test(h));
    expect(bad).toEqual([]);
  });
});
