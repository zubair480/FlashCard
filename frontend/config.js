// ── Runtime config ───────────────────────────────────────────────
// Managed by tools/set-backend.sh — re-run that to change the backend.
// Override per-visit with ?mock=1 (force mock) or ?mock=0 (force real).
window.FLASHCARD_CONFIG = {
  USE_MOCK: true,
  API_BASE: "",
  ENDPOINT: "/generate-card",
};
