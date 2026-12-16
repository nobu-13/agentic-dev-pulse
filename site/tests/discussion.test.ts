import { describe, expect, it } from "vitest";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { SITE_ROOT, build, read, walk } from "./helpers";

const SRC = path.resolve(SITE_ROOT, "../docs/evidence/phase-1/final-refinement/aidlc-final/site-data");

/** Builds the real preview data with every record's discussion.url replaced, and returns the first article page. */
async function articleWith(name: string, url: string | null): Promise<string> {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "adp-disc-"));
  fs.cpSync(SRC, dir, { recursive: true });
  const ids: string[] = [];
  for (const f of walk(path.join(dir, "updates")).filter((x) => x.endsWith(".json"))) {
    const d = JSON.parse(fs.readFileSync(f, "utf8"));
    d.record.discussion.url = url;
    ids.push(d.record.update_id);
    fs.writeFileSync(f, JSON.stringify(d));
  }
  const b = await build(name, { data: dir, base: "/" });
  expect(b.status, b.log).toBe(0);
  return read(b.out, `updates/${ids[0]}/index.html`);
}

describe("discussion.url", () => {
  it("links a valid https URL", async () => {
    const html = await articleWith("disc-ok", "https://github.com/example/repo/discussions/7");
    expect(html).toMatch(/href="https:\/\/github\.com\/example\/repo\/discussions\/7"[^>]*data-discussion-link/);
  });
  for (const [label, bad] of [["http", "http://github.com/example/repo/discussions/7"], ["javascript", "javascript:alert(1)"], ["malformed", "not a url"], ["empty", ""]] as const) {
    it(`never renders a ${label} value as a link`, async () => {
      const html = await articleWith(`disc-${label}`, bad);
      expect(html).not.toContain(`href="${bad}"`);
      expect(html).not.toMatch(/href="javascript:/);
      expect(html).not.toMatch(/href="http:\/\/github\.com\/example/);
      expect(html).not.toContain("data-discussion-link");
    });
  }
});
