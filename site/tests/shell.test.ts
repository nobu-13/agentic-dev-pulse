import { beforeAll, describe, expect, it } from "vitest";
import fs from "node:fs";
import path from "node:path";
import { FIXTURES, build, htmlFiles, internalPath, read, refs, resolveFile, type BuildResult } from "./helpers";

const BASE = "/agentic-dev-pulse/";
let sub: BuildResult;
beforeAll(async () => {
  sub = await build("shell-many", { data: path.join(FIXTURES, "many"), base: BASE });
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
  it("has a direct GitHub link, and no Analysis, share or star items", () => {
    const side = sidebar(read(sub.out, "index.html"));
    expect(side).toMatch(/href="https:\/\/github\.com\/nobu-13\/agentic-dev-pulse" rel="noopener noreferrer" target="_blank" data-nav="github"/);
    expect(side).not.toMatch(/data-nav="(analysis|share|star)"/);
    expect(side).not.toMatch(/>Analysis</);
  });
  it("lists About, Privacy and Corrections after a divider in the sidebar", () => {
    const side = sidebar(read(sub.out, "index.html"));
    const divider = side.indexOf('class="nav-divider"');
    expect(divider).toBeGreaterThan(0);
    for (const n of ["about", "privacy", "corrections"]) expect(side.indexOf(`data-nav="${n}"`), n).toBeGreaterThan(divider);
  });
  it("shows display names in the sidebar, not raw ids", () => {
    const side = sidebar(read(sub.out, "index.html"));
    expect(side).toMatch(/data-package="aidlc"[^]*?>AI-DLC</);
    expect(side).toMatch(/data-package="kiro"[^]*?>Kiro</);
  });
});

const topbar = (html: string) => html.slice(html.indexOf("<header"), html.indexOf("</header>"));

describe("top bar", () => {
  it("does not repeat the page title and keeps one h1 in the body", () => {
    for (const rel of ["index.html", "updates/index.html", "about/index.html", "ja/index.html"]) {
      const html = read(sub.out, rel);
      const bar = topbar(html);
      const h1 = /<h1[^>]*>([^<]+)</.exec(html)![1].trim();
      expect(bar, rel).not.toContain(h1);
      expect(bar.includes("<strong>"), rel).toBe(false);
      expect((html.match(/<h1[\s>]/g) ?? []).length, rel).toBe(1);
    }
  });
  it("has a search form to the localized Latest Updates page with the q parameter", () => {
    const en = topbar(read(sub.out, "index.html"));
    expect(en).toMatch(new RegExp(`<form[^>]*role="search"[^>]*action="${BASE}updates/"[^>]*method="get"`));
    expect(en).toMatch(/<input[^>]*type="search"[^>]*name="q"/);
    expect(en).toContain("Search updates, analysis, or packages");
    const ja = topbar(read(sub.out, "ja/updates/index.html"));
    expect(ja).toMatch(new RegExp(`<form[^>]*role="search"[^>]*action="${BASE}ja/updates/"[^>]*method="get"`));
    expect(ja).toContain("更新、分析、パッケージを検索");
  });
  it("shows no keyboard shortcut hint for the search", () => {
    const bar = topbar(read(sub.out, "index.html"));
    expect(bar).not.toMatch(/<kbd|Ctrl|⌘|Cmd/);
  });
  it("has the EN | JA switcher and a breadcrumb only on detail pages", () => {
    expect(topbar(read(sub.out, "index.html"))).toContain('class="seg-group"');
    expect(topbar(read(sub.out, "index.html"))).not.toContain('class="breadcrumb');
    const pkg = topbar(read(sub.out, "packages/kiro/index.html"));
    expect(pkg).toMatch(/class="breadcrumb"[^]*Home[^]*Packages[^]*<span>Kiro<\/span>/);
    expect(topbar(read(sub.out, "updates/kiro-sample-12/index.html"))).toContain('class="breadcrumb"');
  });
});

describe("language switch", () => {
  it("every English page has a Japanese counterpart and the switcher keeps the page", () => {
    const en = htmlFiles(sub.out).filter((f) => !path.relative(sub.out, f).startsWith("ja" + path.sep) && !f.includes("_astro") && path.basename(f) !== "404.html");
    expect(en.length).toBeGreaterThan(15);
    for (const f of en) {
      const rel = path.relative(sub.out, f);
      expect(fs.existsSync(path.join(sub.out, "ja", rel)), rel).toBe(true);
      const dir = path.dirname(rel) === "." ? "" : path.dirname(rel) + "/";
      expect(fs.readFileSync(f, "utf8"), rel).toContain(`href="${BASE}ja/${dir}" hreflang="ja"`);
    }
  });
});

describe("one language per page", () => {
  const leaves = (o: unknown): string[] => (typeof o === "string" ? [o] : typeof o === "object" && o !== null ? Object.values(o).flatMap(leaves) : []);
  const cjk = /[\u3040-\u30ff\u4e00-\u9fff]/;
  const PAGES = ["index.html", "updates/index.html", "packages/aidlc/index.html", "packages/kiro/index.html", "about/index.html"];
  const text = (html: string) => html.replace(/<(script|style)[^>]*>[\s\S]*?<\/\1>/g, "").replace(/<[^>]+>/g, "\n");

  it("English pages contain no Japanese characters", () => {
    for (const rel of PAGES) expect(text(read(sub.out, rel)), rel).not.toMatch(cjk);
  });
  it("Japanese pages contain no English dashboard strings", async () => {
    const { enUi, jaUi } = await import("../src/lib/i18n-ui");
    const en = leaves(enUi);
    const ja = new Set(leaves(jaUi));
    const jaAll = [...ja];
    const onlyEn = en.filter((s) => s.length >= 8 && !ja.has(s) && !s.includes("{") && !jaAll.some((j) => j.includes(s)));
    expect(onlyEn.length).toBeGreaterThan(20);
    for (const rel of PAGES) {
      const html = text(read(sub.out, "ja/" + rel));
      for (const s of onlyEn) expect(html, `${rel}: ${s}`).not.toContain(s);
    }
  });
});
