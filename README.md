# FlashCard ⚡

Scan a QR code → generate a personalized hero trading card in seconds.
Built for RunPod Flash Hack Day.

This branch (`frontend`) contains the **frontend** and the **LinkedIn scraper**.
The image-generation backend + orchestrator live on a separate branch and are
joined by this contract:

```
POST /generate-card
  request:  { "email": str, "linkedin_url": str|null,
              "manual": { "headline": str, "company": str, "interest": str } | null }
  response: { "image_url": str, "name": str, "title": str, "company": str }
```

## Layout

| Dir | What | Docs |
|-----|------|------|
| [`frontend/`](frontend/) | Static single-page form (Netlify, no build step). Works end-to-end against a built-in mock until the backend lands. | [frontend/README.md](frontend/README.md) |
| [`scraper/`](scraper/) | `scrape_linkedin(url) -> dict \| None` via Bright Data. Drop-in for the orchestrator. | [scraper/README.md](scraper/README.md) |

## Quick start

```bash
# Frontend (mock backend, no setup)
cd frontend && python3 -m http.server 8000   # → http://localhost:8000

# Scraper tests
cd scraper && python3 -m unittest test_scrape_linkedin -v
```
