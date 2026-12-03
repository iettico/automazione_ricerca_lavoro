"""Any studio hiring through Lever: set "board" in config.json."""
from core.extract import MAX_DESCRIPTION, clean_text
from core.models import Job

from .base import BaseScraper

API = "https://api.lever.co/v0/postings/{}?mode=json"


class Scraper(BaseScraper):
    has_detail = False

    def fetch(self):
        jobs = []
        for j in self.get_json(API.format(self.site["board"])):
            extra = " ".join(clean_text(x.get("content", "")) for x in j.get("lists") or [])
            kind = j.get("workplaceType")
            jobs.append(Job(
                id=j["id"], title=j["text"].strip(), url=j["hostedUrl"],
                company=self.site.get("company", self.site["board"]),
                location=(j.get("categories") or {}).get("location") or "",
                remote={"remote": True, "onsite": False, "hybrid": False}.get(kind),
                description=f"{j.get('descriptionPlain') or ''} {extra}"[:MAX_DESCRIPTION]))
        return jobs
