"""The world's biggest and most crowded cities, read from Wikipedia (CC BY-SA)."""

import urllib.parse

from .arsenal import _number, _page

LARGEST = "List_of_largest_cities"
DENSEST = "List_of_cities_proper_by_population_density"
# id, title, page, column with the number, what to say about it
LISTS = [
    ("cities", "Biggest cities", LARGEST, "UN 2025 Population",
     "United Nations 2025 estimates of the people living in each city, as listed on Wikipedia."),
    ("dense-cities", "Most crowded cities (people per km²)", DENSEST, "Density /km",
     "Counted inside city limits, which countries draw differently. Figures are from different years."),
]


def ranking(id_, title, page, column, method, tables: list[dict]) -> dict:
    table = next(t for t in tables if column in t["columns"])
    city, country, value = (table["columns"].index(c) for c in ("City", "Country", column))
    rows = [
        {"name": cells[city], "value": int(_number(cells[value])), "detail": cells[country]}
        for cells in table["rows"]
        if _number(cells[value])
    ]
    rows.sort(key=lambda r: (-r["value"], r["name"]))
    return {
        "id": id_, "category": "Population", "title": title, "unit": "number",
        "source": "Wikipedia", "method": method, "ours": False, "rows": rows,
        "url": "https://en.wikipedia.org/wiki/" + urllib.parse.quote(page),
    }


def build(fetch=_page) -> list[dict]:
    return [ranking(*entry, fetch(entry[2])) for entry in LISTS]
