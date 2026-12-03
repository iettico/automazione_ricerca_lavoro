from core.models import Job

from .base import BaseScraper


class Scraper(BaseScraper):
    def parse(self, soup):
        jobs = []
        for card in soup.select('a.job-card[href^="/careers/"]'):
            url = self.link(card["href"])
            parts = card.select(".job-link-mobile .job-card-text-smol:not(.w-condition-invisible)")
            parts = [p.get_text(strip=True) for p in parts if p.get_text(strip=True) not in ("", "|")]
            jobs.append(Job(id=url, url=url, title=self.text(card, ".job-link-mobile .text-block-14"),
                            company=parts[0] if parts else "", location=" | ".join(parts[1:])))
        return jobs
