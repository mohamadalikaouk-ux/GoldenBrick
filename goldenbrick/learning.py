"""Curated list of reputable organisations and free courses where the team (and clients) can study each
material category in more depth.

Honest scope: these are HOMEPAGE-level pointers chosen by the team. The agent has NOT read their content and
does not claim any statement comes from them - sourced statements only come from the knowledge notes and the
material database. Whether a rule applies in Lebanon must be confirmed with the Order of Engineers and Architects.
"""
from __future__ import annotations

_PCA = {"name": "Portland Cement Association", "url": "https://www.cement.org", "kind": "industry body"}
_ACI = {"name": "American Concrete Institute", "url": "https://www.concrete.org", "kind": "standards body"}
_CC = {"name": "The Concrete Centre", "url": "https://www.concretecentre.com", "kind": "industry body"}
_AISC = {"name": "American Institute of Steel Construction", "url": "https://www.aisc.org", "kind": "standards body"}
_SCI = {"name": "Steel Construction Institute", "url": "https://www.steel-sci.com", "kind": "research body"}
_TMS = {"name": "The Masonry Society", "url": "https://masonrysociety.org", "kind": "professional society"}
_BIA = {"name": "Brick Industry Association", "url": "https://www.gobrick.com", "kind": "industry body"}
_NPTEL = {"name": "NPTEL civil engineering courses (also on YouTube)", "url": "https://nptel.ac.in", "kind": "university course"}
_OCW = {"name": "MIT OpenCourseWare - civil engineering", "url": "https://ocw.mit.edu", "kind": "university course"}
_EURO = {"name": "European Commission - Eurocodes (reference only, not Lebanese law)",
         "url": "https://eurocodes.jrc.ec.europa.eu", "kind": "reference"}
_OEA = {"name": "Order of Engineers and Architects (Beirut) - local requirements", "url": "https://www.oea.org.lb",
        "kind": "local regulator"}

BY_CATEGORY: dict[str, list[dict]] = {
    "Concrete": [_PCA, _ACI, _CC],
    "Binders & aggregates": [_PCA, _CC],
    "Steel": [_AISC, _SCI],
    "Masonry": [_TMS, _BIA],
    "Formwork": [_ACI, _NPTEL],
    "Waterproofing": [_NPTEL, _OCW],
    "Finishes": [_NPTEL, _OCW],
    "Facade": [_NPTEL, _OCW],
    "Openings": [_NPTEL, _OCW],
    "Earthworks": [_NPTEL, _OCW],
}
ALWAYS = [_OEA, _EURO]
DISCLAIMER = ("Pointers chosen by the team; the agent has not read these sites. Check every rule against current "
              "Lebanese requirements before using it.")


def study_sources(categories) -> dict:
    per_cat = {cat: BY_CATEGORY[cat] for cat in sorted(set(categories)) if cat in BY_CATEGORY}
    return {"by_category": per_cat, "always": ALWAYS, "disclaimer": DISCLAIMER}
