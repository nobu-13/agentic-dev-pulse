import { describe, expect, it } from "vitest";
import { analysisNoteLines, conditionLine, divisionNoteLine, pickLocalized } from "../src/lib/localize";
import { validateDetail } from "../src/lib/validate";

// Phase 1.1 WP5. P=positive N=negative B=boundary R=regression (English sentences found in JA pages).
describe("pickLocalized", () => {
  it("P: ja page uses the ja text", () => expect(pickLocalized("Hello there", "こんにちは", "ja")).toEqual({ text: "こんにちは", lang: "ja", fallback: false }));
  it("P: en page uses en", () => expect(pickLocalized("Hello there", "こんにちは", "en").lang).toBe("en"));
  it("N: missing ja falls back to marked English", () => expect(pickLocalized("Hello there", undefined, "ja")).toEqual({ text: "Hello there", lang: "en", fallback: true }));
  it("B: blank ja counts as missing; empty en is not a fallback", () => {
    expect(pickLocalized("Hello", "  ", "ja").fallback).toBe(true);
    expect(pickLocalized("", null, "ja").fallback).toBe(false);
  });
});

describe("analysisNoteLines", () => {
  const note = "Written by the Kiro agent from the input bundle. Python validated structure and quote grounding only. After that, the text was edited in a limited way (integrated-content-improvement FEAT-003); this is an edited agent output, not a new analysis. See source_metadata.content_revision for the log.";
  const INTERNAL = /input bundle|Python|FEAT-|source_metadata|integrated-content|入力バンドル/;
  it("R: fixed methodology sentences are plain Japanese and name no internal record", () => {
    const l = analysisNoteLines(note, "ja");
    expect(l.length).toBe(3);
    expect(l.every((x) => x.lang === "ja" && !x.fallback)).toBe(true);
    expect(l.map((x) => x.text).join("")).not.toMatch(INTERNAL);
  });
  it("R: the English reader text names no internal record either (independent review round 2)", () => {
    const l = analysisNoteLines(note, "en");
    expect(l.length).toBe(3);
    expect(l.every((x) => x.lang === "en" && !x.fallback)).toBe(true);
    expect(l.map((x) => x.text).join(" ")).not.toMatch(INTERNAL);
  });
  it("N: an unknown sentence stays English and is marked in ja, unmarked in en", () => {
    expect(analysisNoteLines("Something new was added to the note.", "ja")).toEqual([{ text: "Something new was added to the note.", lang: "en", fallback: true }]);
    expect(analysisNoteLines("Something new was added to the note.", "en")).toEqual([{ text: "Something new was added to the note.", lang: "en", fallback: false }]);
  });
  it("B: empty note gives nothing", () => {
    expect(analysisNoteLines("", "ja")).toEqual([]);
    expect(analysisNoteLines("", "en")).toEqual([]);
  });
});

describe("package texts", () => {
  it("R: known open conditions have Japanese text, unknown ones are marked", () => {
    expect(conditionLine("Site terms must be confirmed", "ja").fallback).toBe(false);
    expect(conditionLine("A new condition nobody translated", "ja").fallback).toBe(true);
    expect(conditionLine("Site terms must be confirmed", "en").text).toBe("Site terms must be confirmed");
  });
  it("P: note_ja wins over the table", () => expect(divisionNoteLine("No source mapped. NOT_COVERED.", "独自", "ja").text).toBe("独自"));
  it("B: table covers the fixed note", () => expect(divisionNoteLine("No source mapped. NOT_COVERED.", undefined, "ja").fallback).toBe(false));
});

describe("aws_impact_class validation", () => {
  const item = { update_id: "u", package: "p" } as never;
  const rec = (cls: string) => ({ schema_version: "adp-site-data/v1", record: { update_id: "u", package: "p", title: { en: "t", ja: "t" }, summary: { en: "s", ja: "s" }, source_url: "https://example.org", retrieved_at: "2026-01-01T00:00:00Z", claims: [{ claim_id: "c", kind: "FACT", text: { en: "a", ja: "あ" }, aws_impact_class: cls }], evidence_references: [] } });
  it("N: an unknown taxonomy value is an error", () => {
    const errs = validateDetail(rec("DIRECT"), item);
    expect(errs.some((e) => e.includes("aws_impact_class"))).toBe(true);
  });
  it("P: a valid taxonomy value raises no class error", () => {
    expect(validateDetail(rec("UPSTREAM_REPO_CI_CD"), item).some((e) => e.includes("aws_impact_class"))).toBe(false);
  });
});
