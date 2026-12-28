from datetime import datetime, timezone

from fastapi.testclient import TestClient

from app import main
from app.disasters import parse_events, parse_quakes
from app.search import filter_articles
from app.trade import is_trade


def article(title, url):
    return {
        "title": title,
        "summary": "",
        "url": url,
        "source": "BBC",
        "published": datetime.now(timezone.utc).isoformat(),
    }


ARTICLES = [
    article("India bans rice exports", "https://e.com/1"),
    article("Oil price rises in India", "https://e.com/2"),
]


def test_trade_tag():
    assert is_trade("US announces new tariffs")
    assert is_trade("Attacks near the Strait of Hormuz")
    assert not is_trade("Team wins the final")
    assert not is_trade("Protest in Port-au-Prince")
    assert not is_trade("News", "He works in trade")  # one passing mention
    assert is_trade("News", "Tariffs hit cargo")


def test_search_matches_word_starts_only():
    assert [a["url"] for a in filter_articles(ARTICLES, q="rice export")] == [
        "https://e.com/1"
    ]
    assert len(filter_articles(ARTICLES, q="(rice")) == 0  # no crash on symbols


def test_trade_filter(monkeypatch):
    monkeypatch.setattr(main, "get_articles", lambda: ARTICLES)
    client = TestClient(main.app)
    body = client.get("/api/news?trade=true").json()
    assert body["total"] == 1 and body["articles"][0]["trade"] is True
    assert client.get("/api/activity?trade=true").json()["counts"] == {"India": 1}


def test_parsers_skip_bad_records():
    quakes = {
        "features": [
            {"properties": {"title": "M 5", "mag": 5, "time": 0, "url": "javascript:x"},
             "geometry": {"coordinates": [10, 20, 5]}},
            {"properties": {}},
        ]
    }
    [quake] = parse_quakes(quakes)
    assert (quake["latitude"], quake["longitude"]) == (20.0, 10.0)
    assert quake["url"].startswith("https://earthquake.usgs.gov")

    events = {
        "events": [
            {"title": "Cyclone", "categories": [{"id": "severeStorms"}],
             "geometry": [{"type": "Point", "coordinates": [1, 2], "date": "2026-01-01"}]},
            {"title": "Broken", "categories": [], "geometry": []},
        ]
    }
    assert [e["kind"] for e in parse_events(events)] == ["storm"]


def test_disaster_endpoint(monkeypatch):
    client = TestClient(main.app)
    monkeypatch.setattr(main, "get_disasters", lambda: [])
    assert client.get("/api/disasters").json() == {"events": []}
    monkeypatch.setattr(main, "get_disasters", lambda: None)
    assert client.get("/api/disasters").status_code == 502
