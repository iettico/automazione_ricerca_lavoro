from bs4 import BeautifulSoup

from core.extract import MAX_DESCRIPTION
from core.models import Job

from .base import BaseScraper

ICONS = {"la-building-o": "company", "la-map-marker": "location", "la-area-chart": "level"}


class Scraper(BaseScraper):
    def fetch(self):
        # paid ads are pinned on top, so new ones may start on a later page
        jobs = []
        for page in range(1, self.site.get("pages", 1) + 1):
            url = self.url if page == 1 else f"{self.url}?page={page}"
            jobs += self.parse(BeautifulSoup(self.get_page(url), "lxml"))
        return jobs

    def parse(self, soup):
        jobs = []
        for card in soup.select(".employer-job-listing-single"):
            anchor = card.select_one("h5 a[href]")
            if not anchor:
                continue
            info = {}
            for icon in card.select("p i.la"):
                for css, name in ICONS.items():
                    if css in icon.get("class", []):
                        info[name] = " ".join(icon.find_parent("p").get_text(" ").split())
            url = self.link(anchor["href"])
            remote = True if "remote" in info.get("location", "").lower() else None
            jobs.append(Job(id=url, url=url, title=anchor.get_text(strip=True), remote=remote, **info))
        return jobs

    def enrich(self, job):
        # no JSON-LD here: read the main text of the page
        soup = BeautifulSoup(self.get_page(job.url), "lxml")
        main = soup.select_one(".job-view-leftbar, .job-details, main")
        if main:
            for tag in main(["script", "style"]):
                tag.decompose()
            job.description = " ".join(main.get_text(" ").split())[:MAX_DESCRIPTION]
