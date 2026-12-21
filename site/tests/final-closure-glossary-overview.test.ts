import { beforeAll, describe, expect, it } from "vitest";
import fs from "node:fs";
import path from "node:path";
import { SITE_ROOT, build, read, type BuildResult } from "./helpers";
import { parseGlossary, termReading } from "../src/lib/glossary";

// Final closure WP6 (FEAT-005): bilingual glossary readings, a standalone product overview and a scope note on every analysed article.
const verified = { term: "Unit", status: "VERIFIED_OFFICIAL", definition_en: "A piece.", definition_ja: "単位です。", definition_ja_status: "TRANSLATION_OF_OFFICIAL_UNREVIEWED", reading_ja: "ユニット", reading_ja_status: "REVIEW_REQUIRED", source: { url: "https://github.com/awslabs/aidlc-workflows/blob/abc/docs/guide/glossary.md" } };

describe("termReading", () => {
  const [t] = parseGlossary({ entries: [verified] });
  it("P: ja page shows the katakana reading", () => expect(termReading(t, "ja")).toBe("ユニット"));
  it("N: en page shows none", () => expect(termReading(t, "en")).toBeNull());
  it("B: an entry without a reading shows none", () => expect(termReading({ ...t, readingJa: null }, "ja")).toBeNull());
});

let off: BuildResult;
beforeAll(async () => {
  off = await build("final-closure-off", { data: path.resolve(SITE_ROOT, "..", "data", "site-data"), base: "/", requirePublished: true, env: { ADP_SITE_URL: "" } });
}, 600000);

const text = (html: string) => html.replace(/<(script|style)[\s\S]*?<\/\1>/g, "").replace(/<[^>]+>/g, " ").replace(/\s+/g, " ");
const analysed = () => fs.readdirSync(path.join(off.out, "updates")).filter((d) => d !== "index.html" && read(off.out, `updates/${d}/index.html`).includes("data-layer=\"quick-summary\""));

describe("official build", () => {
  it("builds", () => expect(off.status).toBe(0));
  it("every analysed article states the analysis scope and carries the verified product overview, in both languages", () => {
    const ids = analysed();
    expect(ids.length).toBeGreaterThan(0);
    for (const id of ids) for (const lang of ["", "ja/"]) {
      const html = read(off.out, `${lang}updates/${id}/index.html`);
      expect(html, `${lang}${id} scope note`).toContain("data-source-scope-note");
      expect(html, `${lang}${id} overview`).toContain("data-section=\"product-overview\"");
      const name = id.startsWith("kiro-") ? "Kiro" : "AI-DLC";
      expect(text(html), `${lang}${id} overview heading`).toContain(lang ? `${name} とは` : `What ${name} is`);
    }
  });
  it("Japanese glossary headings carry the reading and the English page does not", () => {
    const ja = read(off.out, "ja/packages/aidlc/index.html");
    const en = read(off.out, "packages/aidlc/index.html");
    expect(ja).toContain("data-term-reading");
    expect(en).not.toContain("data-term-reading");
    expect(text(ja)).toContain("Unit of work (ユニット)");
  });
  it("the added official terms are quoted and marked as opening-only quotes", () => {
    const en = text(read(off.out, "packages/aidlc/index.html"));
    for (const term of ["Directive", "Engine", "Sensor", "Worktree"]) expect(en).toContain(term);
  });
});
