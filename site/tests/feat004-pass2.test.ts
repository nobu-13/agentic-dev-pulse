import { beforeAll, describe, expect, it } from "vitest";
import fs from "node:fs";
import path from "node:path";
import { SITE_ROOT, build, read, type BuildResult } from "./helpers";

// Phase 1.1 FEAT-004 pass 2 (docs/evidence/phase-1.1/content-quality-hardening/feat004-pass2.json): renderer defects that the audit names are gone
// from the pages built from the official data, and the AWS section says that the AWS link of context items is the analysis's reasoning.

let official: BuildResult;
beforeAll(async () => {
  official = await build("feat004-pass2-off", { data: path.resolve(SITE_ROOT, "..", "data", "site-data"), base: "/", requirePublished: true, env: { ADP_SITE_URL: "" } });
}, 1200000);

const text = (html: string) => html.replace(/<(script|style)[\s\S]*?<\/\1>/g, "").replace(/<[^>]+>/g, " ").replace(/&#39;/g, "'").replace(/&quot;/g, '"').replace(/\s+/g, " ");
const ids = () => fs.readdirSync(path.join(official.out, "updates")).filter((d) => d !== "index.html");

describe("feat004 pass 2: renderer", () => {
  it("builds", () => {
    expect(official.status).toBe(0);
  });
  it("the Japanese status line never pairs 'human approved' with 'facts before human check', and shows no internal value", () => {
    for (const id of ids()) {
      const t = text(read(official.out, `ja/updates/${id}/index.html`));
      expect(t).not.toMatch(/人間承認済み.{0,30}確認前/);
      expect(t).not.toMatch(/NOT_MEASURED/);
      expect(t).not.toMatch(/モデル: ?UNKNOWN/);
    }
  });
  it("no page shows the English method sentence on the Japanese side or an internal ticket or field name", () => {
    for (const id of ids()) {
      expect(text(read(official.out, `ja/updates/${id}/index.html`))).not.toContain("Written by the Kiro agent from the input bundle");
      for (const lang of ["", "ja/"]) expect(text(read(official.out, `${lang}updates/${id}/index.html`))).not.toMatch(/FEAT-003|source_metadata\.content_revision/);
    }
  });
  it("the AWS header never says 'none' in Japanese", () => {
    for (const id of ids()) expect(text(read(official.out, `ja/updates/${id}/index.html`))).not.toMatch(/AWS への影響 ?なし/);
  });
  it("the AWS section of a page whose impact is context only carries the note in both languages, and a page with a direct impact does not", () => {
    let withNote = 0;
    let without = 0;
    for (const id of ids()) {
      for (const [lang, marker] of [["", "The AWS link in the items below is this analysis's reasoning"], ["ja/", "以下の項目にある AWS との結び付きは、変更内容からのこの分析の推論"]] as const) {
        const html = read(official.out, `${lang}updates/${id}/index.html`);
        const has = html.includes("data-aws-context-note");
        expect(has).toBe(text(html).includes(marker));
        if (lang === "") (has ? withNote++ : without++);
      }
    }
    expect(withNote).toBeGreaterThan(0);
    expect(without).toBeGreaterThan(0);
  });
});
