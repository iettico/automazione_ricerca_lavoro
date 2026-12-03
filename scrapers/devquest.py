"""DevQuest publishes its whole board as a data file (jobs.js)."""
import json

from core.models import Job

from .base import BaseScraper


class Scraper(BaseScraper):
    def fetch(self):
        raw = self.get_page(self.link("/jobs.js"))
        data = json.JSONDecoder().raw_decode(raw[raw.index("{"):])[0]
        jobs = []
        for item in data["jobs"]:
            yoe, salary = item.get("yoe"), item.get("salary")
            jobs.append(Job(
                id=item["id"], title=item["title"].strip(), url=self.link(f"/job/{item['id']}"),
                company=item.get("studio") or "", location=item.get("location") or "",
                remote={"Remote": True, "Hybrid": False, "Onsite": False}.get(item.get("workType")),
                salary=salary if isinstance(salary, str) else "",
                years=yoe if isinstance(yoe, int) else None,
                skills=list(item.get("tech") or []), level=item.get("seniority") or "",
                experience=f"{yoe}+ anni" if isinstance(yoe, int) else ""))
        return jobs
