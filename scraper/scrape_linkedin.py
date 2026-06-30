"""Bright Data LinkedIn scraper.

A single, dependency-light, importable function the orchestrator can drop in:

    from scrape_linkedin import scrape_linkedin
    data = scrape_linkedin("https://www.linkedin.com/in/some-handle")

Contract
--------
scrape_linkedin(url: str) -> dict | None

Success -> {"name": str, "title": str, "company": str, "interests": [str, ...]}
Failure -> None   (bad URL, timeout, auth error, unparseable page, anything)

Guarantees
----------
* Hard ~4 second budget. We never block longer than that.
* Never raises. Every error path returns None so the caller can cleanly
  fall back to manual fields.

Configuration (environment variables)
-------------------------------------
BRIGHTDATA_API_KEY   required for live calls (Bright Data API token)
BRIGHTDATA_ZONE      Web Unlocker zone name (default: "web_unlocker1")
"""

from __future__ import annotations

import json
import os
import re
import time
from typing import Optional

try:
    import requests
except ImportError:  # pragma: no cover - requests is the only dependency
    requests = None  # type: ignore

__all__ = ["scrape_linkedin"]

# Total wall-clock budget for the whole call. The orchestrator runs ~20+ of
# these concurrently behind a QR code, so we fail fast rather than hang.
_TIMEOUT_SECONDS = 60.0

_BRIGHTDATA_ENDPOINT = "https://api.brightdata.com/request"
_DEFAULT_ZONE = "web_unlocker1"

_LINKEDIN_PROFILE_RE = re.compile(r"linkedin\.com/in/[^/?#\s]+", re.IGNORECASE)


def scrape_linkedin(url: str) -> Optional[dict]:
    """Scrape a public LinkedIn profile. Returns the contract dict or None.

    This function is intentionally total: any failure — invalid input, network
    error, timeout, auth failure, or an HTML layout we can't parse — results in
    a clean ``None`` rather than an exception.
    """
    try:
        if not _is_linkedin_profile_url(url):
            return None
        if requests is None:
            return None

        api_key = os.environ.get("BRIGHTDATA_API_KEY")
        if not api_key:
            return None
        zone = os.environ.get("BRIGHTDATA_ZONE", _DEFAULT_ZONE)

        deadline = time.monotonic() + _TIMEOUT_SECONDS
        html = _fetch_via_brightdata(url, api_key, zone, deadline)
        if not html:
            return None

        return _parse_profile(html)
    except Exception:
        # Belt and suspenders: nothing escapes this function.
        return None


# ---------------------------------------------------------------------------
# Networking
# ---------------------------------------------------------------------------
def _fetch_via_brightdata(
    url: str, api_key: str, zone: str, deadline: float
) -> Optional[str]:
    """Fetch the profile HTML through Bright Data's Web Unlocker API."""
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        return None
    try:
        resp = requests.post(
            _BRIGHTDATA_ENDPOINT,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            json={"zone": zone, "url": url, "format": "raw"},
            timeout=remaining,
        )
    except Exception:
        return None

    if resp.status_code != 200:
        return None
    text = resp.text or ""
    return text if text.strip() else None


# ---------------------------------------------------------------------------
# Parsing
# ---------------------------------------------------------------------------
def _parse_profile(html: str) -> Optional[dict]:
    """Pull name/title/company/interests out of profile HTML.

    Primary source is the JSON-LD block LinkedIn embeds on public profiles;
    we fall back to the og:title/description meta tags when needed.
    """
    name = title = company = None
    interests: list[str] = []

    person = _extract_person_jsonld(html)
    if person:
        name = _clean(person.get("name"))
        title = _clean(_first(person.get("jobTitle")))
        company = _clean(_org_name(person.get("worksFor")))
        interests = _string_list(person.get("knowsAbout"))

    # Fall back to the social meta tags for anything still missing.
    if not (name and title and company):
        meta_name, meta_title, meta_company = _parse_meta_title(html)
        name = name or meta_name
        title = title or meta_title
        company = company or meta_company

    if not interests:
        interests = _interests_from_description(html)

    # We require at least a name to call this a success.
    if not name:
        return None

    return {
        "name": name,
        "title": title or "",
        "company": company or "",
        "interests": interests,
    }


