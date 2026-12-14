// TDC WP9: L-004 (search submit hit area), A-015 (glossary definitions name their version and commit), WP4 scope note for pinned files.
import { describe, expect, it } from "vitest";
import fs from "node:fs";
import path from "node:path";
import { parseGlossary } from "../src/lib/glossary";
import { enUi, jaUi } from "../src/lib/i18n-ui";

const dict = { en: enUi, ja: jaUi };
import { SITE_ROOT } from "./helpers";

const read = (p: string) => fs.readFileSync(path.join(SITE_ROOT, p), "utf8");

describe("L-004 search submit", () => {
  it("the search icon is the submit button and the visually hidden 16x6px submit is gone", () => {
    const base = read("src/layouts/Base.astro");
    expect(base).toMatch(/<button type="submit" class="gs-submit" aria-label=\{d\.shell\.searchSubmit\}><Icon name="search" size=\{18\} class="gs-icon" \/><\/button>/);
    expect(base).not.toContain('<button type="submit" class="visually-hidden">');
  });
  it("the button has a 2rem (32px) box, at least the 24px target size", () => {
    const css = read("src/styles/global.css");
    const rule = css.match(/\.global-search \.gs-submit \{[^}]*\}/)?.[0] ?? "";
    expect(rule).toContain("inline-size: 2rem");
    expect(rule).toContain("block-size: 2rem");
    expect(css).toMatch(/\.global-search \.gs-submit:focus-visible \{[^}]*outline: 2px solid/);
  });
});

describe("A-015 glossary version", () => {
  it("parses the source commit and keeps it empty when it is not a full SHA", () => {
    const entry = (commit: unknown) => ({ entries: [{ term: "Gate", status: "VERIFIED_OFFICIAL", definition_en: "A gate.", source: { url: "https://github.com/o/r/blob/x/docs/g.md", commit }, applicability: { observed_in_version: "2.12.0" } }] });
    expect(parseGlossary(entry("a".repeat(40)))[0].sourceCommit).toBe("a".repeat(40));
    expect(parseGlossary(entry("main"))[0].sourceCommit).toBe("");
  });
  it("every verified aidlc entry carries a version and a pinned commit to show", () => {
    const raw = JSON.parse(fs.readFileSync(path.join(SITE_ROOT, "..", "packages", "aidlc", "glossary.json"), "utf8"));
    for (const g of parseGlossary(raw)) {
      expect(g.observedInVersion, g.term).toMatch(/^\d+\.\d+\.\d+$/);
      expect(g.sourceCommit, g.term).toMatch(/^[0-9a-f]{40}$/);
    }
  });
  it("the article wording no longer hides which version a definition is from", () => {
    for (const lang of ["en", "ja"] as const) {
      const a = dict[lang].article as Record<string, string>;
      expect(a.termAsOf).toContain("{version}");
      expect(a.termAsOf).toContain("{commit}");
    }
    expect((dict.en.article as Record<string, string>).termsDefined).toContain("not checked against this article's version");
    expect((dict.ja.article as Record<string, string>).termsDefined).toContain("この記事のバージョンの定義とは照合しておらず");
  });
});

describe("WP4 scope note", () => {
  it("names pinned files only through a template that both languages carry", () => {
    for (const lang of ["en", "ja"] as const) expect((dict[lang].article as Record<string, string>).pinnedScopeNote).toContain("{files}");
  });
});

describe("WP4 AWS badge for a stated product dependency", () => {
  it("PRODUCT_AWS_DEPENDENCY is shown as a stated dependency, below a direct impact and above contextual", async () => {
    const { awsImpactKey } = await import("../src/lib/analysis");
    const { changeCounts } = await import("../src/lib/updates");
    const rec = (classes: string[]) => ({ record: { claims: classes.map((k, i) => ({ claim_id: "c" + i, kind: "FACT", classification: "UNKNOWN", aws_impact_class: k })) } }) as never;
    expect(awsImpactKey("ANALYZED", changeCounts(rec(["PRODUCT_AWS_DEPENDENCY", "NOT_STATED"])), false)).toBe("dependency");
    expect(awsImpactKey("ANALYZED", changeCounts(rec(["PRODUCT_AWS_DEPENDENCY", "DIRECT_USER_AWS_IMPACT"])), false)).toBe("direct");
    expect(awsImpactKey("ANALYZED", changeCounts(rec(["NOT_STATED"])), false)).toBe("notStated");
    expect(changeCounts(rec(["NOT_STATED"]))).toEqual({ direct: 0, contextual: 0, unknown: 0 });
    for (const ui of [enUi, jaUi]) expect((ui.article as Record<string, string>).awsDependency).toBeTruthy();
  });
});
