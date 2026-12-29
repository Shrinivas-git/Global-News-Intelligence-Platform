"""Country rankings: official figures, plus some that are Orbivect's own view.

Figures come from the World Bank (CC BY 4.0) and results from Wikipedia
(CC BY-SA). Military spending is left out: its owner, SIPRI, does not allow
free business use. They are saved in a file and fetched again each month.
To rebuild the bundled copy by hand:
    python -m app.rankings
"""

import json
import logging
import os
import re
import time
import urllib.parse
from datetime import datetime, timezone
from pathlib import Path

from . import arsenal, cities, colleges, hdi, trends
from .facts import _find_countries, _get, _query, save

logger = logging.getLogger(__name__)

BUNDLED = Path(__file__).with_name("rankings.json")
CUISINE = Path(__file__).with_name("cuisine.json")
DEFENCE = Path(__file__).with_name("defence.json")
# Points out of 100, in the order of the columns in defence.json.
WEIGHTS = {"Air": 15, "Missiles": 15, "Navy": 8, "Air defence": 10, "Drones": 7,
           "Combat": 20, "Troops": 5}
NUCLEAR_WEIGHT = 20
MAX_AGE_DAYS = 30
OLDEST_YEARS = 8  # older figures say little about today
WORLD_BANK = "https://api.worldbank.org/v2"

# id, category, title, World Bank code, unit, lowest first
FIGURES = [
    ("gdp", "Economy", "Biggest economies (in US dollars)", "NY.GDP.MKTP.CD", "money", False),
    ("gdp-ppp", "Economy", "Biggest economies (by buying power)", "NY.GDP.MKTP.PP.CD", "money", False),
    ("income", "Economy", "Highest income per person", "NY.GDP.PCAP.CD", "money", False),
    ("growth", "Economy", "Fastest growing economies", "NY.GDP.MKTP.KD.ZG", "percent", False),
    ("inflation", "Economy", "Highest inflation", "FP.CPI.TOTL.ZG", "percent", False),
    ("jobs", "Economy", "Lowest unemployment", "SL.UEM.TOTL.ZS", "percent", True),
    ("income-ppp", "Economy", "Highest income per person (by buying power)", "NY.GDP.PCAP.PP.CD", "money", False),
    ("exports", "Economy", "Biggest exporters", "NE.EXP.GNFS.CD", "money", False),
    ("imports", "Economy", "Biggest importers", "NE.IMP.GNFS.CD", "money", False),
    ("reserves", "Economy", "Biggest reserves (with gold)", "FI.RES.TOTL.CD", "money", False),
    ("fdi", "Economy", "Most foreign investment received", "BX.KLT.DINV.CD.WD", "money", False),
    ("remittances", "Economy", "Most money sent home from abroad", "BX.TRF.PWKR.CD.DT", "money", False),
    ("manufacturing", "Economy", "Biggest manufacturing", "NV.IND.MANF.CD", "money", False),
    ("stocks", "Economy", "Biggest stock markets", "CM.MKT.LCAP.CD", "money", False),
    ("debt", "Economy", "Most external debt", "DT.DOD.DECT.CD", "money", False),
    ("poverty", "Economy", "Least extreme poverty", "SI.POV.DDAY", "percent", True),
    ("inequality", "Economy", "Lowest inequality (Gini)", "SI.POV.GINI", "number", True),
    ("population", "Population", "Most people", "SP.POP.TOTL", "number", False),
    ("population-growth", "Population", "Fastest growing population", "SP.POP.GROW", "percent", False),
    ("life", "Population", "Longest life expectancy", "SP.DYN.LE00.IN", "years", False),
    ("density", "Population", "Most crowded (people per km²)", "EN.POP.DNST", "number", False),
    ("urban", "Population", "Most people in cities (share)", "SP.URB.TOTL.IN.ZS", "percent", False),
    ("young", "Population", "Youngest (share under 15)", "SP.POP.0014.TO.ZS", "percent", False),
    ("old", "Population", "Oldest (share 65 and over)", "SP.POP.65UP.TO.ZS", "percent", False),
    ("births", "Population", "Highest birth rate (per 1,000 people)", "SP.DYN.CBRT.IN", "number", False),
    ("migrants", "Population", "Most migrants living there", "SM.POP.TOTL", "number", False),
    ("soldiers", "Defence", "Most soldiers", "MS.MIL.TOTL.P1", "number", False),
    ("farmland", "Agriculture & food", "Most farm land", "AG.LND.AGRI.K2", "km2", False),
    ("cereal", "Agriculture & food", "Biggest grain harvest", "AG.PRD.CREL.MT", "tonnes", False),
    ("hunger", "Agriculture & food", "Most hunger (share undernourished)", "SN.ITK.DEFC.ZS", "percent", False),
    ("health", "Health & education", "Most spent on health (share of GDP)", "SH.XPD.CHEX.GD.ZS", "percent", False),
    ("literacy", "Health & education", "Highest adult literacy", "SE.ADT.LITR.ZS", "percent", False),
    ("doctors", "Health & education", "Most doctors per 1,000 people", "SH.MED.PHYS.ZS", "number", False),
    ("nurses", "Health & education", "Most nurses and midwives per 1,000 people", "SH.MED.NUMW.P3", "number", False),
    ("beds", "Health & education", "Most hospital beds per 1,000 people", "SH.MED.BEDS.ZS", "number", False),
    ("college", "Health & education", "Highest college enrolment", "SE.TER.ENRR", "percent", False),
    ("researchers", "Health & education", "Most researchers per million people", "SP.POP.SCIE.RD.P6", "number", False),
    ("research-spend", "Health & education", "Most spent on research (share of GDP)", "GB.XPD.RSDV.GD.ZS", "percent", False),
    ("internet", "Technology", "Most people online", "IT.NET.USER.ZS", "percent", False),
    ("forest", "Environment", "Most forest cover", "AG.LND.FRST.ZS", "percent", False),
    ("co2", "Environment", "Most CO2 per person", "EN.GHG.CO2.PC.CE.AR5", "co2", False),
]

