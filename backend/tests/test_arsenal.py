from app import arsenal


def table(headings, columns, rows):
    return {"headings": headings, "columns": columns, "rows": rows, "links": []}


def test_counts_uses_map_names_and_skips_totals_and_blanks():
    columns = ["Countries"] + [pattern.lstrip("^") for _, _, pattern in arsenal.COUNTS]
    rows = [
        ["Republic of Korea", *["2,100"] * 10],
        ["Russia", *["1 (inactive)"] * 10],
        ["Nepal", *[""] * 10],
        ["Total", *["9,999"] * 10],
    ]
    tanks = next(r for r in arsenal.counts([table("List", columns, rows)]) if r["id"] == "tanks")
    assert [(x["name"], x["value"]) for x in tanks["rows"]] == [("South Korea", 2100), ("Russia", 1)]
    assert tanks["rows"][1]["detail"] == "1 (inactive)"


def test_long_range_leaves_out_missiles_not_in_use():
    columns = ["Type", "Minimum range (km)", "Maximum range (km)", "Country"]
    rows = [["DF-41", "12,000", "15,000", "China"], ["R-36 (SS-18)", "", "16,000", "Soviet Union Russia"],
            ["LGM-118 Peacekeeper", "", "14,000", "United States"]]
    found = arsenal.long_range([table("Specific ICBMs > Land-based ICBMs", columns, rows)])
    assert [(x["name"], x["detail"]) for x in found] == [
        ("R-36 (SS-18)", "Russia · from land"), ("DF-41", "China · from land")]


def test_cruise_keeps_only_missiles_in_service():
    columns = ["Missile", "Type", "Country", "Max. range", "Max. Speed (Mach)", "Status"]
    rows = [["BrahMos", "", "India / Russia", "800 km", "3.0+", "In service"],
            ["Zircon X", "", "Russia", "1,000 km", "9", "Under development"]]
    ranges, speeds = arsenal.cruise([table("", columns, rows)])
    assert [x["value"] for x in ranges] == [800]
    assert [(x["name"], x["value"]) for x in speeds] == [("BrahMos", 3.0)]
