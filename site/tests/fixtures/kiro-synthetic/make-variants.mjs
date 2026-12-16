// SYNTHETIC display-view variants for UI and browser acceptance checks (WP7.1-F). Derived from view.json, which a Python
// test pins and which is never modified here. Every variant keeps data_origin SYNTHETIC and example.invalid sources.
// Usage: node tests/fixtures/kiro-synthetic/make-variants.mjs   (rewrites the variant files next to this script)
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const HERE = path.dirname(fileURLToPath(import.meta.url));
export const VARIANT_FILES = { empty: "view-empty.json", degraded: "view-degraded.json", long: "view-long-text.json" };
export const LONG_TOKEN = "SyntheticUnbreakableIdentifierForWrapping".repeat(8);
export const LONG_URL = `https://example.invalid/kiro/${"very-long-synthetic-path-segment-".repeat(10)}end?query=${"x".repeat(80)}`;
export const LONG_DIVISION = "synthetic-division-with-an-extremely-long-identifier-used-only-to-test-wrapping";

const clone = (v) => JSON.parse(JSON.stringify(v));

/** Builds the variants from the pinned base view. Pure, so a test can check the committed files are current. */
export function variants(base) {
  // Empty: a declared scope exists but nothing is published, and no division is covered.
  const empty = clone(base);
  empty.items = [];
  for (const p of empty.products) if (p.status === "COVERED") Object.assign(p, { status: "NOT_COVERED", reason_code: "NOT_YET_BUILT", review_date: "2026-12-01" });

  // Degraded ("error" for a division): collection for some divisions failed or is unconfirmed; they are shown as
  // UNKNOWN / NOT_COVERED with a reason, never as covered. A view that fails validation is never built (fail closed).
  const degraded = clone(base);
  const set = (id, status, reason_code) => Object.assign(degraded.products.find((p) => p.id === id), { status, reason_code, review_date: "2026-12-01" });
  set("cli", "UNKNOWN", "CLASS_UNKNOWN");
  set("web", "NOT_COVERED", "TERMS_UNCONFIRMED");
  degraded.scope.declared_unsupported = degraded.scope.declared_unsupported.filter((u) => u.item !== "cli" && u.item !== "web");

  // Long text: unbreakable tokens and a long URL in every rendered free-text field, plus a long division id.
  const long = clone(base);
  const it = long.items[0];
  it.title = { en: `Synthetic long title ${LONG_TOKEN}`, ja: `合成データ：とても長いタイトル${"折り返しの確認用の長い日本語の文字列".repeat(6)}${LONG_TOKEN}` };
  it.source = { label: LONG_URL, url: LONG_URL };
  it.anchors[0].quote = `Synthetic quote ${LONG_TOKEN}`;
  it.statements[0].text = { en: `Synthetic fact ${LONG_TOKEN}`, ja: `合成データの事実 ${LONG_TOKEN}` };
  it.statements[0].axis_label = { en: `Axis ${LONG_TOKEN}`, ja: `軸 ${LONG_TOKEN}` };
  const insight = it.statements.find((s) => s.type === "ORIGINAL_INSIGHT");
  insight.text = { en: `Synthetic insight ${LONG_TOKEN}`, ja: `合成データの見解 ${LONG_TOKEN}` };
  long.products.push({ id: LONG_DIVISION, status: "UNKNOWN" });
  return { empty, degraded, long };
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const base = JSON.parse(fs.readFileSync(path.join(HERE, "view.json"), "utf8"));
  for (const [name, v] of Object.entries(variants(base))) fs.writeFileSync(path.join(HERE, VARIANT_FILES[name]), JSON.stringify(v, null, 2) + "\n");
}
