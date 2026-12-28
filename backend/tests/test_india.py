import json
from datetime import datetime, timezone
from pathlib import Path

from fastapi.testclient import TestClient

from app import main
from app.india import STATES, merge, states_in


def article(title, url):
    return {
        "title": title,
        "summary": "",
        "url": url,
        "source": "The Hindu",
        "published": datetime.now(timezone.utc).isoformat(),
    }


def test_states_are_found_by_name_and_city():
    assert states_in("Heavy rain in Bengaluru and Chennai") == ["Karnataka", "Tamil Nadu"]
    assert states_in("New Delhi responds to the US") == []
    assert states_in("Blast in Punjab, Pakistan") == []
    assert states_in("Farmers protest in Punjab") == ["Punjab"]


def test_feeds_are_merged_by_link():
    first = article("Rain in Kochi", "https://e.com/1")
    [merged] = merge([(None, [first]), ("Karnataka", [first])])
    assert merged["states"] == ["Kerala", "Karnataka"]


def test_india_endpoints(monkeypatch):
    stories = merge([(None, [article("Mumbai port strike", "https://e.com/2")])])
    monkeypatch.setattr(main, "get_india_articles", lambda: stories)
    monkeypatch.setattr(main, "get_articles", lambda: [])
    client = TestClient(main.app)
    assert client.get("/api/india/news?state=Maharashtra").json()["total"] == 1
    assert client.get("/api/india/news?state=Goa").json()["total"] == 0
    assert client.get("/api/india/news?state=Nowhere").status_code == 422
    assert client.get("/api/india/activity").json()["counts"] == {"Maharashtra": 1}


def test_map_and_names_match():
    path = Path(__file__).parents[1] / "app" / "state_names.json"
    assert sorted(STATES) == json.loads(path.read_text(encoding="utf-8"))
