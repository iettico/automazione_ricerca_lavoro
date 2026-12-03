"""Any studio hiring through Greenhouse: set "board" in config.json."""
from core.extract import MAX_DESCRIPTION, clean_text
from core.models import Job

from .base import BaseScraper

API = "https://boards-api.greenhouse.io/v1/boards/{}/jobs"


class Scraper(BaseScraper):
    def fetch(self):
        data = self.get_json(API.format(self.site["board"]))
        return [Job(id=str(j["id"]), title=j["title"].strip(), url=j["absolute_url"],
                    company=self.site.get("company", self.site["board"]),
                    location=(j.get("location") or {}).get("name", "")) for j in data["jobs"]]

    def enrich(self, job):
        data = self.get_json(API.format(self.site["board"]) + f"/{job.id}")
        job.description = clean_text(data.get("content", ""))[:MAX_DESCRIPTION]
