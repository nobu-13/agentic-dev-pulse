import { describe, expect, it } from "vitest";
import fs from "node:fs";
import path from "node:path";
import { SITE_ROOT } from "./helpers";

const css = fs.readFileSync(path.join(SITE_ROOT, "src/styles/global.css"), "utf8");
const layout = fs.readFileSync(path.join(SITE_ROOT, "src/layouts/Base.astro"), "utf8");

describe("mobile-first CSS", () => {
  it("sets a viewport meta tag", () => expect(layout).toContain('name="viewport" content="width=device-width, initial-scale=1"'));
  it("uses only min-width media queries for layout", () => {
    const queries = [...css.matchAll(/@media\s*([^{]+)\{/g)].map((m) => m[1].trim());
    expect(queries.some((q) => q.includes("min-width"))).toBe(true);
    expect(queries.every((q) => q.includes("min-width") || q.includes("prefers-color-scheme"))).toBe(true);
  });
  it("has no fixed pixel widths on layout containers", () => {
    const widths = [...css.matchAll(/(?:^|[;{\s])(?:min-)?width:\s*(\d+(?:\.\d+)?)px/g)];
    expect(widths).toEqual([]);
    expect([...css.matchAll(/(?<!max-)(?<!min-)width:\s*(\d+)(?:px|rem)/g)].length).toBe(0);
  });
  it("supports dark mode through variables", () => {
    expect(css).toContain("prefers-color-scheme: dark");
    expect(css).toMatch(/--bg:/);
  });
  it("loads nothing from other origins", () => {
    expect(css).not.toMatch(/url\(\s*["']?https?:/);
    expect(css).not.toMatch(/@import/);
  });
});
