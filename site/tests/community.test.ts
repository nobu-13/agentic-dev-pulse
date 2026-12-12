import { describe, expect, it } from "vitest";
import fs from "node:fs";
import path from "node:path";
import { giscus, repository } from "../src/config/community";

const REPO_ROOT = path.resolve(__dirname, "..", "..");

describe("community config (giscus is a disabled placeholder)", () => {
  it("is disabled with empty identifiers", () => {
    expect(giscus.enabled).toBe(false);
    expect(giscus.repo).toBe("");
    expect(giscus.repoId).toBe("");
    expect(giscus.category).toBe("");
    expect(giscus.categoryId).toBe("");
  });
  it("component loads no external script", () => {
    const src = fs.readFileSync(path.join(__dirname, "..", "src", "components", "Giscus.astro"), "utf8");
    expect(src).not.toMatch(/<script/);
    expect(src).not.toContain("giscus.app");
  });
  it("correction template named in config exists and covers deletion requests", () => {
    const f = path.join(REPO_ROOT, ".github", "ISSUE_TEMPLATE", repository.correctionTemplate);
    expect(fs.existsSync(f)).toBe(true);
    expect(fs.readFileSync(f, "utf8")).toContain("Deletion request");
  });
});
