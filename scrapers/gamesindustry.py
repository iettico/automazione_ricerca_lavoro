from core.models import Job

from .base import BaseScraper


class Scraper(BaseScraper):
    def parse(self, soup):
        jobs = []
        for card in soup.select("article.node-job"):
            anchor = card.select_one("h2 a[href]")
            if not anchor:
                continue
            url = self.link(anchor["href"])
            jobs.append(Job(id=url, url=url, title=anchor.get_text(strip=True),
                            company=self.text(card, ".recruiter-company-profile-job-organization"),
                            location=self.text(card, ".location")))
        return jobs
