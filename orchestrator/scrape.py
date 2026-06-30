def scrape_linkedin(url: str | None) -> dict | None:
    if url is None:
        return None
    return {
        "name": "Test User",
        "title": "Engineer",
        "company": "Acme",
        "interests": ["AI"],
    }
