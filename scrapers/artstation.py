"""ArtStation public JSON API: the listing already contains every field."""
from core.extract import MAX_DESCRIPTION, clean_text, format_salary
from core.models import Job

from .base import BaseScraper

API = "https://www.artstation.com/api/v2/jobs/public/jobs.json?page={}&per_page=50"


class Scraper(BaseScraper):
    has_detail = False

    def fetch(self):
        jobs, page, total = [], 1, 1
        while len(jobs) < total and page <= 5:
            data = self.get_json(API.format(page))
            total = data["total_count"]
            if not data["data"]:
                break
            for item in data["data"]:
                places = [(x.get("locality") or {}).get("formatted_name")
                          for x in item.get("recruitment_localities") or []]
                pay = item.get("salary_range") or {}
                skills = item.get("skills") or ""
                jobs.append(Job(
                    id=str(item["id"]), url=f"https://www.artstation.com/jobs/{item['hash_id']}",
                    title=item["title"].strip(), company=item.get("company_name") or "",
                    location=" | ".join(p for p in places if p),
                    remote=bool(item.get("work_remotely")), level=item.get("level") or "",
                    salary=format_salary(pay.get("min_salary"), pay.get("max_salary"),
                                         pay.get("currency"), pay.get("period")),
                    skills=[s.strip() for s in clean_text(skills).split(",") if s.strip()] if len(skills) < 300 else [],
                    description=clean_text(item.get("description") or "")[:MAX_DESCRIPTION]))
            page += 1
        return jobs
