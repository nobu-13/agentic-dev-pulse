// Google Analytics 4 helpers. Everything here is pure so it can be unit tested.
// Nothing in this file talks to the network or reads the DOM. The browser side lives in src/scripts/analytics-client.ts.
import suspension from "../config/analytics-suspension.json";

/**
 * Analytics is suspended (src/config/analytics-suspension.json). While true, no build loads the Google tag, renders the
 * consent bar or writes the client bundle, whatever the measurement ID and data say. Re-enabling needs the steps in
 * `reenable_requires` and a human decision; astro.config.mjs reads the same file.
 */
export const ANALYTICS_SUSPENDED: boolean = suspension.suspended !== false && !suspensionTestOverride();

/**
 * Test-only override so the enabled-state tests can run against a temporary build without editing the JSON file. It needs
 * ADP_ANALYTICS_TEST_UNSUSPEND=1 plus a test context (VITEST, or ADP_ANALYTICS_TEST_BUILD=1 with ADP_OUT_DIR, both set only by a test build; ADP_OUT_DIR alone, which the preview workflow sets, is not enough); no workflow sets
 * either variable (tests/analytics.test.ts checks that). Never true in the browser bundle, where `process` does not exist.
 */
export function suspensionTestOverride(): boolean {
  if (typeof process === "undefined" || !process.env) return false;
  return process.env.ADP_ANALYTICS_TEST_UNSUSPEND === "1" && (!!process.env.VITEST || (process.env.ADP_ANALYTICS_TEST_BUILD === "1" && !!process.env.ADP_OUT_DIR));
}

/** Measurement ID of a GA4 web data stream. Anything else (empty, UA-, GTM-, lower case) is treated as "not set". */
export const MEASUREMENT_ID_RE = /^G-[A-Z0-9]{6,12}$/;

export const CONSENT_KEY = "adp-analytics-consent";
/**
 * Raised to 2 in Phase 2.1 (WP13): every earlier choice is asked again because the data sent and the Privacy Notice changed.
 * Raised to 3 in Phase 2.1 Round 2: the notice now also covers the standard data that Google Analytics collects automatically.
 * Raised to 4 in Phase 2.1 Round 5: the notice now says URL query parameters may be sent (q values are redacted by the property) and one queued hit may follow withdrawal in WebKit.
 */
export const CONSENT_VERSION = 4;
export type ConsentState = "granted" | "denied";

/** Names of the custom events. Documented in docs/ops/analytics.md. */
export const EVENT = {
  pageView: "page_view",
  externalSource: "adp_external_source_click",
  discussions: "adp_discussions_click",
} as const;

export type LinkKind = "source" | "discussions";
export const LINK_KINDS: readonly LinkKind[] = ["source", "discussions"];

/** The only parameter names that may leave the browser. Anything else is dropped by the builders. */
export const ALLOWED_PARAMS = [
  "page_location",
  "page_referrer",
  "page_title",
  "adp_lang",
  "adp_page_type",
  "adp_package",
  "adp_update_id",
  "adp_link_host",
] as const;

/**
 * Referrer policy of every page (meta name="referrer"). "same-origin" means the browser sends no Referer header at all on
 * cross-origin requests, which covers the Google tag script and its collect requests. It does not rely on the browser default.
 */
export const REFERRER_POLICY = "same-origin";
/** Referrer policy set on the Google tag script element itself, as a second layer. */
export const LOADER_REFERRER_POLICY = "no-referrer";

/** Official Google pages linked from the Privacy Notice. */
export const GOOGLE_LINKS = {
  policy: "https://policies.google.com/privacy",
  partner: "https://policies.google.com/technologies/partner-sites",
  safeguarding: "https://support.google.com/analytics/answer/6004245",
  cookies: "https://support.google.com/analytics/answer/11397207",
  optout: "https://tools.google.com/dlpage/gaoptout",
} as const;

export function parseMeasurementId(v: unknown): string | null {
  if (typeof v !== "string") return null;
  const s = v.trim();
  return MEASUREMENT_ID_RE.test(s) ? s : null;
}

