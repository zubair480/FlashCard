# LinkedIn scraper (Bright Data)

One standalone function the orchestrator drops straight in:

```python
from scrape_linkedin import scrape_linkedin

data = scrape_linkedin("https://www.linkedin.com/in/some-handle")
# -> {"name": str, "title": str, "company": str, "interests": [str, ...]}
#    or None on any failure / timeout
```

## Behavior

- **Success** → `{"name", "title", "company", "interests"}` (interests is a list).
- **Failure / timeout / bad URL / missing key** → `None`. Never raises, never
  crashes the caller. The orchestrator falls back to manual fields on `None`.
- **Hard ~4s budget** — the whole call is bounded so it can run 20+ times
  concurrently behind the QR code without hanging the request.

It fetches the public profile through Bright Data's **Web Unlocker** API
(`POST https://api.brightdata.com/request`, synchronous, returns raw HTML),
then parses the JSON-LD `Person` block, falling back to the `og:title` /
`og:description` meta tags.

## Configuration

| Env var | Required | Default | Notes |
|---------|----------|---------|-------|
| `BRIGHTDATA_API_KEY` | yes (live) | — | Bright Data API token |
| `BRIGHTDATA_ZONE` | no | `web_unlocker1` | Your Web Unlocker zone name |

## Install

```bash
pip install -r requirements.txt   # just `requests`
```

## Test

Offline (mocked network — no key needed); covers both acceptance cases:

```bash
cd scraper
python -m unittest test_scrape_linkedin -v
```

Optional live test against a real public profile:

```bash
export BRIGHTDATA_API_KEY=...           # your token
export LINKEDIN_TEST_URL=https://www.linkedin.com/in/williamhgates
python -m unittest test_scrape_linkedin -v
```

Manual smoke test:

```bash
BRIGHTDATA_API_KEY=... python scrape_linkedin.py https://www.linkedin.com/in/williamhgates
```
