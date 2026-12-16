import { beforeAll, describe, expect, it } from "vitest";
import fs from "node:fs";
import path from "node:path";
import { FIXTURES, SITE_ROOT, build, htmlFiles, type BuildResult } from "./helpers";

const BASE = "/agentic-dev-pulse/";
const REAL = path.join(SITE_ROOT, "..", "docs/evidence/phase-1/final-refinement/aidlc-final/site-data");
const PREVIEW_DATA = path.join(SITE_ROOT, "preview-data", "synthetic-v1");

let analyzed: BuildResult;
let many: BuildResult;
let preview: BuildResult;

beforeAll(async () => {
  analyzed = await build("extlinks-analyzed", { data: REAL, base: BASE });
  many = await build("extlinks-many", { data: path.join(FIXTURES, "many"), base: BASE });
  preview = await build("extlinks-preview", { data: PREVIEW_DATA, base: "/agentic-dev-pulse/preview/", env: { ADP_PREVIEW_DEPLOY: "1" } });
});

/** Every <a ...> start tag whose href leaves the site (any scheme, or a protocol-relative URL). */
function externalAnchors(html: string): string[] {
  const tags = html.match(/<a\s[^>]*>/g) ?? [];
  return tags.filter((t) => /\shref="(?:[a-z][a-z0-9+.-]*:|\/\/)/i.test(t));
}

for (const [name, get] of [["analyzed records", () => analyzed], ["many fixture", () => many], ["preview", () => preview]] as const) {
  describe(`external links (${name})`, () => {
    it("builds", () => expect(get().status, get().log).toBe(0));

    it("every external link on every page is https and has rel noopener noreferrer", () => {
      const problems: string[] = [];
      let seen = 0;
      for (const f of htmlFiles(get().out)) {
        for (const tag of externalAnchors(fs.readFileSync(f, "utf8"))) {
          seen++;
          const where = `${path.relative(get().out, f)}: ${tag.slice(0, 120)}`;
          if (!/\shref="https:\/\/[^"\s]+"/.test(tag)) problems.push(`not https: ${where}`);
          if (!/\srel="[^"]*\bnoopener\b[^"]*\bnoreferrer\b[^"]*"/.test(tag)) problems.push(`no noopener noreferrer: ${where}`);
        }
      }
      expect(seen).toBeGreaterThan(0);
      expect(problems).toEqual([]);
    });

    it("never renders a javascript:, data: or http: href", () => {
      for (const f of htmlFiles(get().out)) {
        expect(fs.readFileSync(f, "utf8"), f).not.toMatch(/\shref="(?:javascript:|data:|http:)/i);
      }
    });
  });
}
