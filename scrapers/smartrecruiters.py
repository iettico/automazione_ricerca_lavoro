"""Any studio hiring through SmartRecruiters: set "board" in config.json."""
from core.extract import MAX_DESCRIPTION, clean_text
from core.models import Job

from .base import BaseScraper

API = "https://api.smartrecruiters.com/v1/companies/{}/postings"


class Scraper(BaseScraper):
    def fetch(self):
        jobs, total = [], 1
        while len(jobs) < total and len(jobs) < 500:
            data = self.get_json(API.format(self.site["board"]) + f"?limit=100&offset={len(jobs)}")
            total = data["totalFound"]
            if not data["content"]:
                break
            for j in data["content"]:
                place = j.get("location") or {}
                jobs.append(Job(
                    id=j["id"], title=j["name"].strip(),
                    url=f"https://jobs.smartrecruiters.com/{self.site['board']}/{j['id']}",
                    company=self.site.get("company", self.site["board"]),
                    location=place.get("fullLocation") or place.get("city") or "",
                    remote=True if place.get("remote") else None,
                    level=(j.get("experienceLevel") or {}).get("label", "")))
        return jobs

    def enrich(self, job):
        data = self.get_json(API.format(self.site["board"]) + f"/{job.id}")
        sections = (data.get("jobAd") or {}).get("sections") or {}
        text = " ".join(sections.get(k, {}).get("text", "") for k in ("jobDescription", "qualifications"))
        job.description = clean_text(text)[:MAX_DESCRIPTION]
        job.url = data.get("postingUrl") or job.url
