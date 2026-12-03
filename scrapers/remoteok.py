"""Remote OK public API. Their terms ask to name the source and link back (the alert does both)."""
from core.extract import MAX_DESCRIPTION, clean_text, format_salary
from core.models import Job

from .base import BaseScraper

API = "https://remoteok.com/api?tags=game"


class Scraper(BaseScraper):
    has_detail = False

    def fetch(self):
        return [Job(id=str(j["id"]), title=j["position"].strip(), url=j["url"], company=j.get("company") or "",
                    location=j.get("location") or "", remote=True,
                    salary=format_salary(j.get("salary_min"), j.get("salary_max"), "USD", "year"),
                    description=clean_text(j.get("description") or "")[:MAX_DESCRIPTION])
                for j in self.get_json(API) if j.get("position")]  # the first item is a legal notice
