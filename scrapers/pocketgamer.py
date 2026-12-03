from bs4 import BeautifulSoup

from core.extract import MAX_DESCRIPTION
from core.models import Job

from .base import BaseScraper


class Scraper(BaseScraper):
    def parse(self, soup):
        jobs = []
        for card in soup.select('a.item[href^="/jobs/"]'):
            strap = card.select_one(".strap")
            company = self.text(card, ".strap strong")
            place = strap.get_text(" ", strip=True)[len(company):].strip() if strap else ""
            url = self.link(card["href"])
            title = self.text(card, "h1")
            if title:
                remote = True if "remote" in place.lower() else None
                jobs.append(Job(id=url, url=url, title=title, company=company, location=place, remote=remote))
        return jobs

    def enrich(self, job):
        soup = BeautifulSoup(self.get_page(job.url), "lxml")
        body = soup.select_one(".job-ad")
        if body:
            job.description = " ".join(body.get_text(" ").split())[:MAX_DESCRIPTION]