# id, title, the per-1,000 list it is worked out from
TOTALS = [
    ("doctors-total", "Most doctors (estimated total)", "doctors"),
    ("nurses-total", "Most nurses and midwives (estimated total)", "nurses"),
    ("beds-total", "Most hospital beds (estimated total)", "beds"),
]
# College enrolment can pass 100% because older and foreign students are counted.
NOTES = {
    "stocks": "Value of listed companies. Countries without a figure are left out.",
    "debt": "Mostly developing countries report this, so many rich countries are missing.",
    "poverty": "Share living on less than $3 a day (2021 prices). Countries measure this "
               "differently and in different years.",
    "inequality": "0 means everyone is equal. Some countries measure income and others "
                  "spending, in different years, so compare with care.",
    "college": "Students of any age as a share of the college-age group, so it can pass 100%.",
}

# Team codes used on the Wikipedia result pages.
TEAMS = {
    "ARG": "Argentina", "AUS": "Australia", "BRA": "Brazil", "CRO": "Croatia",
    "CZE": "Czechia", "TCH": "Czechoslovakia", "ENG": "England", "ESP": "Spain",
    "FRA": "France", "FRG": "Germany", "West Germany": "Germany", "GER": "Germany",
    "HUN": "Hungary", "IND": "India", "ITA": "Italy", "NED": "Netherlands",
    "NZ": "New Zealand", "NZL": "New Zealand", "PAK": "Pakistan", "SA": "South Africa",
    "SL": "Sri Lanka", "SRI": "Sri Lanka", "SWE": "Sweden", "URU": "Uruguay",
    "WIN": "West Indies",
}
FINAL_PAGES = {
    "football": ["List_of_FIFA_World_Cup_finals"],
    "cricket": ["List_of_Cricket_World_Cup_finals", "Men's_T20_World_Cup"],
}


def _wikitext(title: str) -> str:
    url = "https://en.wikipedia.org/w/index.php?action=raw&title="
    text = _get(url + urllib.parse.quote(title), lambda r: r.read().decode())
    time.sleep(5)
    return text


def parse_finals(wikitext: str) -> list[tuple[int, str, str]]:
    """(year, winner, runner-up) for each final in the table."""
    finals = []
    for row in re.split(r"\n\|-", wikitext):
        year = re.search(
            r'^!\s*scope="?row"?[^\n]*\[\[(\d{4})[^\]\n]*\|\1\]\]', row, re.M
        )
        if not year:
            continue
        teams = re.findall(r"\{\{(?:fb|fb-rt|cr)\|([^|}]+)", row, re.I)
        if len(teams) >= 2:
            winner, second = (TEAMS.get(t.strip(), t.strip()) for t in teams[:2])
            finals.append((int(year.group(1)), winner, second))
    return finals


