#!/usr/bin/env bash
# Point the frontend at the real backend. One arg: the orchestrator base URL.
#
#   bash tools/set-backend.sh https://your-runpod-orchestrator.example.com
#
# Rewrites frontend/config.js with USE_MOCK=false and API_BASE set to the URL.
# Run from the repo root. Re-run with no arg to revert to the mock.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
CONFIG="$ROOT/frontend/config.js"

URL="${1:-}"

if [ "$URL" = "--proxy" ]; then
  # Same-origin mode: backend reached through tools/serve-local.py, no CORS.
  USE_MOCK="false"
  URL=""
  echo "Proxy/same-origin mode: USE_MOCK=false, API_BASE=\"\" (serve via tools/serve-local.py)."
elif [ -z "$URL" ]; then
  USE_MOCK="true"
  echo "No URL given — reverting to mock (USE_MOCK=true)."
else
  # Trim any trailing slash so API_BASE + "/generate-card" is clean.
  URL="${URL%/}"
  USE_MOCK="false"
  case "$URL" in
    https://*|http://*) ;;
    *) echo "Error: URL must start with http:// or https:// — got '$URL'" >&2; exit 1 ;;
  esac
  echo "Pointing frontend at: $URL"
fi

cat > "$CONFIG" <<EOF
// ── Runtime config ───────────────────────────────────────────────
// Managed by tools/set-backend.sh — re-run that to change the backend.
// Override per-visit with ?mock=1 (force mock) or ?mock=0 (force real).
window.FLASHCARD_CONFIG = {
  USE_MOCK: ${USE_MOCK},
  API_BASE: "${URL}",
  ENDPOINT: "/generate-card",
};
EOF

echo "Wrote $CONFIG:"
echo "  USE_MOCK: ${USE_MOCK}"
echo "  API_BASE: \"${URL}\""
