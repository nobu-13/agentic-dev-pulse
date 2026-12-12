import { describe, expect, it } from "vitest";
import { inlineParts, isWhole, keyPoints, leadSentences, splitSentences } from "../src/lib/extract";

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
    expect(keyPoints(items, "ja", 2)).toEqual(["事実1。", "長い。"]);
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
