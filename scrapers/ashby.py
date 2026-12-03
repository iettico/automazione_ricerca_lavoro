"""Any studio hiring through Ashby: set "board" in config.json."""
from core.extract import MAX_DESCRIPTION
from core.models import Job

from .base import BaseScraper

API = "https://api.ashbyhq.com/posting-api/job-board/{}?includeCompensation=true"


class Scraper(BaseScraper):
    has_detail = False

    def fetch(self):
        data = self.get_json(API.format(self.site["board"]))
        return [Job(id=j["id"], title=j["title"].strip(), url=j["jobUrl"],
                    company=self.site.get("company", self.site["board"]), location=j.get("location") or "",
                    remote=j.get("isRemote"),
                    salary=(j.get("compensation") or {}).get("compensationTierSummary") or "",
                    description=(j.get("descriptionPlain") or "")[:MAX_DESCRIPTION])
                for j in data["jobs"] if j.get("isListed", True)]