export interface EnableInput {
  /** Raw value of PUBLIC_GA_MEASUREMENT_ID. */
  id: string | undefined;
  /** True when running `astro dev`. */
  dev: boolean;
  /** isPreviewDeploy(). */
  previewDeploy: boolean;
  /** ADP_REQUIRE_PUBLISHED === "1", the official publication build. */
  requirePublished: boolean;
  /** Parts of the loaded site data index. */
  index: {
    published?: unknown;
    data_origin?: unknown;
    preview_not_published?: unknown;
    items: ReadonlyArray<{ review_status?: unknown; data_origin?: unknown; human_review?: unknown }>;
  };
  /** Suspension switch. Defaults to ANALYTICS_SUSPENDED; only unit tests of the enable matrix pass false. */
  suspended?: boolean;
}

export interface Decision {
  enabled: boolean;
  id: string | null;
  /** Why analytics is off. Empty when enabled. */
  reason: string;
  /** True when analytics is off because of the suspension, so the Privacy Notice can say so. */
  suspended: boolean;
}

/**
 * Analytics is on only for the official publication build with a valid measurement ID. This never relaxes the Publication
 * Gate: it only looks at the same positive evidence the gate already requires and turns analytics off on any doubt.
 */
export function decideAnalytics(input: EnableInput): Decision {
  const off = (reason: string, suspended = false): Decision => ({ enabled: false, id: null, reason, suspended });
  if (input.suspended ?? ANALYTICS_SUSPENDED) return off("analytics is suspended (src/config/analytics-suspension.json)", true);
  const id = parseMeasurementId(input.id);
  if (!id) return off(input.id ? "measurement ID is not a valid G- ID" : "measurement ID is not set");
  if (input.dev) return off("development mode");
  if (input.previewDeploy) return off("preview deployment");
  if (!input.requirePublished) return off("not the official publication build (ADP_REQUIRE_PUBLISHED is not 1)");
  const ix = input.index;
  if (ix.published !== true) return off("index is not published");
  if (ix.preview_not_published !== false) return off("index is a preview");
  if (ix.data_origin !== "REAL") return off("data origin is not REAL");
  for (const it of ix.items) {
    if (it.review_status !== "APPROVED" && it.review_status !== "PUBLISHED") return off("an item is not APPROVED or PUBLISHED");
    // APPROVED (publication contract v2) also needs the approval marker here, in addition to the loader and publish-check.
    const hr = it.human_review as { decision?: unknown; approved_review_digest?: unknown } | undefined;
    if (it.review_status === "APPROVED" && (!hr || hr.decision !== "APPROVED" || !hr.approved_review_digest)) return off("an APPROVED item has no approval marker");
    if (it.data_origin !== "REAL") return off("an item is not REAL");
  }
  return { enabled: true, id, reason: "", suspended: false };
}

/** Origin plus path of an http(s) URL. Query string, hash and credentials are dropped. Empty string when not usable. */
export function sanitizeUrl(raw: unknown): string {
  if (typeof raw !== "string" || !raw) return "";
  let u: URL;
  try {
    u = new URL(raw);
  } catch {
    return "";
  }
  if (u.protocol !== "https:" && u.protocol !== "http:") return "";
  return `${u.protocol}//${u.host}${u.pathname}`;
}

/**
 * Referrer reduced for sending. A page of the same origin keeps origin plus path (query, hash and credentials dropped).
 * A page of another site is reduced to its origin only, because its path can carry anything.
 */
export function sanitizeReferrer(raw: unknown, currentLocation: unknown): string {
  const clean = sanitizeUrl(raw);
  if (!clean) return "";
  const here = sanitizeUrl(currentLocation);
  const origin = (u: string) => new URL(u).origin;
  if (here && origin(here) === origin(clean)) return clean;
  return `${origin(clean)}/`;
}

/** Host name of an http(s) URL, nothing else. */
export function hostOnly(raw: unknown): string {
  if (typeof raw !== "string") return "";
  try {
    const u = new URL(raw);
    return u.protocol === "https:" || u.protocol === "http:" ? u.hostname : "";
  } catch {
    return "";
  }
}

