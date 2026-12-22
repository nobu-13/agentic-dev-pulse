// The stored consent value carries the product constant CONSENT_VERSION. Read it from the source so test fixtures cannot go stale
// (a stored value with another version is "not decided": the bar shows and no tag loads).
import fs from "node:fs";
const src = fs.readFileSync(new URL("../../src/lib/analytics.ts", import.meta.url), "utf8");
const m = /export const CONSENT_VERSION = (\d+);/.exec(src);
if (!m) throw new Error("CONSENT_VERSION not found in src/lib/analytics.ts");
export const CONSENT_VERSION = Number(m[1]);
