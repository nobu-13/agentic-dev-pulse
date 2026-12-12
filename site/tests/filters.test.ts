import { describe, expect, it } from "vitest";
import { filterItems, itemCategories, matchesFilter, uniqueSorted } from "../src/lib/filters";

const items = [
  { package: "aidlc", categories: ["release", "docs"] },
  { package: "kiro", categories: ["security"] },
  { package: "kiro", categories: [] },
];
describe("filters", () => {
  it("returns all with empty filters", () => expect(filterItems(items, { package: "", category: "" })).toHaveLength(3));
  it("filters by package", () => expect(filterItems(items, { package: "kiro", category: "" })).toHaveLength(2));
  it("filters by category including related ones", () => {
    expect(filterItems(items, { package: "", category: "docs" })).toEqual([items[0]]);
  });
  it("combines both filters with AND", () => {
    expect(filterItems(items, { package: "kiro", category: "docs" })).toEqual([]);
    expect(matchesFilter(items[1], { package: "kiro", category: "security" })).toBe(true);
  });
  it("lists categories from primary and related, deduplicated", () => {
    expect(itemCategories({ primary_category: "a", related_categories: ["b", "a"] })).toEqual(["a", "b"]);
    expect(itemCategories({ primary_category: null, related_categories: [] })).toEqual([]);
    expect(uniqueSorted(["b", "", "a", "b"])).toEqual(["a", "b"]);
  });
});