const UPDATE_ID_RE = /^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$/;
const PACKAGE_RE = /^[a-z0-9][a-z0-9._-]{0,63}$/;
const PAGE_TYPES = ["overview", "updates", "article", "package", "about", "privacy", "corrections", "other"] as const;
export type PageType = (typeof PAGE_TYPES)[number];

export interface PageContext {
  lang?: string;
  pageType?: string;
  packageId?: string;
  updateId?: string;
}

type Params = Record<string, string>;

function contextParams(ctx: PageContext): Params {
  const p: Params = {};
  if (ctx.lang === "en" || ctx.lang === "ja") p.adp_lang = ctx.lang;
  if (ctx.pageType && (PAGE_TYPES as readonly string[]).includes(ctx.pageType)) p.adp_page_type = ctx.pageType;
  if (ctx.packageId && PACKAGE_RE.test(ctx.packageId)) p.adp_package = ctx.packageId;
  if (ctx.updateId && UPDATE_ID_RE.test(ctx.updateId)) p.adp_update_id = ctx.updateId;
  return p;
}

/** Parameters of the single manual page_view. Location and referrer are reduced to origin plus path. */
export function pageViewParams(ctx: PageContext, location: string, referrer: string, title: string): Params {
  const p = contextParams(ctx);
  const loc = sanitizeUrl(location);
  if (loc) p.page_location = loc;
  const ref = sanitizeReferrer(referrer, location);
  if (ref) p.page_referrer = ref;
  if (title) p.page_title = title.slice(0, 200);
  return p;
}

/** Parameters of a link click. Only the host of the target is sent, never the full URL. */
export function linkEventParams(ctx: PageContext, targetUrl: string, linkUpdateId?: string): Params {
  const p = contextParams({ ...ctx, updateId: linkUpdateId || ctx.updateId });
  const host = hostOnly(targetUrl);
  if (host) p.adp_link_host = host;
  return p;
}

/** Event name for a data-adp-link-kind value, or null when the value is not one of ours. */
export function eventForLinkKind(kind: unknown): string | null {
  if (kind === "source") return EVENT.externalSource;
  if (kind === "discussions") return EVENT.discussions;
  return null;
}

/** Page type from the page path inside a language (the `page` prop of the layout). */
export function pageTypeOf(page: string): PageType {
  if (page === "") return "overview";
  if (page === "updates/") return "updates";
  if (page.startsWith("updates/")) return "article";
  if (page.startsWith("packages/")) return "package";
  if (page === "about/" || page === "privacy/" || page === "corrections/") return page.slice(0, -1) as PageType;
  return "other";
}

/** Stored consent value to state. Unknown, malformed or old-version values mean "not decided". */
export function parseConsent(raw: string | null | undefined): ConsentState | null {
  if (!raw) return null;
  try {
    const v = JSON.parse(raw) as { v?: unknown; state?: unknown };
    if (v && v.v === CONSENT_VERSION && (v.state === "granted" || v.state === "denied")) return v.state;
  } catch {
    // fall through
  }
  return null;
}

export const serializeConsent = (state: ConsentState): string => JSON.stringify({ v: CONSENT_VERSION, state });

/** GA4 cookies set by the Google tag for this measurement ID. */
export function gaCookieNames(id: string): string[] {
  return ["_ga", `_ga_${id.replace(/^G-/, "")}`];
}

/** Domain attribute values to try when deleting a cookie: "" (host only), the host and each parent domain with a dot. */
export function cookieDomains(hostname: string): string[] {
  const out = [""];
  if (!hostname || /^[\d.]+$/.test(hostname) || hostname.includes(":")) return out;
  const parts = hostname.split(".");
  for (let i = 0; i < parts.length - 1; i++) out.push("." + parts.slice(i).join("."));
  return out;
}

export function loaderUrl(id: string): string {
  return `https://www.googletagmanager.com/gtag/js?id=${encodeURIComponent(id)}`;
}
