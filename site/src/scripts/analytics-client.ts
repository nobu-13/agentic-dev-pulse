// Browser side of the Google Analytics 4 integration. Bundled to an own-origin file by the adp-analytics-asset
// integration (astro.config.mjs) and referenced only when analytics is enabled for the build.
//
// Rules this file keeps:
// - Before consent nothing is sent and no Google script is loaded. Not even a consent mode ping.
// - The Google tag is loaded only after the visitor accepts, asynchronously, and a load failure is swallowed.
// - The tag script is requested with referrerPolicy no-referrer, and the page declares referrer policy same-origin (Base.astro).
// - Load order (fix A): consent default, then "set" and "config" with sanitized page_location and page_referrer and
//   send_page_view:false, all queued BEFORE the tag script is added, then the script, then exactly one manual page_view.
//   The tag never gets a moment in which it could build its own page_view from location.href or document.referrer.
// - After withdrawal nothing is sent: ga-disable-<ID> is set, our gtag becomes a no-op, and events still waiting in the
//   dataLayer array are removed. No gtag("consent","update",{analytics_storage:"denied"}) is pushed: Google documents that
//   the loaded tag takes action in response to a consent update (cookieless pings), which would contradict "nothing after
//   withdrawal" (WebKit Mac run saw one page_view after withdrawal; cause unconfirmed, fix unverified until re-run). The URL is never rewritten (no history.replaceState for measurement).
// - After withdrawal of a choice that had loaded the tag on this page load, the page is reloaded once (location.reload(), same URL) after the
//   denied state is stored, so the reloaded page does not load the tag. Never from init, never when the tag was not loaded (first-time Reject).
// - The project sets no cookie. The choice is kept in localStorage (key adp-analytics-consent).
import {
  CONSENT_KEY,
  EVENT,
  LOADER_REFERRER_POLICY,
  cookieDomains,
  eventForLinkKind,
  gaCookieNames,
  linkEventParams,
  loaderUrl,
  pageViewParams,
  parseConsent,
  serializeConsent,
  type ConsentState,
  type PageContext,
} from "../lib/analytics";

type W = Window & { dataLayer?: unknown[]; gtag?: (...a: unknown[]) => void; [k: string]: unknown };
const w = window as unknown as W;

function readConsent(): ConsentState | null {
  try {
    return parseConsent(localStorage.getItem(CONSENT_KEY));
  } catch {
    return null;
  }
}

function storeConsent(state: ConsentState): void {
  try {
    localStorage.setItem(CONSENT_KEY, serializeConsent(state));
  } catch {
    // Storage is blocked. The choice then only lasts for this page.
  }
}

