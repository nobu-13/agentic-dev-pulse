import { describe, expect, it } from "vitest";
import { inlineParts, isWhole, keyPointIndices, keyPoints, leadSentences, splitSentences, summaryExtract } from "../src/lib/extract";

describe("splitSentences", () => {
  it("does not split inside versions, code spans or parentheses", () => {
    expect(splitSentences("AI-DLC 2.11.5 is breaking. `a.b` exits 5 (also with `--yes`. Really). Done.")).toEqual([
      "AI-DLC 2.11.5 is breaking.",
      "`a.b` exits 5 (also with `--yes`. Really).",
      "Done.",
    ]);
  });
  it("splits Japanese text at the full stop", () => {
    expect(splitSentences("最初の文です。次の文です。")).toEqual(["最初の文です。", "次の文です。"]);
  });
  it("keeps text without a terminator as one sentence", () => {
    expect(splitSentences("no end")).toEqual(["no end"]);
  });
});

describe("leadSentences", () => {
  const text = "First sentence. Second one does not change anything. Third is long and should not be reached at all.";
  it("returns whole sentences up to the sentence limit", () => {
    expect(leadSentences(text, { maxSentences: 2, maxChars: 500 })).toBe("First sentence. Second one does not change anything.");
    expect(leadSentences(text, { maxSentences: 1, maxChars: 500 })).toBe("First sentence.");
  });
  it("stops before a sentence that does not fit and never cuts inside one", () => {
    expect(leadSentences(text, { maxSentences: 3, maxChars: 60 })).toBe("First sentence. Second one does not change anything.");
  });
  it("returns null when the first sentence is too long", () => {
    expect(leadSentences("x".repeat(300) + ". Short.", { maxChars: 200 })).toBeNull();
  });
  it("keeps negations and conditions inside the sentence they belong to", () => {
    const s = "Scripts that expect exit 0 must not ignore exit 5 unless they pass `--yes`.";
    expect(leadSentences(s, { maxSentences: 1, maxChars: 200 })).toBe(s);
  });
});

