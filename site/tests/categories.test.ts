import { describe, expect, it } from "vitest";
import { categoryLabel, filterCategories, idCategoryOf, sortCategories } from "../src/lib/categories";
import { filterItems } from "../src/lib/filters";
import { packageDescription } from "../src/lib/display";

const rec = (update_id: string, pkg = "kiro") => ({ update_id, package: pkg, primary_category: null, related_categories: [] as string[] });

describe("Kiro list categories", () => {
  it("derives the category from the update id", () => {
    const cases: [string, string | null][] = [
      ["kiro-changelog-ide-1-2-3", "ide"], ["kiro-changelog-cli-3-13", "cli"], ["kiro-changelog-web-x", "web"], ["kiro-changelog-crew-x", "crew"],
      ["kiro-changelog-models-x", "models"], ["kiro-changelog-general-x", "general"], ["kiro-changelog-extensions-x", "extensions"],
      ["kiro-changelog-mobile-x", "mobile"], ["kiro-blog-agents-run-for-days", "blog"], ["kiro-tag-v0-16-0", "crew"], ["kiro-changelog-powers-x", null],
    ];
    for (const [id, want] of cases) expect(idCategoryOf(id, "kiro")).toBe(want);
  });
  it("leaves AI-DLC records without a derived category", () => {
    expect(idCategoryOf("aidlc-metadata-only-v0.1.0", "aidlc")).toBeNull();
    expect(idCategoryOf("kiro-blog-x", "aidlc")).toBeNull();
    expect(filterCategories(rec("aidlc-x", "aidlc"))).toEqual([]);
  });
  it("keeps a record's own categories and adds the derived one once", () => {
    expect(filterCategories({ ...rec("kiro-blog-x"), primary_category: "blog", related_categories: ["security"] })).toEqual(["blog", "security"]);
    expect(filterCategories(rec("kiro-blog-x"))).toEqual(["blog"]);
  });
  it("filters the list by category together with search and package", () => {
    const mk = (id: string, pkg: string, searchText: string) => ({ package: pkg, categories: filterCategories(rec(id, pkg)), searchText });
    const items = [mk("kiro-changelog-cli-a", "kiro", "kiro cli agent"), mk("kiro-blog-b", "kiro", "kiro blog agent"), mk("aidlc-c", "aidlc", "agent")];
    expect(filterItems(items, { package: "", category: "cli" })).toHaveLength(1);
    expect(filterItems(items, { package: "", category: "blog", search: "agent" })).toHaveLength(1);
    expect(filterItems(items, { package: "aidlc", category: "cli" })).toHaveLength(0);
  });
  it("orders and labels categories in en and ja", () => {
    expect(sortCategories(["blog", "zz", "cli", "ide", "crew"])).toEqual(["ide", "cli", "crew", "blog", "zz"]);
    expect(categoryLabel("ide", "en")).toBe("IDE");
    expect(categoryLabel("blog", "en")).toBe("Blog");
    expect(categoryLabel("blog", "ja")).toBe("ブログ");
    expect(categoryLabel("powers", "en")).toBe("powers");
  });
  it("describes Kiro as more than Crew, with partial coverage", () => {
    for (const lang of ["en", "ja"] as const) {
      const text = packageDescription("kiro", lang) ?? "";
      expect(text).toContain("IDE");
      expect(text).toContain("Powers");
      expect(text).toContain("Crew");
    }
    expect(packageDescription("kiro", "en")).not.toContain("Currently tracked");
  });
});
