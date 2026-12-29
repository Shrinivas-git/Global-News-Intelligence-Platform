"""Ten years of a few World Bank figures (CC BY 4.0), for the charts."""

import time
from datetime import datetime, timezone

from .facts import _get

YEARS = 10
# id, title, World Bank code, unit
SERIES = [
    ("population", "Population", "SP.POP.TOTL", "number"),
    ("gdp", "Size of the economy", "NY.GDP.MKTP.CD", "money"),
    ("income", "Income per person", "NY.GDP.PCAP.CD", "money"),
    ("life", "Life expectancy", "SP.DYN.LE00.IN", "years"),
    ("internet", "People online", "IT.NET.USER.ZS", "percent"),
]


def parse(rows: list[dict], names: dict[str, str]) -> dict[str, list]:
    """map name: [[year, value], ...], oldest first. names is code: map name."""
    found: dict[str, list] = {}
    for row in rows:
        name = names.get(row["countryiso3code"])
        if name and row["value"] is not None:
            found.setdefault(name, []).append([int(row["date"]), round(row["value"], 2)])
    return {name: sorted(points) for name, points in found.items()}


def build(names: dict[str, str]) -> dict[str, dict]:
    this_year = datetime.now(timezone.utc).year
    history = {}
    for id_, _, code, _ in SERIES:
        url = (
            f"https://api.worldbank.org/v2/country/all/indicator/{code}?format=json"
            f"&per_page=20000&date={this_year - YEARS}:{this_year}"
        )
        history[id_] = parse(_get(url)[1], names)
        time.sleep(1)
    return history
