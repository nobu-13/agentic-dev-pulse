import { beforeAll, describe, expect, it } from "vitest";
import path from "node:path";
import { harnesses } from "../src/config/harnesses";
import { FIXTURES, build, read, type BuildResult } from "./helpers";

// Phase 2.1 WP16: the five planned harnesses are non-link items at the end of the Packages list (no separate group).
let b: BuildResult;
beforeAll(async () => {
  b = await build("harness-nav", { data: path.join(FIXTURES, "many"), base: "/agentic-dev-pulse/" });
});

const packages = (html: string) => html.match(/<details class="nav-group" open data-nav="packages">[\s\S]*?<\/details>/)?.[0] ?? "";

describe("harness navigation", () => {
  it("config lists the five harnesses in the requested order", () => {
    expect(harnesses.map((h) => h.label)).toEqual(["Claude Code", "Codex CLI", "Cursor", "opencode", "GitHub Copilot"]);
  });
  it("has no separate Harnesses group or note, EN and JA", () => {
    expect(b.status, b.log).toBe(0);
    for (const file of ["index.html", "ja/index.html"]) {
      const html = read(b.out, file);
      expect(html).not.toContain('data-nav="harnesses"');
      expect(html).not.toContain("data-harness-list");
      expect(html).not.toContain("data-harness-note");
      expect(html).not.toContain("nav-note");
    }
  });
  it("lists the harnesses inside Packages after the package links as non-link items marked Coming soon / 提供予定, EN and JA", () => {
    for (const [file, pill] of [
      ["index.html", "Coming soon"],
      ["ja/index.html", "提供予定"],
    ]) {
      const pk = packages(read(b.out, file));
      expect(pk, file).toContain("data-package-list");
      const items = [...pk.matchAll(/<li>([\s\S]*?)<\/li>/g)].map((m) => m[1]);
      const links = items.filter((i) => i.includes("<a "));
      const planned = items.filter((i) => !i.includes("<a "));
      expect(items, file).toHaveLength(links.length + 5);
      expect(planned).toHaveLength(5);
      expect(items.slice(-5)).toEqual(planned);
      for (const [i, h] of harnesses.entries()) {
        expect(planned[i]).toContain(`data-harness="${h.id}"`);
        expect(planned[i]).toContain(h.label);
        expect(planned[i]).toContain('class="nav-child nav-child-planned"');
        expect(planned[i]).toContain('aria-disabled="true"');
        expect(planned[i]).toContain(`data-harness-status="planned">${pill}<`);
        expect(planned[i]).not.toMatch(/href=|tabindex|<a |<button/);
      }
      for (const l of links) expect(l).not.toContain("data-harness");
    }
  });
  it("keeps harnesses out of the package links and package registry markers", () => {
    const pk = packages(read(b.out, "index.html"));
    expect([...pk.matchAll(/data-package="/g)].length).toBe([...pk.matchAll(/<a /g)].length);
    expect(pk).not.toMatch(/data-package="(claude-code|codex-cli|cursor|opencode|github-copilot)"/);
  });
});
