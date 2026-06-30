// ── Runtime config ───────────────────────────────────────────────
// Flip USE_MOCK to false once the teammate's backend is live, and set
// API_BASE to the orchestrator origin (or "" if served same-origin).
//
// You can also force the mock at runtime with ?mock=1 in the URL, or
// force the real backend with ?mock=0 — handy for demoing both.
window.FLASHCARD_CONFIG = {
  USE_MOCK: true,
  API_BASE: "", // e.g. "https://your-runpod-orchestrator.example.com"
  ENDPOINT: "/generate-card",
};
