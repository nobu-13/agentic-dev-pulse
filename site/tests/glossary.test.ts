import { describe, expect, it } from "vitest";
import { glossaryText, loadGlossary, parseGlossary } from "../src/lib/glossary";

// Phase 1.1 WP6. An unverified definition is never rendered as fact.
const verified = { term: "Bolt", status: "VERIFIED_OFFICIAL", definition_en: "A planned slice.", definition_ja: "計画された単位。", definition_ja_status: "TRANSLATION_OF_OFFICIAL_UNREVIEWED", source: { url: "https://github.com/awslabs/aidlc-workflows/blob/abc/docs/guide/glossary.md" }, applicability: { observed_in_version: "2.12.0" } };

describe("parseGlossary", () => {
  it("P: keeps a verified entry", () => expect(parseGlossary({ entries: [verified] }).map((t) => t.term)).toEqual(["Bolt"]));
  it("N: drops UNVERIFIED_DEFINITION, missing definition and non-https source", () => {
    const e = [{ term: "A", status: "UNVERIFIED_DEFINITION" }, { ...verified, term: "B", definition_en: "" }, { ...verified, term: "C", source: { url: "http://x" } }];
    expect(parseGlossary({ entries: e })).toEqual([]);
  });
  it("B: garbage input gives an empty list", () => {
    expect(parseGlossary(null)).toEqual([]);
    expect(parseGlossary({ entries: "x" })).toEqual([]);
  });
});

describe("glossaryText", () => {
  const [t] = parseGlossary({ entries: [verified] });
  it("P: ja page uses the translation", () => expect(glossaryText(t, "ja")).toEqual({ text: "計画された単位。", lang: "ja", fallback: false }));
  it("B: ja page without translation shows marked English", () => expect(glossaryText({ ...t, definitionJa: null }, "ja").fallback).toBe(true));
  it("P: en page uses the quote", () => expect(glossaryText(t, "en").lang).toBe("en"));
});

describe("shipped glossary", () => {
  it("R: aidlc glossary has the required terms and a source for each", () => {
    const g = loadGlossary("aidlc");
    for (const term of ["AI-DLC", "Harness", "Unit", "Bolt", "Intent", "Scope", "Gate", "Guard Policy", "Phase", "Conductor", "Native Install", "Copy Channel"])
      expect(g.map((x) => x.term)).toContain(term);
    expect(g.every((x) => x.sourceUrl.startsWith("https://github.com/awslabs/aidlc-workflows/"))).toBe(true);
  });
  it("R: Construction has no official glossary entry, so it is not rendered; the Phase entry quotes only the Phase definition", () => {
    const g = loadGlossary("aidlc");
    expect(g.map((x) => x.term)).not.toContain("Construction");
    const phase = g.find((x) => x.term === "Phase")!;
    expect(phase.definitionEn.startsWith("One of the 5 major divisions of the lifecycle:")).toBe(true);
    expect(g.filter((x) => x.definitionEn.startsWith("One of the 5 major divisions")).map((x) => x.term)).toEqual(["Phase"]);
  });
  it("R: Harness quotes the complete first sentence of the official entry", () => {
    expect(loadGlossary("aidlc").find((x) => x.term === "Harness")!.definitionEn).toContain("rendered onto.");
  });
  it("N: a package id with path characters is refused", () => expect(loadGlossary("../x")).toEqual([]));
});
