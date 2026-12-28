from fastapi.testclient import TestClient

from app import main, sports
from app.wikitables import read_tables


def _page(heading, rows):
    return f'<h2>{heading}</h2><table class="wikitable">{rows}</table>'


def _row(*cells, tag="td"):
    return "<tr>" + "".join(f"<{tag}>{cell}</{tag}>" for cell in cells) + "</tr>"


def test_table_reader_keeps_columns_lined_up():
    html = _page(
        "Records",
        _row("Player", "Runs", tag="th")
        + '<tr><td rowspan="2">A<sup>[1]</sup></td><td>5</td></tr>'
        + _row("4"),
    )
    table = read_tables(html)[0]
    assert table["headings"] == "Records"
    assert table["rows"] == [["A", "5"], ["A", "4"]]


def test_a_year_split_over_two_rows_counts_once():
    a = lambda name: f'<a href="#">{name}</a>'
    html = _page(
        "Men's singles",
        _row("Year", "Gold", "Silver", "Bronze", tag="th")
        + f'<tr><td rowspan="2">2001</td><td rowspan="2">{a("Lin")}</td>'
        + f'<td rowspan="2">{a("Lee")}</td><td>{a("Ann")}</td></tr>'
        + f'<tr><td>{a("Bo")}</td></tr>',
    )
    spec = {"heading": "singles$", "kind": "winners"}
    assert sports.extract(read_tables(html), spec) == [
        {"name": "Lin", "value": "1", "detail": "0 silver · 0 bronze", "place": 1}
    ]


def test_weeks_are_totalled_per_player_and_sorted():
    html = _page(
        "ATP No. 1",
        _row("Player", "Total", tag="th")
        + _row("A (USA)", "5")
        + _row("B", "40")
        + _row("A (2)", "90"),
    )
    spec = sports._list("T", "M", "Weeks", "p", "ATP", "^Player", "^Total", (), "weeks")
    assert [(r["name"], r["value"]) for r in sports.extract(read_tables(html), spec)] == [
        ("A", "90 weeks"),
        ("B", "40 weeks"),
    ]


def test_a_page_that_cannot_be_read_keeps_the_old_list():
    def broken(title):
        raise OSError("offline")

    assert len(sports.build(broken)["lists"]) == len(sports.load()["lists"])


def test_every_sport_has_lists_that_open():
    client = TestClient(main.app)
    listed = client.get("/api/rankings").json()["rankings"]
    names = {r.get("sport") for r in listed if r["category"] == "Sports"}
    assert {"Cricket", "Football", "Tennis", "Badminton", "Table tennis", "Basketball",
            "Baseball", "Volleyball", "American football", "Australian football",
            "Olympics", "Countries"} <= names
    ids = [r["id"] for r in listed]
    assert len(ids) == len(set(ids))
    for item in listed:
        assert client.get(f"/api/rankings/{item['id']}").json()["rows"]


def test_icc_rankings_are_credited_and_dated():
    rows = _row("Rank", "Name", "Rating", tag="th")
    rows += "".join(_row(n, f"P{n}", 900 - n) for n in (1, 2, 3))
    rows += '<tr><td colspan="3">Reference: ICC Rankings, 22 December 2026</td></tr>'
    html = _page("Top 10 Test batsmen", rows)
    data = sports.build(lambda title: read_tables(html))
    entry = next(r for r in data["lists"] if r["id"] == "cricket-test-icc-ranking-batters")
    assert entry["source"] == "ICC"
    assert entry["as_of"] == "22 December 2026"
    assert [r["name"] for r in entry["rows"]] == ["P1", "P2", "P3"]
