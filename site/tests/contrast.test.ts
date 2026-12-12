import { describe, expect, it } from "vitest";
import fs from "node:fs";
import path from "node:path";
import { SITE_ROOT } from "./helpers";

// WCAG 2.x contrast ratio of the palette tokens that carry text. Colours are read from tokens.css, not copied.
const tokens = fs.readFileSync(path.join(SITE_ROOT, "src/styles/tokens.css"), "utf8");
const color = (name: string): string => {
  const m = tokens.match(new RegExp(`--${name}:\\s*(#[0-9a-fA-F]{6})`));
  if (!m) throw new Error(`token --${name} not found`);
  return m[1];
};
const lin = (c: number) => { const s = c / 255; return s <= 0.03928 ? s / 12.92 : ((s + 0.055) / 1.055) ** 2.4; };
export function luminance(hex: string): number {
  const n = parseInt(hex.slice(1), 16);
  return 0.2126 * lin((n >> 16) & 255) + 0.7152 * lin((n >> 8) & 255) + 0.0722 * lin(n & 255);
}
export function ratio(fg: string, bg: string): number {
  const [a, b] = [luminance(fg), luminance(bg)].sort((x, y) => y - x);
  return (a + 0.05) / (b + 0.05);
}

const BACKGROUNDS = ["canvas", "sidebar", "surface"];
const TEXTS = ["text", "text-secondary", "accent", "success", "warning", "error", "info"];

describe("WCAG AA text contrast of the palette tokens", () => {
  for (const bg of BACKGROUNDS) {
    for (const fg of TEXTS) {
      it(`--${fg} on --${bg} is at least 4.5:1`, () => {
        const r = ratio(color(fg), color(bg));
        console.log(`contrast ${fg} on ${bg}: ${r.toFixed(2)}`);
        expect(r).toBeGreaterThanOrEqual(4.5);
      });
    }
  }
  it("--on-primary text on the primary fill (buttons, current nav item) background is at least 4.5:1", () => {
    const r = ratio(color("on-primary"), color("primary"));
    console.log(`contrast on-primary on primary: ${r.toFixed(2)}`);
    expect(r).toBeGreaterThanOrEqual(4.5);
  });
  it("the primary text colour is why --on-primary exists: --text on --primary is below 4.5:1", () => {
    expect(ratio(color("text"), color("primary"))).toBeLessThan(4.5);
  });
  it("the border token is only a divider (non-text); its ratio is reported for the record", () => {
    console.log(`contrast border on canvas: ${ratio(color("border"), color("canvas")).toFixed(2)}`);
    expect(ratio(color("border"), color("canvas"))).toBeGreaterThan(1);
  });
});
