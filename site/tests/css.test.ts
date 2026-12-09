import { describe, expect, it } from "vitest";
import fs from "node:fs";
import path from "node:path";
import { SITE_ROOT } from "./helpers";

const read = (p: string) => fs.readFileSync(path.join(SITE_ROOT, p), "utf8");
const tokens = read("src/styles/tokens.css");
const global = read("src/styles/global.css");
const css = tokens + "\n" + global;
const layout = read("src/layouts/Base.astro");

const PALETTE: Record<string, string> = {
  canvas: "#101014", sidebar: "#19191F", surface: "#222229", border: "#303039", primary: "#9146FF", accent: "#B68AFF",
  text: "#F5F5F7", "text-secondary": "#A1A1AA", success: "#34D399", warning: "#FBBF24", error: "#F87171", info: "#60A5FA",
};

describe("mobile-first CSS", () => {
  it("sets a viewport meta tag", () => expect(layout).toContain('name="viewport" content="width=device-width, initial-scale=1"'));
  it("uses only min-width media queries for layout", () => {
    const queries = [...css.matchAll(/@media\s*([^{]+)\{/g)].map((m) => m[1].trim());
    expect(queries.some((q) => q.includes("min-width"))).toBe(true);
    expect(queries.every((q) => q.includes("min-width") || q.includes("prefers-reduced-motion"))).toBe(true);
  });
  it("has no fixed pixel widths on layout containers", () => {
    expect([...css.matchAll(/(?:^|[;{\s])(?:min-|max-)?width:\s*(\d+(?:\.\d+)?)px/g)]).toEqual([]);
    expect([...css.matchAll(/(?<!max-)(?<!min-)width:\s*(\d+)(?:px|rem)/g)].length).toBe(0);
  });
  it("keeps the sidebar width in a custom property", () => {
    expect(tokens).toMatch(/--sidebar-w:\s*240px/);
    expect(global).toContain("var(--sidebar-w)");
  });
});

describe("design tokens", () => {
  it("defines each of the twelve palette values exactly once", () => {
    for (const [name, hex] of Object.entries(PALETTE)) {
      const defs = [...css.matchAll(new RegExp(`--${name}:\\s*([^;]+);`, "g"))];
      expect(defs.length, name).toBe(1);
      expect(defs[0][1].trim().toLowerCase(), name).toBe(hex.toLowerCase());
    }
  });
  it("uses no other colour literal anywhere", () => {
    const withoutPalette = css.replace(/--[a-z-]+:\s*#[0-9a-fA-F]{6};/g, "");
    expect(withoutPalette).not.toMatch(/#[0-9a-fA-F]{3,8}\b/);
    expect(withoutPalette).not.toMatch(/\b(?:rgb|rgba|hsl|hsla)\(/);
  });
  it("is dark only with visible focus rings and reduced motion support", () => {
    expect(tokens).toContain("color-scheme: dark");
    expect(css).not.toContain("prefers-color-scheme");
    expect(global).toContain(":focus-visible");
    expect(global).toContain("prefers-reduced-motion");
  });
  it("loads nothing from other origins", () => {
    expect(css).not.toMatch(/url\(\s*["']?(?:https?:)?\/\//);
    expect(css).not.toMatch(/@import/);
  });
});