function init(root: HTMLElement): void {
  const id = root.dataset.gaId ?? "";
  if (!id) return;
  const ctx: PageContext = {
    lang: root.dataset.lang,
    pageType: root.dataset.pageType,
    packageId: root.dataset.package || undefined,
    updateId: root.dataset.updateId || undefined,
  };
  let state: ConsentState | null = readConsent();
  let loaded = false;
  let pageViewSent = false;
  let reloaded = false;
  // False after withdrawal. Our own gtag wrapper drops every call while false, so no event is queued after the choice.
  let active = false;

  function deleteCookies(): void {
    const host = location.hostname;
    for (const name of gaCookieNames(id)) {
      for (const domain of cookieDomains(host)) {
        document.cookie = `${name}=; Max-Age=0; path=/; SameSite=Lax${domain ? `; domain=${domain}` : ""}`;
      }
    }
  }

  function sendPageView(): void {
    if (pageViewSent) return;
    pageViewSent = true;
    w.gtag!("event", EVENT.pageView, pageViewParams(ctx, location.href, document.referrer, document.title));
  }

  function load(): void {
    w[`ga-disable-${id}`] = false;
    active = true;
    if (loaded) {
      w.gtag!("consent", "update", { analytics_storage: "granted" });
      sendPageView();
      return;
    }
    loaded = true;
    w.dataLayer = w.dataLayer || [];
    w.gtag = function () {
      if (!active) return;
      // gtag.js needs the arguments object itself, not an array.
      // eslint-disable-next-line prefer-rest-params
      (w.dataLayer as unknown[]).push(arguments);
    };
    // Defaults are set only now, after consent, so the tag never runs in a denied state that could ping Google.
    // Advertising storage stays denied. Only analytics storage is granted.
    w.gtag("consent", "default", { ad_storage: "denied", ad_user_data: "denied", ad_personalization: "denied", analytics_storage: "granted" });
    w.gtag("js", new Date());
    const loc = pageViewParams(ctx, location.href, document.referrer, "");
    // Never hand the tag an empty page_location: it might treat "" as unset and rebuild it from location.href (query, utm). Fall back to the bare origin.
    const safeLocation = loc.page_location ?? (location.origin && location.origin !== "null" ? `${location.origin}/` : "");
    // "set" applies to every later hit of the tag, "config" repeats the values for this stream. Both are queued before the script exists.
    w.gtag("set", { page_location: safeLocation, page_referrer: loc.page_referrer ?? "" });
    w.gtag("config", id, {
      send_page_view: false,
      allow_google_signals: false,
      allow_ad_personalization_signals: false,
      page_location: safeLocation,
      page_referrer: loc.page_referrer ?? "",
    });
    try {
      const s = document.createElement("script");
      s.async = true;
      s.referrerPolicy = LOADER_REFERRER_POLICY;
      s.src = loaderUrl(id);
      s.onerror = () => {
        // A blocked or failed load must not affect the site.
      };
      document.head.appendChild(s);
    } catch {
      // ignore
    }
    // The single manual page_view, queued after config and after the script element exists.
    sendPageView();
  }

  /** Remove events that are still waiting in the dataLayer array (not yet read by the tag). Returns true when a page_view was removed. */
  function purgeQueuedEvents(): boolean {
    const q = w.dataLayer as unknown[] | undefined;
    let removedPageView = false;
    if (!Array.isArray(q)) return removedPageView;
    for (let i = q.length - 1; i >= 0; i--) {
      const a = q[i] as ArrayLike<unknown> | undefined;
      if (a && a[0] === "event") {
        if (a[1] === EVENT.pageView) removedPageView = true;
        q.splice(i, 1);
      }
    }
    return removedPageView;
  }

  function withdraw(): void {
    w[`ga-disable-${id}`] = true;
    // No consent update to "denied" here on purpose: Google documents that the tag acts on a consent update (it may send
    // cookieless pings). ga-disable-<ID> is the documented off switch and our own gtag is turned into a no-op below.
    active = false;
    if (purgeQueuedEvents()) pageViewSent = false;
    deleteCookies();
  }

  function render(): void {
    const decided = state !== null;
    root.hidden = decided;
    document.documentElement.toggleAttribute("data-consent-open", !decided);
    for (const el of document.querySelectorAll<HTMLElement>("[data-adp-consent-status]")) {
      el.textContent = el.dataset[state ?? "unset"] ?? "";
      el.dataset.state = state ?? "unset";
    }
  }

  function choose(next: ConsentState): void {
    const hadFocusInBar = root.contains(document.activeElement);
    state = next;
    storeConsent(next);
    // The tag may have a hit of this page deferred inside the browser (WebKit sends it at pagehide). Only a reload drops that page context.
    const reloadAfter = next === "denied" && loaded && !reloaded;
    if (next === "granted") load();
    else withdraw();
    render();
    if (reloadAfter) {
      // Only from a click, only once per page load, only when the tag was injected on this page load. The choice is already stored (storeConsent above),
      // so the reloaded page reads "denied" and never loads the tag. Same URL, no rewrite.
      reloaded = true;
      try {
        location.reload();
      } catch {
        // ignore
      }
    }
    if (hadFocusInBar) {
      const main = document.getElementById("main");
      if (main) {
        main.setAttribute("tabindex", "-1");
        main.focus({ preventScroll: true });
      }
    }
  }

  document.addEventListener("click", (e) => {
    const target = e.target as Element | null;
    if (!target || !target.closest) return;
    const btn = target.closest<HTMLElement>("[data-adp-consent]");
    if (btn) {
      const v = btn.dataset.adpConsent;
      if (v === "granted" || v === "denied") choose(v);
      return;
    }
    if (state !== "granted" || !loaded) return;
    const a = target.closest<HTMLAnchorElement>("a[data-adp-link-kind]");
    if (!a) return;
    const name = eventForLinkKind(a.dataset.adpLinkKind);
    if (!name) return;
    w.gtag!("event", name, linkEventParams(ctx, a.href, a.dataset.adpUpdateId));
  });

  if (state === "granted") load();
  else if (state === "denied") deleteCookies();
  render();
}

try {
  const root = document.getElementById("adp-consent");
  if (root) init(root);
} catch {
  // Analytics must never break the site.
}
