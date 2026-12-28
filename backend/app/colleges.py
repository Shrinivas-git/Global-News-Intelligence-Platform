"""India's best colleges: the government's NIRF top tens, as listed on Wikipedia."""

import re
import urllib.parse

from .arsenal import _page

PAGE = "National_Institutional_Ranking_Framework"
# id, title, heading on the page
LISTS = [
    ("india-overall", "India: best institutes overall", "Overall"),
    ("india-engineering", "India: best engineering colleges", "Engineering"),
    ("india-medical", "India: best medical colleges", "Medical"),
    ("india-universities", "India: best universities", "Universities"),
    ("india-colleges", "India: best degree colleges", "Colleges"),
    ("india-management", "India: best management schools", "Management"),
]


def rankings(tables: list[dict]) -> list[dict]:
    """A list is left out if the page has no scored table for it."""
    found = []
    for id_, title, heading in LISTS:
        for table in tables:
            latest = re.match(rf"Latest ranking \((\d{{4}})\) > {heading} \(", table["headings"])
            columns = table["columns"]
            if not latest or "NIRF Score" not in columns:
                continue
            name, city, score = (columns.index(c) for c in ("Name", "City", "NIRF Score"))
            found.append({
                "id": id_, "category": "Health & education", "title": title, "unit": "score",
                "source": "Wikipedia", "ours": False,
                "url": "https://en.wikipedia.org/wiki/" + urllib.parse.quote(PAGE),
                "method": f"NIRF {latest[1]}, the Government of India's own ranking. "
                          "The number is the NIRF score out of 100.",
                "rows": [
                    {"name": cells[name], "value": float(cells[score]), "detail": cells[city]}
                    for cells in table["rows"]
                    if re.fullmatch(r"\d+(\.\d+)?", cells[score])
                ],
            })
            break
    return found


def build(fetch=_page) -> list[dict]:
    return rankings(fetch(PAGE))
