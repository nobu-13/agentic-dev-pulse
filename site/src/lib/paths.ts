import type { Lang } from "./types";

/** Joins the deployment base and a site-relative path. The one place that prepends the base. */
export function withBase(path: string, base: string): string {
  const b = base.replace(/\/+$/, "");
  const p = path.startsWith("/") ? path : "/" + path;
  return b + p;
}

/** Path inside the site for a page in a language. page is "" (home), "about/", "updates/<id>/". */
export function pagePath(lang: Lang, page: string): string {
  const rest = page.replace(/^\/+/, "");
  return lang === "en" ? "/" + rest : "/ja/" + rest;
}

export function localeHref(lang: Lang, page: string, base: string): string {
  return withBase(pagePath(lang, page), base);
}

/** Splits a site path (with base) into its language and page. Used by tests and the switcher. */
export function otherLang(lang: Lang): Lang {
  return lang === "en" ? "ja" : "en";
}
