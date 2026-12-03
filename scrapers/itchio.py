"""itch.io jobs: indie projects, often contract work. Check that the job is paid."""
from bs4 import BeautifulSoup

from core.extract import MAX_DESCRIPTION
from core.models import Job

from .base import BaseScraper


class Scraper(BaseScraper):
    def parse(self, soup):
        jobs = []
        for card in soup.select(".job_listing_data"):
            anchor = card.select_one(".job_listing_title a[href]")
            if not anchor:
                continue
            url = self.link(anchor["href"])
            tags = [a.get_text(strip=True) for a in card.select(".tags a")]
            jobs.append(Job(id=url, url=url, title=anchor.get_text(strip=True),
                            company=self.text(card, ".job_listing_author"), skills=tags,
                            remote=True if "Remote friendly" in tags else None))
        return jobs

    def enrich(self, job):
        soup = BeautifulSoup(self.get_page(job.url), "lxml")
        body = soup.select_one(".details_column")
        if body:
            job.description = " ".join(body.get_text(" ").split())[:MAX_DESCRIPTION]
