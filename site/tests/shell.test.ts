import { beforeAll, describe, expect, it } from "vitest";
import fs from "node:fs";
import path from "node:path";
import { FIXTURES, build, htmlFiles, internalPath, read, refs, resolveFile, type BuildResult } from "./helpers";

const BASE = "/agentic-dev-pulse/";
let sub: BuildResult;
beforeAll(() => {
  sub = build("shell-many", { data: path.join(FIXTURES, "many"), base: BASE });
});

const sidebar = (html: string) => html.slice(html.indexOf("<aside"), html.indexOf("</aside>"));

describe("navigation", () => {
  it("builds", () => expect(sub.status, sub.log).toBe(0));
  it("every sidebar link resolves to a built page on every page", () => {
    for (const f of htmlFiles(sub.out)) {
      const side = sidebar(fs.readFileSync(f, "utf8"));
      for (const r of refs(side)) {
        const p = internalPath(r);
        if (p === null) continue;
        expect(resolveFile(sub.out, BASE, p), `${path.relative(sub.out, f)} -> ${r}`).not.toBeNull();
      }
    }
  });
  it("links Latest Updates and each package child to their own pages", () => {
    const side = sidebar(read(sub.out, "index.html"));
    expect(side).toContain(`href="${BASE}updates/" data-nav="updates"`);
    expect(side).toContain(`href="${BASE}packages/aidlc/" data-package="aidlc"`);
    expect(side).toContain(`href="${BASE}packages/kiro/" data-package="kiro"`);
  });
  it("marks the current page with aria-current=page", () => {
    expect(sidebar(read(sub.out, "updates/index.html"))).toContain('data-nav="updates" aria-current="page"');
    expect(sidebar(read(sub.out, "packages/kiro/index.html"))).toMatch(/data-package="kiro" aria-current="page"/);
    expect(sidebar(read(sub.out, "updates/kiro-sample-12/index.html"))).not.toContain('aria-current="true"');
  });
  it("has no Analysis, GitHub or star/share items", () => {
    const side = sidebar(read(sub.out, "index.html"));
    expect(side).not.toMatch(/data-nav="(analysis|github|share|star)"/);
    expect(side).not.toMatch(/>Analysis</);
  });
});

describe("language switch", () => {
  it("every English page has a Japanese counterpart and the switcher keeps the page", () => {
    const en = htmlFiles(sub.out).filter((f) => !path.relative(sub.out, f).startsWith("ja" + path.sep) && !f.includes("_astro"));
    expect(en.length).toBeGreaterThan(15);
    for (const f of en) {
      const rel = path.relative(sub.out, f);
      expect(fs.existsSync(path.join(sub.out, "ja", rel)), rel).toBe(true);
      const dir = path.dirname(rel) === "." ? "" : path.dirname(rel) + "/";
      expect(fs.readFileSync(f, "utf8"), rel).toContain(`href="${BASE}ja/${dir}" hreflang="ja"`);
    }
  });
});
