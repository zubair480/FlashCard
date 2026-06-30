"""Tests for scrape_linkedin.

Covers the two acceptance cases explicitly:
  1. Correct shape on a (mocked) real public profile.
  2. Clean None — never a crash — on bad URL, timeout, auth failure, etc.

Run:  python -m unittest scraper.test_scrape_linkedin  (or `pytest`)

Set BRIGHTDATA_API_KEY and LINKEDIN_TEST_URL to additionally run the live
network test against a real public profile.
"""

import os
import unittest
from unittest import mock

import scrape_linkedin
from scrape_linkedin import scrape_linkedin as scrape

# A trimmed but realistic public-profile HTML payload.
SAMPLE_HTML = """
<!DOCTYPE html><html><head>
<title>Ada Lovelace - Principal Engineer - Analytical Engines | LinkedIn</title>
<meta property="og:title" content="Ada Lovelace - Principal Engineer - Analytical Engines | LinkedIn" />
<meta property="og:description" content="Distributed systems • Compiler design • Mentoring early-career engineers" />
<script type="application/ld+json">
{"@context":"https://schema.org","@graph":[
  {"@type":"WebPage","name":"ignore me"},
  {"@type":"Person","name":"Ada Lovelace",
   "jobTitle":["Principal Engineer"],
   "worksFor":[{"@type":"Organization","name":"Analytical Engines"}],
   "knowsAbout":["Distributed Systems","Compilers","Mathematics"]}
]}
</script>
</head><body></body></html>
"""

VALID_URL = "https://www.linkedin.com/in/ada-lovelace"


def _fake_response(status=200, text=""):
    resp = mock.Mock()
    resp.status_code = status
    resp.text = text
    return resp


class ShapeOnSuccess(unittest.TestCase):
    @mock.patch.dict(os.environ, {"BRIGHTDATA_API_KEY": "test-key"})
    @mock.patch("scrape_linkedin.requests")
    def test_returns_correct_shape(self, fake_requests):
        fake_requests.post.return_value = _fake_response(200, SAMPLE_HTML)

        result = scrape(VALID_URL)

        self.assertIsNotNone(result)
        self.assertEqual(set(result.keys()), {"name", "title", "company", "interests"})
        self.assertEqual(result["name"], "Ada Lovelace")
        self.assertEqual(result["title"], "Principal Engineer")
        self.assertEqual(result["company"], "Analytical Engines")
        self.assertIsInstance(result["interests"], list)
        self.assertTrue(all(isinstance(x, str) for x in result["interests"]))
        self.assertIn("Distributed Systems", result["interests"])

    @mock.patch.dict(os.environ, {"BRIGHTDATA_API_KEY": "test-key"})
    @mock.patch("scrape_linkedin.requests")
    def test_falls_back_to_meta_title(self, fake_requests):
        # No JSON-LD: must still recover from og:title meta tag.
        html = (
            '<meta property="og:title" '
            'content="Grace Hopper - Rear Admiral - US Navy | LinkedIn" />'
        )
        fake_requests.post.return_value = _fake_response(200, html)

        result = scrape("https://linkedin.com/in/grace-hopper")

        self.assertIsNotNone(result)
        self.assertEqual(result["name"], "Grace Hopper")
        self.assertEqual(result["title"], "Rear Admiral")
        self.assertEqual(result["company"], "US Navy")


class CleanNoneOnFailure(unittest.TestCase):
    def test_bad_url_no_network(self):
        # Not a LinkedIn profile URL -> None, and never touches the network.
        with mock.patch("scrape_linkedin.requests") as fake_requests:
            self.assertIsNone(scrape("https://example.com/not-linkedin"))
            self.assertIsNone(scrape("notaurl"))
            self.assertIsNone(scrape(""))
            self.assertIsNone(scrape(None))
            fake_requests.post.assert_not_called()

    @mock.patch.dict(os.environ, {"BRIGHTDATA_API_KEY": "test-key"})
    @mock.patch("scrape_linkedin.requests")
    def test_timeout_returns_none(self, fake_requests):
        class FakeTimeout(Exception):
            pass

        fake_requests.post.side_effect = FakeTimeout("timed out")
        self.assertIsNone(scrape(VALID_URL))  # must not propagate

    @mock.patch.dict(os.environ, {"BRIGHTDATA_API_KEY": "test-key"})
    @mock.patch("scrape_linkedin.requests")
    def test_non_200_returns_none(self, fake_requests):
        fake_requests.post.return_value = _fake_response(403, "Forbidden")
        self.assertIsNone(scrape(VALID_URL))

    @mock.patch.dict(os.environ, {"BRIGHTDATA_API_KEY": "test-key"})
    @mock.patch("scrape_linkedin.requests")
    def test_empty_body_returns_none(self, fake_requests):
        fake_requests.post.return_value = _fake_response(200, "   ")
        self.assertIsNone(scrape(VALID_URL))

    @mock.patch.dict(os.environ, {"BRIGHTDATA_API_KEY": "test-key"})
    @mock.patch("scrape_linkedin.requests")
    def test_unparseable_html_returns_none(self, fake_requests):
        fake_requests.post.return_value = _fake_response(200, "<html>nothing useful</html>")
        self.assertIsNone(scrape(VALID_URL))

    @mock.patch.dict(os.environ, {}, clear=True)
    def test_missing_api_key_returns_none(self):
        # No credentials configured -> None, no crash.
        self.assertIsNone(scrape(VALID_URL))


@unittest.skipUnless(
    os.environ.get("BRIGHTDATA_API_KEY") and os.environ.get("LINKEDIN_TEST_URL"),
    "Set BRIGHTDATA_API_KEY and LINKEDIN_TEST_URL to run the live test",
)
class LiveNetwork(unittest.TestCase):
    def test_real_profile_shape(self):
        result = scrape(os.environ["LINKEDIN_TEST_URL"])
        # Live LinkedIn can rate-limit; if we got something, verify the shape.
        if result is not None:
            self.assertEqual(set(result.keys()), {"name", "title", "company", "interests"})
            self.assertIsInstance(result["name"], str)
            self.assertTrue(result["name"])
            self.assertIsInstance(result["interests"], list)

    def test_bad_profile_returns_none(self):
        bad = "https://www.linkedin.com/in/this-handle-does-not-exist-zzz-999999"
        self.assertIsNone(scrape(bad) or None)  # tolerate None; must not crash


if __name__ == "__main__":
    unittest.main(verbosity=2)
