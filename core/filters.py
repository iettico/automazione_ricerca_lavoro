"""Two-stage keyword filter."""
from .extract import required_years
from .models import Job
from .terms import match_terms


def passes_listing(job: Job, config: dict) -> bool:
    """First stage on title, level and tags (no extra requests)."""
    if match_terms(f"{job.title} {job.level}", config["negative_keywords"]):
        return False
    if match_terms(job.level, config.get("excluded_levels", [])):
        return False
    job.matched = match_terms(" ".join([job.title, job.level, *job.skills]), config["positive_keywords"])
    return bool(job.matched)


def passes_description(job: Job, config: dict) -> tuple[bool, str]:
    """Second stage on the full text, after the detail page was read."""
    hits = match_terms(job.description, config.get("description_negative_keywords", []))
    if hits:
        return False, f"la descrizione contiene '{hits[0]}'"
    limit = config.get("max_years_experience")
    found = [y for y in (job.years, required_years(job.description)) if y is not None]
    years = max(found, default=None)
    if limit is not None and years is not None and years > limit:
        return False, f"richiede {years}+ anni"
    return True, ""