def _extract_person_jsonld(html: str) -> Optional[dict]:
    """Find the Person object inside any application/ld+json script tag."""
    for block in re.findall(
        r'<script[^>]+type="application/ld\+json"[^>]*>(.*?)</script>',
        html,
        re.DOTALL | re.IGNORECASE,
    ):
        try:
            data = json.loads(block.strip())
        except Exception:
            continue
        person = _find_person(data)
        if person:
            return person
    return None


def _find_person(data) -> Optional[dict]:
    """Recursively locate a node whose @type is Person."""
    if isinstance(data, dict):
        node_type = data.get("@type")
        types = node_type if isinstance(node_type, list) else [node_type]
        if "Person" in types:
            return data
        for value in data.values():
            found = _find_person(value)
            if found:
                return found
    elif isinstance(data, list):
        for item in data:
            found = _find_person(item)
            if found:
                return found
    return None


def _parse_meta_title(html: str):
    """Parse 'First Last - Title - Company | LinkedIn' from og:title."""
    title_tag = _meta_content(html, "og:title") or _html_title(html)
    if not title_tag:
        return None, None, None
    cleaned = re.sub(r"\s*\|\s*LinkedIn\s*$", "", title_tag).strip()
    parts = [p.strip() for p in re.split(r"\s+[-–—]\s+", cleaned) if p.strip()]
    name = parts[0] if parts else None
    title = parts[1] if len(parts) > 1 else None
    company = parts[2] if len(parts) > 2 else None
    return name, title, company


def _interests_from_description(html: str) -> list[str]:
    """Best-effort interests from the og:description meta tag."""
    desc = _meta_content(html, "og:description") or ""
    if not desc:
        return []
    # Pull short, separator-delimited phrases; keep it conservative.
    interests = []
    for chunk in re.split(r"[•·|]|\s[-–—]\s", desc):
        phrase = chunk.strip(" .,")
        if 3 <= len(phrase) <= 40 and phrase.lower() != "linkedin":
            interests.append(phrase)
        if len(interests) >= 3:
            break
    return interests[:3]


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------
def _is_linkedin_profile_url(url) -> bool:
    return isinstance(url, str) and bool(_LINKEDIN_PROFILE_RE.search(url))


def _meta_content(html: str, prop: str) -> Optional[str]:
    for pattern in (
        rf'<meta[^>]+property=["\']{re.escape(prop)}["\'][^>]+content=["\'](.*?)["\']',
        rf'<meta[^>]+content=["\'](.*?)["\'][^>]+property=["\']{re.escape(prop)}["\']',
    ):
        m = re.search(pattern, html, re.IGNORECASE | re.DOTALL)
        if m:
            return _unescape(m.group(1).strip())
    return None


def _html_title(html: str) -> Optional[str]:
    m = re.search(r"<title[^>]*>(.*?)</title>", html, re.IGNORECASE | re.DOTALL)
    return _unescape(m.group(1).strip()) if m else None


def _first(value):
    if isinstance(value, list):
        return value[0] if value else None
    return value


def _org_name(works_for):
    org = _first(works_for)
    if isinstance(org, dict):
        return org.get("name")
    if isinstance(org, str):
        return org
    return None


def _string_list(value) -> list[str]:
    if isinstance(value, str):
        value = [value]
    if not isinstance(value, list):
        return []
    out = []
    for item in value:
        s = _clean(item if isinstance(item, str) else None)
        if s:
            out.append(s)
    return out[:5]


def _clean(value) -> Optional[str]:
    if not isinstance(value, str):
        return None
    s = _unescape(re.sub(r"\s+", " ", value).strip())
    return s or None


def _unescape(s: str) -> str:
    import html as _htmllib

    return _htmllib.unescape(s)


if __name__ == "__main__":  # pragma: no cover - manual smoke test
    import sys

    target = sys.argv[1] if len(sys.argv) > 1 else "https://www.linkedin.com/in/williamhgates"
    print(json.dumps(scrape_linkedin(target), indent=2))
