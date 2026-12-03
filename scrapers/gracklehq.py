"""GrackleHQ links out to each studio's own system, so only listing data is used."""
from core.models import Job

from .base import BaseScraper


class Scraper(BaseScraper):
    has_detail = False

    def parse(self, soup):
        jobs = []
        for card in soup.select("div.joblisting"):
            anchor = card.select_one('a[href^="/rd/"]')
            if not anchor:
                continue
            info = card.find("div", recursive=False)
            line = " ".join(info.get_text(" ").split()) if info else ""
            company, _, location = line.partition(" - ")
            url = self.link(anchor["href"])
            jobs.append(Job(id=url, url=url, title=anchor.get_text(strip=True),
                            company=company, location=location))
        return jobs
