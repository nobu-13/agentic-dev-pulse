// Viewport checks. NOT_EXECUTED in this repository's CI: no Playwright or Chromium is installed (vitest ignores this file).
// To run: npm i -D @playwright/test, npx playwright install chromium, then
//   ADP_BASE_URL=http://localhost:4321/ npx playwright test tests/browser/viewports.playwright.mjs
// after serving a build (npm run preview).
import { expect, test } from "@playwright/test";

const BASE = process.env.ADP_BASE_URL ?? "http://localhost:4321/";
const WIDTHS = [360, 375, 768, 1440];
const PAGES = ["", "updates/aidlc-release-v2.11.5/", "ja/", "ja/updates/aidlc-release-v2.11.5/"];

for (const width of WIDTHS) {
  for (const page of PAGES) {
    test(`no horizontal overflow at ${width}px: ${page || "home"}`, async ({ browser }) => {
      const ctx = await browser.newContext({ viewport: { width, height: 800 } });
      const p = await ctx.newPage();
      await p.goto(BASE + page);
      const overflow = await p.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
      expect(overflow).toBeLessThanOrEqual(0);
      await ctx.close();
    });
  }
}

test("detail page shows FACT, INFERENCE and UNKNOWN labels", async ({ page }) => {
  await page.goto(BASE + "updates/aidlc-release-v2.11.5/");
  for (const k of ["fact", "inference", "unknown"]) await expect(page.locator(`.kind-${k}`).first()).toBeVisible();
});