def parse_medals(wikitext: str) -> dict[str, tuple[int, int, int]]:
    """Olympic code: (gold, silver, bronze), Summer and Winter together."""
    medals = {}
    for row in re.split(r"\n\|-", wikitext):
        code = re.search(r"\{\{flag ?IOC\|([A-Z]{3})", row)
        if not code:
            continue
        for line in reversed(row.strip().split("\n")):
            cells = [c.strip(" '|").replace(",", "") for c in line.lstrip("|").split("||")]
            if len(cells) == 5 and all(c.strip("'").isdigit() for c in cells):
                medals[code.group(1)] = tuple(int(c.strip("'")) for c in cells[1:4])
                break
    return medals


def cup_points(finals: list[tuple[int, str, str]], now: int) -> dict[str, float]:
    """3 for winning, 1 for second. A result counts half as much after 24 years."""
    points: dict[str, float] = {}
    for year, winner, second in finals:
        weight = 0.5 ** ((now - year) / 24)
        points[winner] = points.get(winner, 0) + 3 * weight
        points[second] = points.get(second, 0) + weight
    return points


def scaled(points: dict[str, float]) -> dict[str, float]:
    """So that the best gets 100."""
    top = max(points.values(), default=0)
    return {name: 100 * value / top for name, value in points.items()} if top else {}


def _table(values: dict, years: dict | None = None, lowest: bool = False) -> list[dict]:
    order = sorted(values, key=lambda n: (values[n] if lowest else -values[n], n))
    return [
        {
            "name": name,
            "value": round(values[name], 2),
            **({"year": years[name]} if years else {}),
        }
        for name in order
    ]


def _ranking(id_, category, title, unit, source, rows, method="", ours=False) -> dict:
    return {
        "id": id_, "category": category, "title": title, "unit": unit,
        "source": source, "method": method, "ours": ours, "rows": rows,
    }


def _indicator(code: str, names: dict[str, str]) -> tuple[dict, dict]:
    url = f"{WORLD_BANK}/country/all/indicator/{code}?format=json&mrnev=1&per_page=400"
    oldest = datetime.now(timezone.utc).year - OLDEST_YEARS
    values, years = {}, {}
    for row in _get(url)[1]:
        name = names.get(row["countryiso3code"])  # groups of countries have no match
        if name and row["value"] is not None and int(row["date"][:4]) >= oldest:
            values[name], years[name] = row["value"], row["date"][:4]
    time.sleep(1)
    return values, years


def _codes(countries: dict, prop: str) -> dict[str, str]:
    """code: map name, for a Wikidata code such as ISO or Olympic."""
    ids = {item: name for name, (item, _) in countries.items()}
    rows = _query(
        f"SELECT ?item ?code WHERE {{ VALUES ?item {{ {' '.join('wd:' + i for i in ids)} }} "
        f"?item wdt:{prop} ?code }}"
    )
    return {r["code"]: ids[r["item"].rsplit("/", 1)[1]] for r in rows}


def totals(data: dict, years: dict) -> list[dict]:
    """About how many there are: the rate per 1,000 times the population."""
    rankings = []
    for id_, title, rate in TOTALS:
        people = data["population"]
        values = {n: round(v * people[n] / 1000, -2) for n, v in data[rate].items() if n in people}
        rankings.append(_ranking(
            id_, "Health & education", title, "number", "World Bank",
            _table(values, years[rate]),
            "Our estimate: the World Bank rate per 1,000 people times the latest population. "
            "The year shown is the year of the rate.",
        ))
    return rankings


def build() -> dict:
    countries = _find_countries()
    names = _codes(countries, "P298")  # three-letter country code
    rankings = []
    data, dates = {}, {}
    for id_, category, title, code, unit, lowest in FIGURES:
        values, years = _indicator(code, names)
        data[id_], dates[id_] = values, years
        rankings.append(
            _ranking(id_, category, title, unit, "World Bank", _table(values, years, lowest),
                     NOTES.get(id_, ""))
        )
    rankings += totals(data, dates)

    # Sports.
    now = datetime.now(timezone.utc).year
    olympic_names = _codes(countries, "P984")
    medals = parse_medals(_wikitext("All-time_Olympic_Games_medal_table"))
    olympic = {
        olympic_names[code]: 3 * g + 2 * s + b
        for code, (g, s, b) in medals.items()
        if code in olympic_names
    }
    cups = {
        sport: cup_points([f for page in pages for f in parse_finals(_wikitext(page))], now)
        for sport, pages in FINAL_PAGES.items()
    }
    how = "3 points for winning a men's {} final and 1 for losing it. A result counts half as much after 24 years."
    rankings += [
        _ranking("olympics", "Sports", "Olympic medal points", "points", "Wikipedia",
                 _table(olympic), "3 points for gold, 2 for silver, 1 for bronze, "
                 "over all Summer and Winter Games. Countries that no longer exist are left out.", ours=True),
        _ranking("football", "Sports", "Football", "score", "Wikipedia",
                 _table(scaled(cups["football"])), how.format("FIFA World Cup"), ours=True),
        _ranking("cricket", "Sports", "Cricket", "score", "Wikipedia",
                 _table(scaled(cups["cricket"])), how.format("one-day or T20 World Cup"), ours=True),
    ]
    # Overall: the average of the three. England's cups count for the United Kingdom.
    total: dict[str, float] = {}
    for points in (olympic, cups["football"], cups["cricket"]):
        for name, value in scaled(points).items():
            name = "United Kingdom" if name == "England" else name
            total[name] = total.get(name, 0) + value / 3
    rankings.append(
        _ranking("sports", "Sports", "Overall sports", "score", "Wikipedia", _table(total),
                 "The average of our Olympic, football and cricket scores, each out of 100. "
                 "England's results count for the United Kingdom.", ours=True)
    )
    rankings += arsenal.build()
    rankings += colleges.build()
    rankings += cities.build()
    rankings.append(hdi.build(names))
    return {
        "updated": datetime.now(timezone.utc).date().isoformat(),
        "rankings": rankings,
        "history": trends.build(names),
    }


