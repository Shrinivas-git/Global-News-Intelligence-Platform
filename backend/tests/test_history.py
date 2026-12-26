from datetime import datetime, timezone

from fastapi.testclient import TestClient

from app import main, store
from app.dedupe import group


def article(title, source, url):
    return {
        "title": title,
        "summary": "x" * 900,
        "url": url,
        "source": source,
        "published": datetime.now(timezone.utc).isoformat(),
    }


A = article("Russia launches missile attack on Kyiv", "BBC", "https://e.com/1")
B = article("Russia launches big missile attack on Kyiv", "DW", "https://e.com/2")
C = article("India wins cricket final", "NPR", "https://e.com/3")


def test_same_story_is_grouped():
    stories = group([A, B, C])
    assert len(stories) == 2
    assert stories[0]["also"] == [{"source": "DW", "url": "https://e.com/2"}]


def test_history_survives_and_is_shortened():
    store.with_history([A])
    stored = store.with_history([C])
    assert [a["url"] for a in stored] == [C["url"], A["url"]]
    assert len(stored[1]["summary"]) == 400


def test_brief_and_stats(monkeypatch):
    live = [A, B, C]
    monkeypatch.setattr(main, "get_articles", lambda: live)
    client = TestClient(main.app)
    assert client.get("/api/brief?country=Ukraine").json()["total"] == 1
    assert client.get("/api/stats").json()["days"][-1]["count"] == 2
