"""Military equipment and missiles, read from Wikipedia (CC BY-SA)."""

import re
import time
import urllib.parse

from .facts import TITLES, _get
from .wikitables import read_tables

EQUIPMENT = "List_of_countries_by_level_of_military_equipment"
ICBM = "Intercontinental_ballistic_missile"
CRUISE = "List_of_cruise_missiles"
MAP_NAMES = {
    **{title: name for name, title in TITLES.items()},
    "Democratic People's Republic of Korea": "North Korea",
    "Republic of Korea": "South Korea",
    "Republic of China (Taiwan)": "Taiwan",
}

# id, title, heading of the column, for the two "top countries" tables
TOP_TABLES = [
    ("fighter-jets", "Fighter jets", "Fighters"),
    ("launch-cells", "Missile launch tubes on warships", "Navy VLS Cells"),
]

# id, title, column on the equipment page
COUNTS = [
    ("warheads", "Nuclear warheads", "^Nuclear weapons"),
    ("carriers", "Aircraft carriers", "^Aircraft carriers"),
    ("combat-aircraft", "Combat aircraft", "^Combat aircraft"),
    ("helicopters", "Attack helicopters", "^Attack helicopters"),
    ("tanks", "Main battle tanks", "^Main battle tanks"),
    ("destroyers", "Destroyers", "^Destroyers"),
    ("frigates", "Frigates", "^Frigates"),
    ("nuclear-subs", "Nuclear submarines", "^Nuclear submarines"),
    ("other-subs", "Other submarines", "^Non-nuclear submarines"),
    ("satellites", "Military satellites", "^Military satellites"),
]
# The long-range table also lists missiles that are retired or not yet in use.
NOT_IN_USE = re.compile(
    r"Minuteman (II|I)$|Minuteman I\b(?!II)|Peacekeeper|Titan|Atlas|Midgetman|Hiroc|"
    r"^RT-2$|RT-23|RT-21|RT-20|R-9 |R-16|R-26$|R-7 |UR-100$|UR-200|MR-UR|Hwasong-13|"
    r"Hwasong-20|Sentinel|Jericho IV|Agni-VI|Y\u0131ld\u0131r\u0131mhan|Trident I \(|"
    r"RSM-40|RSM-50|RSM-52|R-29RM \"|M45|K-6|Pukguksong"
)
NOTE = (
    "Figures are estimates gathered on Wikipedia from different sources and years, "
    "so treat small gaps with caution. Countries with none, or no figure, are left out."
)


def _number(text: str) -> float:
    """The first number in a cell, or 0."""
    found = re.match(r"\D{0,3}?(\d[\d,]*(?:\.\d+)?)", text.strip())
    return float(found[1].replace(",", "")) if found else 0.0


def _ranking(id_, title, unit, page, rows, method) -> dict:
    return {
        "id": id_, "category": "Defence", "title": title, "unit": unit,
        "source": "Wikipedia", "method": method, "ours": False, "rows": rows,
        "url": "https://en.wikipedia.org/wiki/" + urllib.parse.quote(page),
    }


def _top(rows: list[dict]) -> list[dict]:
    return sorted(rows, key=lambda r: (-r["value"], r["name"]))


def counts(tables: list[dict]) -> list[dict]:
    """One ranking for each kind of equipment."""
    table = next(t for t in tables if "Main battle tanks" in t["columns"])
    rankings = []
    for id_, title, pattern in COUNTS:
        column = next(i for i, c in enumerate(table["columns"]) if re.search(pattern, c))
        rows = []
        for cells in table["rows"]:
            name = cells[0].strip(" *")
            if name == "Total":
                continue
            text = cells[column].strip()
            value = _number(text)
            if value:
                extra = {"detail": text} if "(" in text else {}
                rows.append({"name": MAP_NAMES.get(name, name), "value": int(value), **extra})
        rankings.append(_ranking(id_, title, "count", EQUIPMENT, _top(rows), NOTE))
    return rankings


def tops(tables: list[dict]) -> list[dict]:
    """Rankings from the short tables that list only the biggest forces."""
    rankings = []
    for id_, title, heading in TOP_TABLES:
        table = next(t for t in tables if heading in t["columns"])
        name, column = table["columns"].index("Country"), table["columns"].index(heading)
        rows = []
        for cells in table["rows"]:
            country = cells[name].split(" (")[0].replace("People's Republic of China", "China")
            value = _number(cells[column])
            if value:
                rows.append({"name": MAP_NAMES.get(country, country), "value": int(value)})
        rankings.append(_ranking(id_, title, "count", EQUIPMENT, _top(rows),
                                 f"Only the top {len(rows)} countries are listed. " + NOTE))
    return rankings


def long_range(tables: list[dict]) -> list[dict]:
    rows = []
    for table in tables:
        if "Specific ICBMs" not in table["headings"]:
            continue
        sea = "Submarine" in table["headings"]
        for name, _, longest, country in (cells[:4] for cells in table["rows"]):
            value = _number(longest)
            if value and not NOT_IN_USE.search(name):
                country = country.replace("Soviet Union", "").strip()
                country = country.replace("States United", "States / United")
                if country:
                    kind = "from submarines" if sea else "from land"
                    rows.append({"name": name, "value": int(value), "detail": f"{country} · {kind}"})
    return _top(rows)


def cruise(tables: list[dict]) -> tuple[list[dict], list[dict]]:
    """(longest range, fastest) among cruise missiles marked as in service."""
    ranges, speeds = [], []
    for table in tables:
        columns = table["columns"]
        if "Status" not in columns:
            continue
        col = {name: columns.index(name) for name in ("Missile", "Country", "Max. range", "Status")}
        speed = next(i for i, c in enumerate(columns) if "Speed" in c)
        for cells in table["rows"]:
            if cells[col["Status"]] != "In service":
                continue
            row = {"name": cells[col["Missile"]], "detail": cells[col["Country"]]}
            distance = _number(cells[col["Max. range"]])
            if distance:
                ranges.append({**row, "value": int(distance)})
            mach = _number(cells[speed])
            if 0 < mach < 30:
                speeds.append({**row, "value": mach})
    return _top(ranges)[:25], _top(speeds)[:15]


def _page(title: str) -> list[dict]:
    url = (
        "https://en.wikipedia.org/w/api.php?action=parse&prop=text&format=json"
        "&formatversion=2&redirects=1&page=" + urllib.parse.quote(title)
    )
    answer = _get(url)
    time.sleep(5)
    return read_tables(answer["parse"]["text"])


def build(fetch=_page) -> list[dict]:
    ranges, speeds = cruise(fetch(CRUISE))
    equipment = fetch(EQUIPMENT)
    return [
        *counts(equipment),
        *tops(equipment),
        _ranking("ballistic-range", "Longest-range ballistic missiles", "km", ICBM,
                 long_range(fetch(ICBM)),
                 "Intercontinental missiles only. Ranges are estimates or official claims."),
        _ranking("cruise-range", "Longest-range cruise missiles", "km", CRUISE, ranges,
                 "Cruise missiles listed as in service. Ranges are often claims."),
        _ranking("cruise-speed", "Fastest cruise missiles", "mach", CRUISE, speeds,
                 "Cruise missiles listed as in service, with a stated speed. Mach 1 is the "
                 "speed of sound. Some well-known fast missiles are missing from the source."),
    ]
