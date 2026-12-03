from core.models import Job

from .base import BaseScraper


class Scraper(BaseScraper):
    def parse(self, soup):
        jobs = []
        for card in soup.select("div.job"):
            anchor = card.select_one("a.title[href]")
            if not anchor:
                continue
            url = self.link(anchor["href"])
            jobs.append(Job(id=url, url=url, title=anchor.get_text(strip=True),
                            company=self.text(card, "a.c"), location=self.text(card, "a.w")))
        return jobs
