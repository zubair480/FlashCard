# Event tooling + go-live runbook

Helpers for finishing the frontend side. Nothing here is deployed with the
site — it's operator tooling.

## 1. Confirm the Bright Data zone name  ⚠ needs dashboard access

The scraper defaults `BRIGHTDATA_ZONE` to `web_unlocker1`. That is Bright Data's
**default name for the first Web Unlocker zone**, but it is NOT guaranteed — a
zone can be named anything when created. Confirm against the real account:

- Dashboard → **Proxies & Scraping Infrastructure** (a.k.a. "My Zones"). The
  Web Unlocker zone's name is shown in the list. Use that exact string.
- Or via API with the account token:
  ```bash
  curl -s -H "Authorization: Bearer $BRIGHTDATA_API_KEY" \
    "https://api.brightdata.com/zone/get_active_zones" | jq .
  ```
  Look for the entry whose `type` is `unblocker` / `web_unlocker`; its `name`
  is the value to set.

Then the orchestrator must run with `BRIGHTDATA_ZONE=<that name>` (only override
needed if it isn't literally `web_unlocker1`).

## 2. Point the frontend at the real backend

Once you have the deployed orchestrator URL:

```bash
bash tools/set-backend.sh https://your-runpod-orchestrator.example.com
```

Rewrites `frontend/config.js` → `USE_MOCK: false`, `API_BASE: <url>`. Run with
no argument to revert to the mock. Commit + redeploy after.

(Per-visit override without redeploying: `?mock=0` forces real, `?mock=1` forces
mock — handy for spot-checks.)

## 3. Deploy to Netlify  ⚠ needs Netlify login

`frontend/netlify.toml` already encodes base dir + empty build + publish.

- **Dashboard:** New site → import this repo → set **base directory** to
  `frontend` → deploy. Grab the `*.netlify.app` URL.
- **CLI:** `npm i -g netlify-cli && netlify login && netlify deploy --prod --dir frontend`

## 4. Phone test checklist  ⚠ needs a physical phone

Open the live Netlify URL on a phone and confirm:

- [ ] Manual path (no LinkedIn → fill headline/company/interest) returns a real card
- [ ] LinkedIn path (real public profile URL) returns a personalized card
- [ ] **Share** opens the native share sheet (and shares the image where supported)
- [ ] **Download** saves the image
- [ ] Card image loads from the real backend (check it's not the SVG mock —
      mock cards say "FLASHCARD" with a 🦸 emoji)

## 5. Generate the event QR

```bash
open tools/qr/qr.html         # then paste the live URL, Generate, Download PNG
# or prefill:
open "tools/qr/qr.html?url=https://your-site.netlify.app"
```

- Library is vendored (`qrcode.min.js`) so it works **offline** at the venue.
- High error-correction + 520px so it scans from a few feet.
- The page warns if the URL looks like localhost/preview.
- Verified: generated QR round-trips (decodes back to the exact URL).
- **Print/screenshot the white card, not the dark page.** Use the real Netlify
  URL only — not localhost, not a deploy-preview, not the mock.
