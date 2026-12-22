#!/usr/bin/env bash
# Phase 2.1 finalization: real `npm run build` with deploy-pages.yml-like env, plus each single and paired test env var.
# Proves the test-only unsuspend override (lib/analytics.ts, astro.config.mjs) stays off unless all three of
# ADP_ANALYTICS_TEST_UNSUSPEND=1, ADP_ANALYTICS_TEST_BUILD=1 and ADP_OUT_DIR are set. Run from the repository root.
# The last case (all three) is a positive control that shows the grep checks can detect analytics output. It writes to a temp dir.
set -u
cd site
export ASTRO_TELEMETRY_DISABLED=1 XDG_CONFIG_HOME="${XDG_CONFIG_HOME:-/tmp/xdg}"
DEPLOY_ENV=(ADP_BASE=/agentic-dev-pulse/ ADP_SITE_URL=https://nobu-13.github.io ADP_REQUIRE_PUBLISHED=1 ADP_SITE_DATA=../data/site-data PUBLIC_GA_MEASUREMENT_ID=G-XXXXXXXXXX)
U=ADP_ANALYTICS_TEST_UNSUSPEND=1; B=ADP_ANALYTICS_TEST_BUILD=1; O=ADP_OUT_DIR=/tmp/adp-override-out
run() {
  local label="$1"; shift
  local out=dist
  for kv in "$@"; do [[ "$kv" == ADP_OUT_DIR=* ]] && out="${kv#ADP_OUT_DIR=}"; done
  rm -rf "$out"
  echo "=== $label"
  echo "env: ${DEPLOY_ENV[*]} $*"
  env "${DEPLOY_ENV[@]}" "$@" npm run build >/tmp/adp-override-build.log 2>&1; local rc=$?
  echo "build exit code: $rc ($(grep -o '[0-9]* page(s) built' /tmp/adp-override-build.log || echo 'no page count'))"
  echo "outDir: $out"
  echo "adp-analytics.js files: $(find "$out" -name 'adp-analytics.js' | wc -l)"
  # In HTML only: the search page script (_astro/*.js) contains the selector text "[data-ga-id]" and is not an attribute.
  echo "html files with a data-ga-id attribute: $(grep -rl --include='*.html' 'data-ga-id=' "$out" 2>/dev/null | wc -l)"
  echo "files containing googletagmanager: $(grep -rli 'googletagmanager' "$out" 2>/dev/null | wc -l)"
  echo "files containing G-XXXXXXXXXX: $(grep -rl 'G-XXXXXXXXXX' "$out" 2>/dev/null | wc -l)"
  # "adp-analytics.js" is the client bundle name. The Privacy pages mention the storage key adp-analytics-consent, which is not a reference to the bundle.
  echo "files referencing adp-analytics.js: $(grep -rl 'adp-analytics\.js' "$out" 2>/dev/null | wc -l)"
  rm -rf /tmp/adp-override-out
}
run "1 deploy-like env only (no test vars)"
run "2 + ADP_ANALYTICS_TEST_UNSUSPEND only" $U
run "3 + ADP_ANALYTICS_TEST_BUILD only" $B
run "4 + ADP_OUT_DIR only" $O
run "5 + UNSUSPEND + BUILD (no OUT_DIR)" $U $B
run "6 + UNSUSPEND + OUT_DIR (no BUILD)" $U $O
run "7 + BUILD + OUT_DIR (no UNSUSPEND)" $B $O
run "8 POSITIVE CONTROL: all three test vars (test build, expected to emit analytics)" $U $B $O
rm -rf dist
