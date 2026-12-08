import { describe, expect, it } from "vitest";
import { localeHref, otherLang, pagePath, withBase } from "../src/lib/paths";
import { dict } from "../src/lib/i18n";

describe("paths", () => {
  it("prepends the base exactly once", () => {
    expect(withBase("/about/", "/")).toBe("/about/");
    expect(withBase("/about/", "/repo/")).toBe("/repo/about/");
    expect(withBase("/about/", "/repo")).toBe("/repo/about/");
    expect(withBase("about/", "/repo/")).toBe("/repo/about/");
  });
  it("maps pages to language paths", () => {
    expect(pagePath("en", "")).toBe("/");
    expect(pagePath("ja", "")).toBe("/ja/");
    expect(localeHref("ja", "updates/x/", "/repo/")).toBe("/repo/ja/updates/x/");
    expect(otherLang("en")).toBe("ja");
  });
});

describe("dictionary", () => {
  const keys = (o: unknown, p = ""): string[] =>
    typeof o === "object" && o !== null && !Array.isArray(o)
      ? Object.entries(o).flatMap(([k, v]) => keys(v, p + "." + k))
      : [p];
  it("has the same keys in en and ja", () => expect(keys(dict.ja)).toEqual(keys(dict.en)));
  it("has no empty strings and no em dashes", () => {
    const s = JSON.stringify(dict);
    expect(s).not.toContain('""');
    expect(s).not.toContain("\u2014");
  });
});