describe("keyPoints", () => {
  const items = [
    { kind: "FACT", text: { en: "Short fact one. More detail here.", ja: "事実1。詳細。" } },
    { kind: "INFERENCE", text: { en: "An inference.", ja: "推論。" } },
    { kind: "FACT", text: { en: "y".repeat(400) + ".", ja: "長い。" } },
    { kind: "FACT", text: { en: "Second fact.", ja: "事実2。" } },
    { kind: "FACT", text: { en: "Third fact.", ja: "事実3。" } },
    { kind: "FACT", text: { en: "Fourth fact.", ja: "事実4。" } },
  ];
  it("takes the first sentence of FACT items, skips long ones and stops at the limit", () => {
    expect(keyPoints(items, "en")).toEqual(["Short fact one.", "Second fact.", "Third fact."]);
    // Round 6: the same items are chosen for Japanese (selection is made on the English text), so the long English item is skipped there too.
    expect(keyPoints(items, "ja", 2)).toEqual(["事実1。", "事実2。"]);
  });
  it("selects the same items in both languages even when the Japanese sentences have other lengths", () => {
    const mixed = [
      { kind: "FACT", text: { en: "x".repeat(150) + ".", ja: "短い。" } },
      { kind: "FACT", text: { en: "Short.", ja: "あ".repeat(300) + "。" } },
      { kind: "FACT", text: { en: "Third.", ja: "三。" } },
    ];
    expect(keyPointIndices(mixed, 3, 160)).toEqual([0, 1, 2]);
    expect(keyPoints(mixed, "ja", 2, 160)).toEqual(["短い。", "あ".repeat(300) + "。"]);
    expect(keyPoints(mixed, "en", 2, 160).length).toBe(keyPoints(mixed, "ja", 2, 160).length);
  });
  it("ranks REQUIRED before RECOMMENDED before the rest, keeps the original order among the chosen, and is the same for both languages", () => {
    const ranked = [
      { kind: "FACT", action_needed: "NONE", text: { en: "None one.", ja: "なし1。" } },
      { kind: "FACT", action_needed: "RECOMMENDED", text: { en: "Recommended one.", ja: "推奨1。" } },
      { kind: "FACT", action_needed: "NONE", text: { en: "None two.", ja: "なし2。" } },
      { kind: "FACT", action_needed: "REQUIRED", text: { en: "Required one.", ja: "必須1。" } },
      { kind: "FACT", action_needed: "REQUIRED", text: { en: "Required two.", ja: "必須2。" } },
    ];
    expect(keyPointIndices(ranked, 3, 160)).toEqual([1, 3, 4]);
    expect(keyPoints(ranked, "en", 3)).toEqual(["Recommended one.", "Required one.", "Required two."]);
    expect(keyPoints(ranked, "ja", 3)).toEqual(["推奨1。", "必須1。", "必須2。"]);
  });
  it("lets a REQUIRED item have a longer first sentence than the limit, but not a RECOMMENDED one", () => {
    const long = "w".repeat(200) + ".";
    const items = [
      { kind: "FACT", action_needed: "RECOMMENDED", text: { en: long, ja: "推奨。" } },
      { kind: "FACT", action_needed: "REQUIRED", text: { en: long, ja: "必須。" } },
      { kind: "FACT", action_needed: "REQUIRED", text: { en: "w".repeat(300) + ".", ja: "必須長。" } },
    ];
    expect(keyPointIndices(items, 3, 160)).toEqual([1]);
    expect(keyPoints(items, "ja", 3, 160)).toEqual(["必須。"]);
  });
  it("summaryExtract decides lead presence, sentence count and key points on the English text", () => {
    const sum = { en: "First sentence. Second sentence. Third sentence.", ja: "一文目。二文目。三文目。" };
    const r = summaryExtract(sum, [{ kind: "FACT", text: { en: "Different point here.", ja: "別の点。" } }], "ja", { leadSentences: 2 });
    const e = summaryExtract(sum, [{ kind: "FACT", text: { en: "Different point here.", ja: "別の点。" } }], "en", { leadSentences: 2 });
    expect(e.lead).toBe("First sentence. Second sentence.");
    expect(r.lead).toBe("一文目。 二文目。");
    expect(r.points.length).toBe(e.points.length);
    const long = { en: "y".repeat(300) + ".", ja: "短い。" };
    expect(summaryExtract(long, [], "ja").lead).toBeNull();
    expect(summaryExtract(long, [], "en").lead).toBeNull();
  });
});

describe("isWhole", () => {
  it("tells whether an extract is the complete text", () => {
    expect(isWhole("A. B.", "A. B.")).toBe(true);
    expect(isWhole("A. B.", "A.")).toBe(false);
    expect(isWhole("A.", null)).toBe(false);
  });
});

describe("inlineParts", () => {
  it("separates code spans from plain text without changing the wording", () => {
    expect(inlineParts("Run `aidlc config` now. Then `x`.")).toEqual([
      { text: "Run ", code: false }, { text: "aidlc config", code: true }, { text: " now. Then ", code: false }, { text: "x", code: true }, { text: ".", code: false },
    ]);
  });
  it("keeps a model suffix followed by a variable name; only real links lose their target (r3 S-H1)", () => {
    const join = (t: string) => inlineParts(t).map((p) => p.text).join("");
    const raw = "global.anthropic.claude-opus-4-8[1m](ANTHROPIC_DEFAULT_OPUS_MODEL)";
    expect(join(raw)).toBe(raw);
    expect(join("see [the guide](https://example.com/a) and [notes](docs/CHANGELOG.md#top) and [x](./y)")).toBe("see the guide and notes and x");
    expect(join("`[a](https://e.com)` stays")).toBe("[a](https://e.com) stays");
  });
  it("keeps an unpaired backtick as plain text and handles empty text", () => {
    expect(inlineParts("a ` b")).toEqual([{ text: "a ` b", code: false }]);
    expect(inlineParts("")).toEqual([]);
  });
});
