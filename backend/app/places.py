"""Pick a subscriber's stories: the topics they chose, from the place they chose."""

import json
import re
from pathlib import Path

from .india import STATES
from .search import COUNTRY_NAMES, category_of, countries_of

REGIONS: dict[str, list[str]] = json.loads(
    (Path(__file__).parent / "regions.json").read_text(encoding="utf-8")
)
KINDS = ("world", "region", "country", "state", "city")


def is_valid(kind: str, place: str) -> bool:
    if kind == "world":
        return not place
    if kind == "region":
        return place in REGIONS
    if kind == "country":
        return place in COUNTRY_NAMES
    if kind == "state":
        return place in STATES
    # A city is typed by the person, so only plain names are accepted.
    return kind == "city" and bool(re.fullmatch(r"[^\W\d_](?:[^\W\d_]|[ .'-]){1,39}", place))


def describe(kind: str, place: str) -> str:
    return "the whole world" if kind == "world" else place


def _state_of(city: str) -> str | None:
    wanted = city.lower()
    for state, cities in STATES.items():
        if wanted in (name.lower() for name in cities):
            return state
    return None


def _wider(kind: str, place: str) -> tuple[str, str]:
    """The next larger area to use when a place has no news."""
    if kind == "city" and (state := _state_of(place)):
        return "state", state
    if kind == "state":
        return "country", "India"
    if kind == "country":
        for region, countries in REGIONS.items():
            if place in countries:
                return "region", region
    return "world", ""


def _is_about(article: dict, kind: str, place: str) -> bool:
    if kind == "world":
        return True
    if kind == "state":
        return place in article.get("states", [])
    if kind == "city":
        text = f"{article['title']} {article['summary']}"
        return bool(re.search(rf"(?<!\w){re.escape(place)}(?!\w)", text, re.IGNORECASE))
    # Stories from the Indian feeds are about India even if they never say so.
    indian = "states" in article
    if kind == "region":
        inside = set(REGIONS[place])
        return (indian and "India" in inside) or bool(inside & set(countries_of(article)))
    return (indian and place == "India") or place in countries_of(article)


def pick(
    articles: list[dict], topics: list[str], kind: str, place: str
) -> tuple[list[dict], str]:
    """Matching stories, and a note if a wider area had to be used."""
    wanted = [a for a in articles if category_of(a) in topics]
    area = (kind, place)
    while True:
        matches = [a for a in wanted if _is_about(a, *area)]
        if matches or area[0] == "world":
            break
        area = _wider(*area)

    note = ""
    if matches and area != (kind, place):
        note = (
            f"There was no news from {place} on your topics today, "
            f"so these are from {describe(*area)}."
        )
    return matches, note
