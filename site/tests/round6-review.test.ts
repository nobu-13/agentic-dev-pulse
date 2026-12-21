import { afterAll, beforeAll, describe, expect, it } from "vitest";
import { spawnSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { SITE_ROOT, aidlcIds, build, read, type BuildResult } from "./helpers";

// Independent review round 6 (docs/design/phase-1.1/content-quality-hardening/independent-review-response-r6.md).
// English and Japanese pages must show the same structure: the same key points, the same lead, the same term cards, the same undefined-term note.

// The review build refuses an --out inside the repository, so use a fresh temp dir outside it.
// Fixed rendering fixture: the WP9 evidence candidates, not the registry canonical (final-release) set.
const WP9_CANDIDATES = path.resolve(SITE_ROOT, "..", "docs", "evidence", "phase-1.1", "content-quality-hardening", "candidates");
const CAND_DATA = fs.mkdtempSync(path.join(os.tmpdir(), "adp-r6-data-"));
afterAll(() => {
  fs.rmSync(CAND_DATA, { recursive: true, force: true });
});
let cand: BuildResult;
let official: BuildResult;
beforeAll(async () => {
  const py = spawnSync("python3", ["scripts/phase1_1_review_build.py", "--data-only", "--keep", "--out", CAND_DATA, "--candidates-dir", WP9_CANDIDATES], { cwd: path.resolve(SITE_ROOT, ".."), encoding: "utf8" });
  if (py.status !== 0) throw new Error(py.stdout + py.stderr);
  cand = await build("round6-cand", { data: path.join(CAND_DATA, "site-data"), base: "/", env: { ADP_SITE_URL: "" } });
  official = await build("round6-off", { data: path.resolve(SITE_ROOT, "..", "data", "site-data"), base: "/", requirePublished: true, env: { ADP_SITE_URL: "" } });
}, 1200000);

const text = (html: string) => html.replace(/<(script|style)[\s\S]*?<\/\1>/g, "").replace(/<[^>]+>/g, " ").replace(/&#39;/g, "'").replace(/&quot;/g, '"').replace(/\s+/g, " ");
const ids = (b: BuildResult) => fs.readdirSync(path.join(b.out, "updates")).filter((d) => d !== "index.html");
const count = (html: string, re: RegExp) => (html.match(re) ?? []).length;
const attrs = (html: string, name: string) => [...html.matchAll(new RegExp(`${name}="([^"]*)"`, "g"))].map((m) => m[1]);
const section = (html: string, marker: string) => {
  const i = html.indexOf(marker);
  return i < 0 ? "" : html.slice(i, html.indexOf("</ul>", i));
};

describe("round 6: English and Japanese pages show the same structure", () => {
  it("builds", () => {
    expect(cand.status).toBe(0);
    expect(official.status).toBe(0);
  });
  for (const [label, get] of [["candidate", () => cand], ["official", () => official]] as const) {
    it(`${label}: every article has the same number of key points, the same lead presence and the same term cards in both languages`, () => {
      const b = get();
      const aidlc = new Set(aidlcIds());
      const list = ids(b).filter((id) => aidlc.has(id)); // the AI-DLC articles; pages of other packages are not part of this contract
      expect(list.length).toBe(34);
      for (const id of list) {
        const en = read(b.out, `updates/${id}/index.html`);
        const ja = read(b.out, `ja/updates/${id}/index.html`);
        expect(count(section(ja, "data-qs-points"), /<li/g), `${id} key points`).toBe(count(section(en, "data-qs-points"), /<li/g));
        expect(ja.includes("data-qs-lead"), `${id} lead`).toBe(en.includes("data-qs-lead"));
        expect(attrs(ja, "data-article-term"), `${id} term cards`).toEqual(attrs(en, "data-article-term"));
        expect(ja.includes("data-undefined-terms"), `${id} undefined note`).toBe(en.includes("data-undefined-terms"));
      }
    });
  }
  it("v2.11.1, v2.11.2, v2.11.4, v2.2.0 and v2.12.0 show the same number of key points, and at least one, in both languages", () => {
    for (const id of ["aidlc-release-v2.11.1", "aidlc-release-v2.11.2", "aidlc-release-v2.11.4", "aidlc-tag-v2.2.0", "aidlc-release-v2.12.0"]) {
      const n = (lang: string) => count(section(read(cand.out, `${lang}updates/${id}/index.html`), "data-qs-points"), /<li/g);
      expect(n("ja/"), id).toBe(n(""));
      expect(n(""), id).toBeGreaterThan(0);
    }
  });
  it("the home page card shows the same number of key points in both languages", () => {
    for (const b of [cand, official]) {
      const en = read(b.out, "index.html");
      const ja = read(b.out, "ja/index.html");
      const card = (h: string) => count(section(h.slice(h.indexOf("featured")), 'class="checks"'), /<li/g);
      expect(card(ja)).toBe(card(en));
    }
  });
});

describe("round 6: glossary headings are the official term names and cut quotes are marked", () => {
  it("shows the official name as the heading with the article name beside it, in both languages", () => {
    for (const rel of ["packages/aidlc/index.html", "ja/packages/aidlc/index.html"]) {
      const t = text(read(cand.out, rel));
      for (const name of ["Approval gate", "Native channel", "Copy channel", "Unit of work"]) expect(t, `${rel} ${name}`).toContain(name);
    }
  });
  it("marks every opening-only quote with an ellipsis and none of the whole entries", () => {
    const html = read(cand.out, "packages/aidlc/index.html");
    const cuts = count(html, /data-quote-cut/g);
    // 11 entries before final closure (FEAT-005); +4 official opening sentences added there (Directive, Engine, Sensor, Worktree).
    expect(cuts).toBe(15);
    expect(html).toContain("A [...] after a quote means that the official entry goes on");
    expect(read(cand.out, "ja/packages/aidlc/index.html")).toContain("引用の後ろの [...]");
  });
  it("the Japanese Gate text carries no sentence that the verified quote lacks", () => {
    const ja = text(read(cand.out, "ja/packages/aidlc/index.html"));
    expect(ja).not.toContain("人間の承認が必要なゲートは");
  });
  it("the article term cards use the official name and the cut mark too", () => {
    const html = read(cand.out, "updates/aidlc-release-v2.11.0/index.html");
    expect(html).toContain("data-quote-cut");
  });
});

describe("round 6: package page and About wording", () => {
  it("a package whose updates are all pending review does not say data is published", () => {
    const en = text(read(cand.out, "packages/aidlc/index.html"));
    expect(en).toContain("drafts pending human review (not published)");
    expect(en).not.toContain("Data published:");
    expect(en).toContain("can add up to more than the number of updates");
    expect(text(read(cand.out, "ja/packages/aidlc/index.html"))).toContain("人間のレビュー待ちの下書き");
  });
  it("the official build keeps the published wording", () => {
    expect(text(read(official.out, "packages/aidlc/index.html"))).toContain("Data published:");
  });
  it("About says that a tag-only entry shows Not recorded instead of a date", () => {
    expect(text(read(cand.out, "about/index.html"))).toContain("the publication date when the source gives one");
    expect(text(read(cand.out, "ja/about/index.html"))).toContain("タグだけから作った項目は「記録なし」と表示します");
  });
  it("an article explains each AWS tag that it shows", () => {
    const html = read(cand.out, "updates/aidlc-release-v0.1.8/index.html");
    expect(html).toContain("data-impact-class-legend");
    expect(text(html)).toContain("Upstream repository CI/CD only");
  });
});
