import { decideAnalytics, type Decision, type EnableInput } from "./analytics";
import { getSiteData } from "./load";
import { isPreviewDeploy } from "./preview";

/** Analytics decision for the current build. Used by the layout and by the Privacy page so both always agree. */
export function siteAnalytics(): Decision {
  return decideAnalytics({
    id: process.env.PUBLIC_GA_MEASUREMENT_ID,
    dev: import.meta.env.DEV,
    previewDeploy: isPreviewDeploy(),
    requirePublished: process.env.ADP_REQUIRE_PUBLISHED === "1",
    index: getSiteData().index as unknown as EnableInput["index"],
  });
}
