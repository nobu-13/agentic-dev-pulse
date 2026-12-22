import { beforeAll, describe, expect, it } from "vitest";
import path from "node:path";
import { harnesses } from "../src/config/harnesses";
import { FIXTURES, build, read, type BuildResult } from "./helpers";

// Phase 2.1 WP14: Harnesses group in the sidebar, planned items only (no links).
let b: BuildResult;
beforeAll(async () => {
  b = await build("harness-nav", { data: path.join(FIXTURES, "many"), base: "/agentic-dev-pulse/" });
});

const group = (html: string) => html.match(/<details class="nav-group" open data-nav="harnesses">[\s\S]*?<\/details>/)?.[0] ?? "";

describe("harness navigation", () => {
  it("config lists the five harnesses in the requested order", () => {
    expect(harnesses.map((h) => h.label)).toEqual(["Claude Code", "Codex CLI", "Cursor", "opencode", "GitHub Copilot"]);
  });
  it("renders a Harnesses group after Packages with five non-link items marked Planned / 提供予定, EN and JA", () => {
    expect(b.status, b.log).toBe(0);
    for (const [file, title, planned, note] of [
      ["index.html", "Harnesses", "Planned", "Timing is not decided"],
      ["ja/index.html", "ハーネス", "提供予定", "時期は未定です"],
    ]) {
      const html = read(b.out, file);
      const g = group(html);
      expect(g, file).toContain(title);
      expect(g).not.toContain("<a ");
      expect(g).not.toContain("href=");
      expect([...g.matchAll(/data-harness="/g)]).toHaveLength(5);
      expect([...g.matchAll(new RegExp(`data-harness-status="planned">${planned}<`, "g"))]).toHaveLength(5);
      expect([...g.matchAll(/aria-disabled="true"/g)]).toHaveLength(5);
      expect(g).toContain(note);
      expect(html.indexOf('data-nav="packages"')).toBeLessThan(html.indexOf('data-nav="harnesses"'));
    }
  });
  it("leaves the Packages group as it was (package links only, no harness items)", () => {
    const html = read(b.out, "index.html");
    const pk = html.match(/<details class="nav-group" open data-nav="packages">[\s\S]*?<\/details>/)?.[0] ?? "";
    expect(pk).toContain("data-package-list");
    expect(pk).not.toContain("data-harness");
  });
});
