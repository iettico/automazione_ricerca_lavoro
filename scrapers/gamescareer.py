from core.models import Job

from .base import BaseScraper


class Scraper(BaseScraper):
    def parse(self, soup):
        jobs = []
        for card in soup.select(".joblist_element_top"):
            anchor = card.select_one('[itemprop="title"] a[href]')
            if not anchor:
                continue
            url = self.link(anchor["href"])
            place = [self.text(card, f'[itemprop="{k}"]') for k in ("addressLocality", "addressCountry")]
            jobs.append(Job(id=url, url=url, title=anchor.get_text(strip=True),
                            company=self.text(card, '[itemprop="hiringOrganization"] [itemprop="name"]'),
                            location=", ".join(p for p in place if p)))
        return jobs
