import os
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import scrapers                                              # noqa: E402
from core import ai_filter                                   # noqa: E402
from core.extract import required_years                      # noqa: E402
from core.filters import description_rejection, doubts, listing_rejection  # noqa: E402
from core.models import Job                                  # noqa: E402
from core.notifier import format_digests, format_job         # noqa: E402
from core.storage import Store                               # noqa: E402
from core.terms import match_terms                           # noqa: E402

CONFIG = {"positive_keywords": ["Junior", "Unity", "Intern"], "negative_keywords": ["Senior", "Lead"],
          "description_negative_keywords": ["5+ years"], "max_years_experience": 2,
          "excluded_levels": ["Mid", "Middle"]}


def job(title, description=""):
    return Job(id="1", title=title, url="https://example.com/a_(b)", description=description)


def passes_listing(candidate, config):
    return not listing_rejection(candidate, config) and bool(candidate.matched)


def passes_description(candidate, config):
    return (not description_rejection(candidate, config), "")


class CoreTests(unittest.TestCase):
    def test_whole_words_only(self):
        self.assertEqual(match_terms("Community and internal opportunity", ["Unity", "Intern"]), [])
        self.assertEqual(match_terms("Unity/C# Intern", ["Unity", "Intern"]), ["Unity", "Intern"])

    def test_listing(self):
        self.assertTrue(passes_listing(job("Junior Unity Developer"), CONFIG))
        self.assertFalse(passes_listing(job("Senior Unity Developer"), CONFIG))
        self.assertFalse(passes_listing(job("Producer"), CONFIG))

    def test_excluded_level(self):
        mid = job("Unity Developer")
        mid.level = "middle"
        self.assertFalse(passes_listing(mid, CONFIG))

    def test_description(self):
        self.assertFalse(passes_description(job("x", "6+ years of experience"), CONFIG)[0])
        self.assertFalse(passes_description(job("x", "3-5 years of professional experience"), CONFIG)[0])
        self.assertTrue(passes_description(job("x", "1-2 years of experience"), CONFIG)[0])
        self.assertIsNone(required_years("Our studio was founded 12 years ago."))

    def test_structured_years(self):
        candidate = job("Unity Developer")
        candidate.years = 5
        self.assertFalse(passes_description(candidate, CONFIG)[0])

    def test_ai_filter_request(self):
        response = SimpleNamespace(stop_reason="end_turn", content=[
            SimpleNamespace(type="thinking"),
            SimpleNamespace(type="text", text='{"suitable": false, "reason": "no", "required_experience": "4 anni"}')])
        candidate = job("Junior Dev", "text")
        with patch.dict(os.environ, {"ANTHROPIC_API_KEY": "test"}), patch("anthropic.Anthropic") as client:
            client.return_value.messages.create.return_value = response
            result = ai_filter.check(candidate, {"candidate_profile": "junior"})
        sent = client.return_value.messages.create.call_args.kwargs
        self.assertEqual(result, (False, "no"))
        self.assertEqual(candidate.experience, "4 anni")
        self.assertEqual(sent["model"], "claude-haiku-5-5")
        self.assertEqual(sent["output_config"]["format"]["type"], "json_schema")

    def test_location(self):
        config = {**CONFIG, "excluded_locations": ["Poland", "China"]}
        candidate = job("Junior Dev")
        for place, remote, expected in [("Warsaw, Poland", None, False), ("Zurich, Switzerland", None, True),
                                        ("Shanghai, China | London, UK", None, True), ("Poland", True, True),
                                        ("", None, True)]:
            candidate.location, candidate.remote = place, remote
            self.assertEqual(passes_listing(candidate, config), expected, place)

    def test_wp_job_feed(self):
        xml = ('<rss xmlns:job_listing="https://x"><channel><item><title>Junior Artist</title>'
               '<link>https://x/job/1</link><guid>1</guid><job_listing:location>Bern</job_listing:location>'
               '<job_listing:company>Studio</job_listing:company></item></channel></rss>')
        found = scrapers.create({"parser": "wpjobfeed", "url": "https://x"}, None).parse_feed(xml)
        self.assertEqual((found[0].title, found[0].company, found[0].location), ("Junior Artist", "Studio", "Bern"))

    def test_studio_history_is_not_a_requirement(self):
        for text in ["Our team has 20+ years of experience.", "Founded 10+ years ago, we make games.",
                     "We bring 15 years of combined experience."]:
            self.assertIsNone(required_years(text), text)
        self.assertEqual(required_years("You have 5+ years in game development."), 5)

    def test_doubtful(self):
        config = {**CONFIG, "doubtful_levels": ["Mid"], "description_keywords": ["Unity"]}
        candidate = job("Gameplay Programmer", "You know Unity well.")
        self.assertEqual(listing_rejection(candidate, config), "")
        self.assertEqual(doubts(candidate, config), ["keyword solo nella descrizione"])
        self.assertEqual(candidate.matched, ["Unity"])

    def test_same_title_other_city(self):
        store = Store(Path("does-not-exist.json"))
        store.add("A", "1", "studio|dev", "Montreal, Canada")
        self.assertTrue(store.seen_elsewhere("B", "studio|dev", "Montreal, QC"))
        self.assertFalse(store.seen_elsewhere("B", "studio|dev", "Toronto, Canada"))

    def test_digest(self):
        item = {"title": "Dev (Jr.)", "company": "S", "location": "", "url": "https://x/a", "why": "livello Mid"}
        messages = format_digests([item] * 23)
        self.assertEqual([count for _, count in messages], [10, 10, 3])
        self.assertLess(max(len(text) for text, _ in messages), 4096)

    def test_message(self):
        text = format_job(job("C++ Dev (Jr.)"))
        self.assertIn("non dichiarato", text)
        self.assertIn(r"C\+\+ Dev \(Jr\.\)", text)
        self.assertIn(r"a_(b\)", text)


if __name__ == "__main__":
    unittest.main()
