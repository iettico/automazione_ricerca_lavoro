"""Registry: the "parser" value in config.json is the module name."""
from importlib import import_module

PARSERS = ("blocked", "workwithindies", "remotegamejobs", "devquest", "gamesindustry", "artstation",
           "gracklehq", "gamejobs", "ingamejob", "greenhouse", "ashby",
           "lever", "smartrecruiters", "gamescareer", "wpjobfeed",
           "pocketgamer", "itchio", "remoteok")


def create(site: dict, http):
    name = site["parser"]
    if name not in PARSERS:
        raise ValueError(f"parser sconosciuto: {name}")
    return import_module(f"scrapers.{name}").Scraper(site, http)
