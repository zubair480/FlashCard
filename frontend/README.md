# FlashCard — Frontend

Single-page form for the RunPod Flash Hack Day. People scan a QR code, land
here on their phone, drop their details, and get a personalized hero trading
card to download/share.

Pure static HTML/CSS/JS — **no build step**, so it loads instantly on event
Wi-Fi and deploys to Netlify in one drag.

## Run locally

Any static server works:

```bash
cd frontend
python3 -m http.server 8000
# open http://localhost:8000
```

It ships with `USE_MOCK: true`, so the whole flow works end-to-end offline —
no backend needed.

## The backend contract

On submit it POSTs to `/generate-card`:

```jsonc
// request
{
  "email": "you@company.com",
  "linkedin_url": "https://linkedin.com/in/you" /* or null */,
  "manual": { "headline": "...", "company": "...", "interest": "..." } /* or null */
}

// response
{ "image_url": "...", "name": "...", "title": "...", "company": "..." }
```

`manual` is sent (and required in the form) only when no LinkedIn URL is given.

## Switching to the real backend

Edit `config.js`:

```js
window.FLASHCARD_CONFIG = {
  USE_MOCK: false,
  API_BASE: "https://your-runpod-orchestrator.example.com", // or "" if same-origin
  ENDPOINT: "/generate-card",
};
```

You can also override per-visit without editing config:
`?mock=0` forces the real backend, `?mock=1` forces the mock.

## Deploy to Netlify

- **Drag & drop:** drop the `frontend/` folder onto the Netlify dashboard.
- **Git:** point Netlify at this repo, set **base directory** to `frontend`,
  leave the build command empty, publish directory `frontend`. `netlify.toml`
  already encodes this.

## QR convenience

The QR can deep-link an email: `https://your-site.netlify.app/?email=foo@bar.com`
pre-fills the email field.

## Files

| File | Purpose |
|------|---------|
| `index.html` | Markup: form, loading, and result views |
| `styles.css` | Electric-violet design system |
| `app.js` | Validation, submit, share/download, view switching |
| `config.js` | `USE_MOCK` flag + API base |
| `mock.js` | Contract-shaped mock backend (renders a stand-in card) |
| `netlify.toml` | Static deploy config |
