import { describe, expect, it } from "vitest";
import fs from "node:fs";
import path from "node:path";
import { SITE_ROOT } from "./helpers";
import { summaryExtract, withoutRepeats } from "../src/lib/extract";
import { sortByDate } from "../src/lib/view";
import { sortItems } from "../src/lib/load";
import { enUi, jaUi } from "../src/lib/i18n-ui";
import { t } from "../src/lib/i18n";

const read = (p: string) => fs.readFileSync(path.join(SITE_ROOT, p), "utf8");

describe("JA-006: a key point that repeats the lead is dropped", () => {
  it("drops a short point that is contained in a longer lead (English, decided once for both languages)", () => {
    const lead = "AI-DLC 2.12.0 is breaking for scripts. It lets teams build the Units of one plan across repositories.";
    expect(withoutRepeats(lead, ["This release is breaking for scripts.", "Copy installs no longer load the project's .env file."])).toEqual([
      "Copy installs no longer load the project's .env file.",
    ]);
  });
  it("keeps a longer point that adds content", () => {
    const lead = "AI-DLC 2.12.0 is breaking for scripts.";
    const point = "Exit codes, file locations, command forms and State Version changed, so scripts need a check.";
    expect(withoutRepeats(lead, [point])).toEqual([point]);
  });
  it("summaryExtract shows the repeated sentence once in both languages", () => {
    const summary = { en: "AI-DLC 2.12.0 is breaking for scripts. It lets teams build the Units of one plan across repositories.", ja: "AI-DLC 2.12.0 はスクリプトに対して破壊的である。1つの計画の Unit をリポジトリをまたいで構築できる。" };
    const items = [
      { kind: "FACT", text: { en: "This release is breaking for scripts.", ja: "このリリースはスクリプトに対して破壊的である。" } },
      { kind: "FACT", text: { en: "Copy installs no longer load the project's .env file.", ja: "コピーインストールは .env を読み込まない。" } },
    ];
    for (const lang of ["en", "ja"] as const) {
      const r = summaryExtract(summary, items, lang, { limit: 3, leadSentences: 2, leadChars: 220 });
      expect(r.points).toHaveLength(1);
    }
  });
});

describe("JA-010: Tag-only rows are ordered by version, newest first", () => {
  const rows = [
    { id: "aidlc-tag-v2.1.1", date: null, version: "v2.1.1" },
    { id: "aidlc-tag-v2.6.18", date: null, version: "v2.6.18" },
    { id: "aidlc-tag-v2.2.0", date: null, version: "v2.2.0" },
    { id: "aidlc-release-v1.0.1", date: "2026-06-30", version: "v1.0.1" },
  ];
  it("client side sort: dated first, undated by version in the same direction", () => {
    expect(sortByDate(rows, "newest").map((r) => r.id)).toEqual(["aidlc-release-v1.0.1", "aidlc-tag-v2.6.18", "aidlc-tag-v2.2.0", "aidlc-tag-v2.1.1"]);
    expect(sortByDate(rows, "oldest").map((r) => r.id)).toEqual(["aidlc-release-v1.0.1", "aidlc-tag-v2.1.1", "aidlc-tag-v2.2.0", "aidlc-tag-v2.6.18"]);
  });
  it("server side order equals the client side default order", () => {
    const items = rows.map((r) => ({ update_id: r.id, version: r.version, published_date: r.date ? { value: r.date } : null }));
    expect(sortItems(items).map((i) => i.update_id)).toEqual(sortByDate(rows, "newest").map((r) => r.id));
  });
  it("never invents a date: an undated item stays after every dated item", () => {
    expect(sortByDate(rows, "newest")[rows.length - 1].date).toBeNull();
  });
  it("the sort labels say that undated items come last", () => {
    expect(enUi.list.newest).toContain("undated last");
    expect(jaUi.list.newest).toContain("日付なしは末尾");
  });
});

describe("JA-012 / EN-109: titles and tap targets", () => {
  const css = read("src/styles/global.css");
  it("a Japanese title wraps between phrases and is balanced", () => {
    expect(css).toMatch(/:lang\(ja\) \.article-head h1[^{]*\{[^}]*word-break:\s*auto-phrase/);
    expect(css).toMatch(/\.article-head h1, \.page-head h1 \{ text-wrap: balance; \}/);
  });
  it("standalone evidence links keep the 44px token tap target (WP7 rule is still present)", () => {
    expect(css).toMatch(/\.locator, \.src-link[^{]*\{[^}]*min-height: var\(--tap\)/);
    expect(read("src/styles/tokens.css")).toMatch(/--tap:\s*2\.75rem/);
  });
});

describe("EN-129 / EN-167: the header counts are scoped", () => {
  it("quick summary help says the counts cover only the key points", () => {
    expect(t("en").agentic.layer.quickHelp).toContain("cover only these key points");
    expect(t("ja").agentic.layer.quickHelp).toContain("この要点だけの件数");
  });
});
