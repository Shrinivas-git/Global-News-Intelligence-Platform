from fastapi.testclient import TestClient

from app import main, rankings

FINALS = """{|
|-
! scope="row" style="text-align:center" | [[2022 FIFA World Cup|2022]]
| {{fb-rt|ARG}}
| 3-3
| {{fb|FRA}}
|-
! scope="row" | {{fb|ARG}}
| 3
|}"""

MEDALS = """{|
|-
|align=left| <span id="IND">{{flag IOC|IND}}</span>{{ref label|F|F|F}}
| 26|| 10|| 10|| 21|| '''41'''
|38||10||10||21||'''41'''
|}"""


def test_finals_give_winner_and_runner_up():
    assert rankings.parse_finals(FINALS) == [(2022, "Argentina", "France")]


def test_medals_are_the_combined_totals():
    assert rankings.parse_medals(MEDALS) == {"IND": (10, 10, 21)}


def test_older_wins_count_for_less():
    points = rankings.cup_points([(2026, "A", "B"), (2002, "C", "D")], 2026)
    assert points == {"A": 3, "B": 1, "C": 1.5, "D": 0.5}
    assert rankings.scaled(points)["C"] == 50


def test_every_ranking_can_be_opened():
    client = TestClient(main.app)
    listed = client.get("/api/rankings").json()["rankings"]
    assert {"gdp", "defence-score", "cricket", "cuisine"} <= {r["id"] for r in listed}
    for item in listed:
        assert client.get(f"/api/rankings/{item['id']}").json()["rows"]
    assert client.get("/api/rankings/nothing").status_code == 404


def test_defence_rewards_nuclear_weapons_and_experience():
    rows = rankings.defence()["rows"]
    score = {r["name"]: r["value"] for r in rows}
    assert score["India"] > score["South Korea"]
    assert rows[0]["name"] == "United States of America"
    assert all(0 < value <= 100 for value in score.values())


def test_restricted_military_spending_is_not_used():
    assert not any("MS.MIL.XPND" in figure[3] for figure in rankings.FIGURES)


def test_totals_multiply_the_rate_by_population():
    data = {"population": {"A": 2_000_000}, "doctors": {"A": 1.5, "B": 9.0},
            "nurses": {}, "beds": {}}
    years = {"doctors": {"A": "2020", "B": "2020"}, "nurses": {}, "beds": {}}
    doctors = rankings.totals(data, years)[0]
    assert doctors["rows"] == [{"name": "A", "value": 3000, "year": "2020"}]


def test_country_ranks_give_the_place_in_each_list(monkeypatch):
    def made(id_, names, ours=False):
        rows = [{"name": n, "value": 1} for n in names]
        return rankings._ranking(id_, "Economy", id_, "number", "x", rows, ours=ours)

    lists = [made("gdp", ["A", "India"]), made("ours", ["India"], True), made("cities", ["India"])]
    monkeypatch.setattr(rankings, "everything", lambda: lists)
    ranks = TestClient(main.app).get("/api/country-ranks?name=India").json()["ranks"]
    assert [(r["id"], r["place"], r["of"]) for r in ranks] == [("gdp", 2, 2)]
