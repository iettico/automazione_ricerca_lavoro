from core.models import Job

from .base import BaseScraper


class Scraper(BaseScraper):
    def parse(self, soup):
        jobs = []
        for card in soup.select('a.card[href*="/jobs/"]'):
            url = self.link(card["href"])
            salary = card.select_one(".sal")
            jobs.append(Job(id=url, url=url, title=self.text(card, "h3"), company=self.text(card, ".sub b"),
                            location=self.text(card, ".scope"), remote=True,
                            salary=(salary.get("title") or salary.get_text(strip=True)) if salary else ""))
        return jobs
