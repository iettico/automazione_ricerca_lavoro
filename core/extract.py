"""Shared extraction: schema.org JobPosting (JSON-LD), salary, skills, years of experience."""
import html
import json
import re

from bs4 import BeautifulSoup

from .models import Job
from .terms import match_terms

MAX_DESCRIPTION = 6000


def clean_text(value: str) -> str:
    if not value:
        return ""
    if "&lt;" in value:
        value = html.unescape(value)
    soup = BeautifulSoup(value, "lxml")
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    return re.sub(r"\s+", " ", soup.get_text(" ")).strip()


def find_job_posting(page: str) -> dict | None:
    soup = BeautifulSoup(page, "lxml")
    for script in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(script.string or script.get_text(), strict=False)
        except ValueError:
            continue
        items = data if isinstance(data, list) else data.get("@graph", [data])
        for item in items:
            if isinstance(item, dict) and item.get("@type") == "JobPosting":
                return item
    return None


def format_salary(low, high, currency="", period="") -> str:
    numbers = []
    for n in (low, high):
        try:
            if float(n) > 0:
                numbers.append(f"{float(n):,.0f}".replace(",", "."))
        except (TypeError, ValueError):
            pass
    if not numbers:
        return ""
    text = " - ".join(dict.fromkeys(numbers))
    period = {"year": "anno", "month": "mese", "week": "settimana", "day": "giorno", "hour": "ora"}.get(
        str(period or "").lower(), "")
    return f"{text} {currency or ''}".strip() + (f" / {period}" if period else "")


def apply_job_posting(job: Job, data: dict) -> None:
    """Fills only what the listing did not already provide."""
    job.description = clean_text(data.get("description", ""))[:MAX_DESCRIPTION] or job.description
    org = data.get("hiringOrganization")
    if not job.company and isinstance(org, dict):
        job.company = clean_text(org.get("name", ""))

    if not job.location:
        locations = data.get("jobLocation") or []
        places = []
        for loc in locations if isinstance(locations, list) else [locations]:
            address = loc.get("address") if isinstance(loc, dict) else None
            if isinstance(address, str):
                places.append(address)
            elif isinstance(address, dict):
                parts = [address.get(k) for k in ("addressLocality", "addressRegion", "addressCountry")]
                parts = [p.get("name") if isinstance(p, dict) else p for p in parts]
                places.append(", ".join(dict.fromkeys(str(p) for p in parts if p)))
        job.location = " | ".join(dict.fromkeys(p for p in places if p))[:200]

    if str(data.get("jobLocationType", "")).upper() == "TELECOMMUTE":
        job.remote = True

    salary = data.get("baseSalary")
    if not job.salary and isinstance(salary, dict):
        value = salary.get("value")
        if isinstance(value, dict):
            job.salary = format_salary(value.get("minValue", value.get("value")), value.get("maxValue"),
                                       salary.get("currency"), value.get("unitText"))
        else:
            job.salary = format_salary(value, None, salary.get("currency"))

    skills = data.get("skills")
    if not job.skills and isinstance(skills, str) and len(skills) < 300:
        job.skills = [s.strip() for s in clean_text(skills).split(",") if s.strip()]


SALARY_RE = re.compile(
    r"(?:[$£€]\s?\d{1,3}(?:[.,]\d{3})+|[$£€]\s?\d{2,3}(?:\.\d)?k)"
    r"(?:\s*(?:-|–|—|to)\s*[$£€]?\s?\d{1,3}(?:(?:[.,]\d{3})+|(?:\.\d)?k))?", re.I)
YEARS_RE = re.compile(
    r"\b(\d{1,2})\s*(\+)?(?:\s*(?:-|–|—|to)\s*\d{1,2}\+?)?\s*(?:years?|yrs?)\b", re.I)


# the years must be about experience ...
ASKED_RE = re.compile(r"experience|similar (role|position)|working (as|in|with)|"
                      r"in (the )?(game|games|gaming|industry|a similar)", re.I)
# ... and not about the studio or its team
STUDIO_RE = re.compile(r"\b(combined|collective|founded|we have|we've|we bring|for over|"
                       r"(our|the) (team|studio|company|founders)( (has|have|brings))?)\b[^.]{0,30}$", re.I)


def required_years(text: str) -> int | None:
    """Highest minimum number of years of experience asked to the candidate, or None."""
    found = []
    for m in YEARS_RE.finditer(text):
        before = text[max(0, m.start() - 60): m.start()]
        context = text[max(0, m.start() - 60): m.end() + 80]
        if ASKED_RE.search(context) and not STUDIO_RE.search(before) and int(m.group(1)) <= 20:
            found.append(int(m.group(1)))
    return max(found) if found else None


def complete_from_text(job: Job, skill_keywords: list[str]) -> None:
    """Fills the remaining fields by reading the text of the ad."""
    if not job.salary:
        m = SALARY_RE.search(job.description)
        # a bare amount is often revenue or funding: require salary wording nearby
        if m and re.search(r"salary|compensation|\bpay\b|wage|per (year|annum|hour|month)",
                           job.description[max(0, m.start() - 100): m.end() + 60], re.I):
            job.salary = m.group(0)
    found = match_terms(f"{job.title} {job.description}", skill_keywords)
    job.skills = list(dict.fromkeys(job.skills + found))[:12]
    if not job.experience:
        years = required_years(job.description)
        job.experience = f"{years}+ anni" if years is not None else job.level
    if job.remote is None and re.search(r"\bremote\b", f"{job.title} {job.location}", re.I):
        job.remote = True
