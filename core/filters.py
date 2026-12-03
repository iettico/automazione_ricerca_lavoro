"""Two-stage keyword filter."""
import re

from .extract import required_years
from .models import Job
from .terms import match_terms


def location_ok(job: Job, config: dict) -> bool:
    """Rejects only when every listed place is in an excluded country. Remote and unknown pass."""
    excluded = config.get("excluded_locations", [])
    if not job.location or (job.remote and config.get("allow_any_remote", True)):
        return True
    places = [p for p in re.split(r"[|;]", job.location) if p.strip()]
    return not places or any(not match_terms(p, excluded) for p in places)


def passes_listing(job: Job, config: dict) -> bool:
    """First stage on title, level and tags (no extra requests)."""
    if match_terms(f"{job.title} {job.level}", config["negative_keywords"]):
        return False
    if match_terms(job.level, config.get("excluded_levels", [])):
        return False
    if not location_ok(job, config):
        return False
    job.matched = match_terms(" ".join([job.title, job.level, *job.skills]), config["positive_keywords"])
    return bool(job.matched)


def passes_description(job: Job, config: dict) -> tuple[bool, str]:
    """Second stage on the full text, after the detail page was read."""
    hits = match_terms(job.description, config.get("description_negative_keywords", []))
    if hits:
        return False, f"la descrizione contiene '{hits[0]}'"
    if not location_ok(job, config):  # the detail page may have revealed the place
        return False, f"luogo escluso: {job.location}"
    limit = config.get("max_years_experience")
    found = [y for y in (job.years, required_years(job.description)) if y is not None]
    years = max(found, default=None)
    if limit is not None and years is not None and years > limit:
        return False, f"richiede {years}+ anni"
    return True, ""
