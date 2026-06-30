// ── Mock backend ─────────────────────────────────────────────────
// Returns a response with the EXACT shape of the real contract:
//   { image_url, name, title, company }
// so the frontend is fully testable before the backend branch merges.
//
// The mock derives plausible values from whatever the user submitted
// (LinkedIn handle or manual fields) and serves a generated-looking
// card image as a data URI so it works fully offline.
window.FLASHCARD_MOCK = (function () {
  function titleCase(s) {
    return s
      .replace(/[-_]+/g, " ")
      .replace(/\b\w/g, (c) => c.toUpperCase())
      .trim();
  }

  function nameFromPayload(payload) {
    if (payload.linkedin_url) {
      const m = payload.linkedin_url.match(/\/in\/([^/?#]+)/i);
      if (m && m[1]) return titleCase(decodeURIComponent(m[1]).replace(/\d+/g, ""));
    }
    if (payload.email) return titleCase(payload.email.split("@")[0]);
    return "Hero Unknown";
  }

  // A self-contained SVG "card" rendered to a data URI — stands in for
  // the RunPod Flash image so the result view looks real in the demo.
  function cardDataUri(name, title, company, interest) {
    const esc = (s) =>
      String(s).replace(/[<&>]/g, (c) => ({ "<": "&lt;", ">": "&gt;", "&": "&amp;" }[c]));
    const svg = `
<svg xmlns="http://www.w3.org/2000/svg" width="640" height="896" viewBox="0 0 640 896">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#1a0b30"/>
      <stop offset="0.55" stop-color="#3a0f55"/>
      <stop offset="1" stop-color="#7a1aa0"/>
    </linearGradient>
    <radialGradient id="glow" cx="0.5" cy="0.32" r="0.6">
      <stop offset="0" stop-color="#e635c8" stop-opacity="0.55"/>
      <stop offset="1" stop-color="#e635c8" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="foil" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0" stop-color="#a855f7"/>
      <stop offset="0.5" stop-color="#e635c8"/>
      <stop offset="1" stop-color="#8b5cf6"/>
    </linearGradient>
  </defs>
  <rect width="640" height="896" rx="36" fill="url(#bg)"/>
  <rect width="640" height="896" rx="36" fill="url(#glow)"/>
  <rect x="14" y="14" width="612" height="868" rx="28" fill="none" stroke="url(#foil)" stroke-width="4"/>
  <text x="320" y="92" font-family="Space Grotesk, sans-serif" font-size="26" letter-spacing="8" fill="#e0c8ff" text-anchor="middle">⚡ FLASHCARD ⚡</text>
  <circle cx="320" cy="360" r="150" fill="none" stroke="url(#foil)" stroke-width="3" opacity="0.6"/>
  <text x="320" y="392" font-size="150" text-anchor="middle">🦸</text>
  <text x="320" y="600" font-family="Space Grotesk, sans-serif" font-weight="700" font-size="52" fill="#ffffff" text-anchor="middle">${esc(name)}</text>
  <text x="320" y="650" font-family="Inter, sans-serif" font-size="26" fill="#d9c2ff" text-anchor="middle">${esc(title)}</text>
  <text x="320" y="690" font-family="Inter, sans-serif" font-size="22" fill="#b89ae0" text-anchor="middle">${esc(company)}</text>
  <rect x="120" y="760" width="400" height="2" fill="url(#foil)" opacity="0.5"/>
  <text x="320" y="812" font-family="Inter, sans-serif" font-size="22" fill="#e0c8ff" text-anchor="middle" font-style="italic">${esc(interest)}</text>
</svg>`.trim();
    return "data:image/svg+xml;charset=utf-8," + encodeURIComponent(svg);
  }

  // delayMs simulates GPU generation latency so the loading state shows.
  return function mockGenerateCard(payload, delayMs = 1800) {
    return new Promise((resolve) => {
      setTimeout(() => {
        const name = nameFromPayload(payload);
        const title = payload.manual?.headline || "Legendary Builder";
        const company = payload.manual?.company || "RunPod Flash";
        const interest = payload.manual?.interest || "Shipping at hackathon speed";
        resolve({
          image_url: cardDataUri(name, title, company, interest),
          name,
          title,
          company,
        });
      }, delayMs);
    });
  };
})();
