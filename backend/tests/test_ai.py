from datetime import datetime, timezone

from app import ai


def article(n):
    return {
        "title": f"Headline {n}",
        "summary": "",
        "url": f"https://e.com/{n}",
        "source": "BBC",
        "category": "General",
        "published": datetime.now(timezone.utc).isoformat(),
    }


def test_without_a_key_nothing_changes():
    articles = [article(1)]
    assert ai.sort_topics(articles) == 0
    assert articles[0]["category"] == "General"
    assert ai.summarise("Goa", [article(n) for n in range(3)]) is None


def test_topics_are_applied_and_remembered(monkeypatch):
    calls = []

    def fake(job, prompt, schema):
        calls.append(job)
        return {"items": [{"n": 1, "topic": "Sports"}, {"n": 99, "topic": "Crime"}]}

    monkeypatch.setattr(ai, "_ask", fake)
    first = [article(1)]
    assert ai.sort_topics(first) == 1 and first[0]["category"] == "Sports"
    again = [article(1)]
    assert ai.sort_topics(again) == 0 and again[0]["category"] == "Sports"
    assert calls == ["topics"]


def test_summary_keeps_only_real_sources_and_is_reused(monkeypatch):
    calls = []

    def fake(job, prompt, schema):
        calls.append(job)
        return {"summary": "Things happened.", "used": [2, 2, 50]}

    monkeypatch.setattr(ai, "_ask", fake)
    stories = [article(n) for n in range(3)]
    result = ai.summarise("Goa", stories)
    assert [s["url"] for s in result["sources"]] == ["https://e.com/1"]
    assert ai.summarise("Goa", stories) == result and len(calls) == 1


def test_daily_budget(monkeypatch):
    monkeypatch.setattr(ai, "_used", {})
    monkeypatch.setattr(ai, "MIN_GAP_SECONDS", 0)
    monkeypatch.setitem(ai.DAILY_LIMIT, "brief", 2)
    assert [ai._allowed("brief") for _ in range(3)] == [True, True, False]
