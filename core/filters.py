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


def listing_rejection(job: Job, config: dict) -> str:
    """Sure rejections from the listing alone. Also fills job.matched (title, level, tags)."""
    hits = match_terms(f"{job.title} {job.level}", config["negative_keywords"])
    if hits:
        return f"parola esclusa '{hits[0]}'"
    if match_terms(job.level, config.get("excluded_levels", [])):
        return f"livello escluso: {job.level}"
    if not location_ok(job, config):
        return f"luogo escluso: {job.location}"
    job.matched = match_terms(" ".join([job.title, job.level, *job.skills]), config["positive_keywords"])
    return ""


def description_rejection(job: Job, config: dict) -> str:
    """Sure rejections after the detail page was read."""
    hits = match_terms(job.description, config.get("description_negative_keywords", []))
    if hits:
        return f"la descrizione contiene '{hits[0]}'"
    if not location_ok(job, config):  # the detail page may have revealed the place
        return f"luogo escluso: {job.location}"
    limit = config.get("max_years_experience")
    found = [y for y in (job.years, required_years(job.description)) if y is not None]
    years = max(found, default=None)
    if limit is not None and years is not None and years > limit:
        return f"richiede {years}+ anni"
    return ""


def doubts(job: Job, config: dict) -> list[str]:
    """Reasons to send the job in the hourly summary instead of right away.

    Call only when something matched. If the title did not match, job.matched is filled
    from the description.
    """
    reasons = []
    if not job.matched:
        job.matched = match_terms(job.description, config.get("description_keywords", []))
        reasons.append("keyword solo nella descrizione")
    if match_terms(job.level, config.get("doubtful_levels", [])):
        reasons.append(f"livello {job.level}")
    return reasons
