import { describe, expect, it } from "vitest";
import { divisionDisplayName, divisionIcon, lineupColumns, packageDescription, packageDisplayName, prettifyId, sourceDisplayName, sourceKind, typeDisplayName } from "../src/lib/display";
import { buildRegistry, packageName } from "../src/lib/packages";
import { dict } from "../src/lib/i18n";
import { enUi, jaUi } from "../src/lib/i18n-ui";

describe("package display names", () => {
  it("maps known ids", () => {
    expect(packageDisplayName("aidlc", "AIDLC")).toBe("AI-DLC");
    expect(packageDisplayName("kiro", "kiro")).toBe("Kiro");
  });
  it("uses the definition's display name for a future package when it is a real name", () => {
    expect(packageDisplayName("acme-cli", "Acme CLI")).toBe("Acme CLI");
  });
  it("prettifies an id that has no usable name", () => {
    expect(packageDisplayName("zeta")).toBe("Zeta");
    expect(packageDisplayName("my-new_pkg", "my-new_pkg")).toBe("My New Pkg");
    expect(prettifyId("a")).toBe("A");
  });
  it("applies to the registry without changing ids", () => {
    const r = buildRegistry([{ id: "aidlc", display_name: "AIDLC" }, { id: "kiro", display_name: "kiro" }], null, ["zeta"]);
    expect(r.map((p) => [p.id, p.displayName])).toEqual([["aidlc", "AI-DLC"], ["kiro", "Kiro"], ["zeta", "Zeta"]]);
  });
  it("packageName works for ids in the repository and for unknown ids", () => {
    expect(packageName("aidlc")).toBe("AI-DLC");
    expect(packageName("kiro")).toBe("Kiro");
    expect(packageName("future-tool")).toBe("Future Tool");
  });
});

describe("division display names", () => {
  it("names the Kiro divisions", () => {
    expect(["ide", "cli", "web", "crew", "powers"].map(divisionDisplayName)).toEqual(["IDE", "CLI", "Web", "Crew", "Powers"]);
  });
  it("handles a future division key", () => {
    expect(divisionDisplayName("mobile-app")).toBe("Mobile App");
  });
});

function keys(o: unknown, prefix = ""): string[] {
  if (typeof o !== "object" || o === null) return [prefix];
  return Object.entries(o).flatMap(([k, v]) => keys(v, prefix ? `${prefix}.${k}` : k));
}

describe("locale parity", () => {
  it("en and ja dictionaries have identical key sets", () => {
    expect(keys(dict.ja).sort()).toEqual(keys(dict.en).sort());
  });
  it("en and ja dashboard strings have identical key sets", () => {
    expect(keys(jaUi).sort()).toEqual(keys(enUi).sort());
  });
  it("no string is empty", () => {
    for (const l of ["en", "ja"] as const) for (const k of keys(dict[l])) {
      const v = k.split(".").reduce((a: any, p) => a[p], dict[l]);
      expect(typeof v === "string" ? v.length : 1, `${l}.${k}`).toBeGreaterThan(0);
    }
  });
});

describe("lineup columns", () => {
  it("puts up to five products in one row and balances more rows", () => {
    expect([0, 1, 2, 3, 4, 5].map((n) => lineupColumns(n))).toEqual([1, 1, 2, 3, 4, 5]);
    expect(lineupColumns(6)).toBe(3);
    expect(lineupColumns(7)).toBe(4);
    expect(lineupColumns(8)).toBe(4);
    expect(lineupColumns(10)).toBe(5);
    expect(lineupColumns(11)).toBe(4);
  });
  it("respects a different maximum", () => expect(lineupColumns(5, 3)).toBe(3));
});

describe("source and division display helpers", () => {
  it("names a source from its id without the package prefix", () => {
    expect(sourceDisplayName("pkg-git-tags", "pkg", "en")).toBe("Git tags");
    expect(sourceDisplayName("pkg-release-meta", "pkg", "ja")).toBe("リリースのメタデータ");
    expect(sourceDisplayName("pkg-crew-git-tags", "pkg", "en")).toBe("Crew Git tags");
  });
  it("prettifies an id with no known words and never returns an empty name", () => {
    expect(sourceDisplayName("pkg-weird-thing", "pkg", "en")).toBe("Weird Thing");
    expect(sourceDisplayName("other", "pkg", "en")).toBe("Other");
    expect(sourceDisplayName("pkg-", "pkg", "en")).not.toBe("");
  });
  it("derives the kind from the method", () => {
    expect([sourceKind("GITHUB_API"), sourceKind("OFFICIAL_FEED"), sourceKind("PERMITTED_WEB"), sourceKind("X")]).toEqual(["github", "feed", "web", "other"]);
  });
  it("has an icon for any division and a generic fallback", () => {
    expect(divisionIcon("ide")).toBe("code");
    expect(divisionIcon("brand-new")).toBe("packages");
  });
  it("returns no description for an unknown package", () => {
    expect(packageDescription("zeta", "en")).toBeNull();
    expect(packageDescription("aidlc", "ja")).toMatch(/AWS/);
  });
  it("reads an update type", () => {
    expect(typeDisplayName("github_release")).toBe("GitHub release");
    expect(typeDisplayName("some_new_type")).toBe("Some New Type");
  });
});
