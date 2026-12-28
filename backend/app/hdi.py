"""Human Development Index, from the UN Development Programme (CC BY 3.0 IGO)."""

import csv

from .facts import _get

# A new report, and a new address, comes out each year.
REPORT = "2026"
DATA = (
    "https://hdr.undp.org/sites/default/files/2026_HDR/"
    "HDR26_Composite_indices_complete_time_series.csv"
)


def ranking(text: str, names: dict[str, str]) -> dict:
    """names is three-letter code: map name."""
    lines = list(csv.DictReader(text.splitlines()))
    year = max(column[4:] for column in lines[0] if column.startswith("hdi_1") or column.startswith("hdi_2"))
    rows = [
        {"name": names[line["iso3"]], "value": float(line[f"hdi_{year}"]), "year": year}
        for line in lines
        if line["iso3"] in names and line[f"hdi_{year}"]
    ]
    rows.sort(key=lambda r: (-r["value"], r["name"]))
    return {
        "id": "hdi", "category": "Economy", "title": "Human Development Index (HDI)",
        "unit": "index", "source": "UNDP", "ours": False, "rows": rows,
        "url": "https://hdr.undp.org/data-center",
        "method": "A score from 0 to 1 for health, schooling and income together. "
                  f"From the UNDP Human Development Report {REPORT}.",
    }


def build(names: dict[str, str]) -> dict:
    return ranking(_get(DATA, lambda r: r.read().decode("cp1252")), names)