def defence() -> dict:
    """Our own score from hand-made ratings. Having nuclear weapons is worth
    half the nuclear points, and more warheads add the rest."""
    countries = json.loads(DEFENCE.read_text("utf-8"))["countries"]
    most = max(row[-1] for row in countries.values())
    scores, details = {}, {}
    for name, (*ratings, warheads) in countries.items():
        nuclear = 5 + 5 * (warheads / most) ** 0.5 if warheads else 0
        scores[name] = (
            sum(w * r for w, r in zip(WEIGHTS.values(), ratings))
            + NUCLEAR_WEIGHT * nuclear
        ) / 10
        details[name] = " · ".join(
            [f"{label} {r}" for label, r in zip(WEIGHTS, ratings) if label != "Troops"]
            + ([f"☢ {warheads:,} warheads"] if warheads else [])
        )
    rows = [{**row, "detail": details[row["name"]]} for row in _table(scores)]
    return _ranking(
        "defence-score", "Defence", "Defence strength", "score", "", rows,
        "Out of 100: combat experience 20, nuclear weapons 20, fighter jets 15, "
        "missiles 15, air defence 10, navy 8, drones 7, troops 5. Each is our own "
        "rating out of 10, not a count. Warhead numbers are SIPRI 2025 estimates. "
        f"Only these {len(rows)} countries are rated.",
        ours=True,
    )


def cuisine() -> dict:
    """The one list written by hand, kept in cuisine.json."""
    listed = json.loads(CUISINE.read_text("utf-8"))["list"]
    return _ranking(
        "cuisine", "Food", "Best cuisine", "text", "",
        [{"name": name, "value": dishes} for name, dishes in listed],
        "Chosen by hand, thinking about variety, popularity around the world and "
        "food heritage. It is opinion, not measurement.",
        ours=True,
    )


def _saved_path() -> Path:
    return Path(os.environ.get("DB_PATH") or "subscribers.db").parent / "rankings.json"


_loaded: tuple[Path, float, dict] | None = None


def load() -> dict:
    """The newest copy: the server's own, or the one that came with the code."""
    global _loaded
    path = _saved_path() if _saved_path().exists() else BUNDLED
    try:
        changed = path.stat().st_mtime
        if _loaded is None or _loaded[:2] != (path, changed):
            _loaded = (path, changed, json.loads(path.read_text("utf-8")))
        return _loaded[2]
    except (OSError, ValueError):
        return {"updated": "", "rankings": []}


def everything() -> list[dict]:
    return [*load()["rankings"], defence(), cuisine()]


def _sizes(data: dict) -> dict[str, int]:
    return {r["id"]: len(r["rows"]) for r in data["rankings"]}


def refresh_if_old() -> bool:
    old = load()
    today = datetime.now(timezone.utc).date()
    if old["updated"] and (today - datetime.fromisoformat(old["updated"]).date()).days < MAX_AGE_DAYS:
        return False
    data = build()
    # A half-empty answer must not replace a good file.
    new = _sizes(data)
    if any(new.get(id_, 0) < size * 0.8 for id_, size in _sizes(old).items()):
        logger.warning("Rankings came back incomplete; keeping the old ones")
        return False
    save(data, _saved_path())
    return True


if __name__ == "__main__":
    save(build(), BUNDLED)
