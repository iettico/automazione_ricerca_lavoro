"""RSS feed of WordPress "WP Job Manager" boards (used by the Swiss SGDA)."""
from xml.etree import ElementTree

from core.extract import MAX_DESCRIPTION, clean_text
from core.models import Job

from .base import BaseScraper

CONTENT = "{http://purl.org/rss/1.0/modules/content/}encoded"


class Scraper(BaseScraper):
    has_detail = False

    def fetch(self):
        return self.parse_feed(self.get_page(self.site["feed"]))

    def parse_feed(self, xml: str) -> list[Job]:
        jobs = []
        for item in ElementTree.fromstring(xml.strip().encode()).iter("item"):
            # extra fields live in the board's own namespace
            extra = {child.tag.split("}")[-1]: (child.text or "").strip() for child in item}
            url = item.findtext("link", "").strip()
            jobs.append(Job(
                id=item.findtext("guid") or url, url=url, title=item.findtext("title", "").strip(),
                company=extra.get("company", ""), location=extra.get("location") or self.site.get("location", ""),
                description=clean_text(item.findtext(CONTENT) or item.findtext("description") or "")[:MAX_DESCRIPTION]))
        return jobs
