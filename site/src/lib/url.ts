import { localeHref, withBase } from "./paths";
import type { Lang } from "./types";

const BASE = import.meta.env.BASE_URL;

/** Every internal link and asset path on the site goes through one of these two functions. */
export const href = (lang: Lang, page: string): string => localeHref(lang, page, BASE);
export const asset = (path: string): string => withBase(path, BASE);
