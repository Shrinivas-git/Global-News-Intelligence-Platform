from datetime import datetime, timezone

from app import email_template, mailer, places, subscribers


def article(title, url, states=None):
    a = {
        "title": title,
        "summary": "",
        "url": url,
        "source": "BBC",
        "category": "Economy",
        "published": datetime.now(timezone.utc).isoformat(),
    }
    if states is not None:
        a["states"] = states
    return a


MYSURU = article("Mysuru market opens", "https://e.com/1", ["Karnataka"])
JAPAN = article("Japan economy grows", "https://e.com/2")
ALL = [MYSURU, JAPAN]


def urls(kind, place, topics=("Economy",)):
    matches, note = places.pick(ALL, list(topics), kind, place)
    return [a["url"][-1] for a in matches], note


def test_each_kind_of_place():
    assert urls("world", "") == (["1", "2"], "")
    assert urls("region", "Asia") == (["1", "2"], "")
    assert urls("country", "Japan") == (["2"], "")
    assert urls("country", "India") == (["1"], "")
    assert urls("state", "Karnataka") == (["1"], "")
    assert urls("city", "mysuru") == (["1"], "")


def test_wider_area_is_used_and_explained():
    found, note = urls("city", "Hubballi")  # no story names it
    assert found == ["1"] and "Karnataka" in note
    found, note = urls("state", "Kerala")
    assert found == ["1"] and "India" in note
    assert urls("world", "", ["Sports"]) == ([], "")


def test_only_real_places_are_accepted():
    assert places.is_valid("state", "Goa")
    assert places.is_valid("city", "New Town")
    assert not places.is_valid("state", "Atlantis")
    assert not places.is_valid("city", "<script>")
    assert not places.is_valid("planet", "Mars")


def test_digest_uses_the_saved_place(monkeypatch):
    sent = []
    monkeypatch.setattr(mailer, "send", lambda *a: sent.append(a))
    subscribers.request_subscription("a@example.com", ["Economy"], "state", "Karnataka")
    with subscribers._db() as db:
        token = db.execute("SELECT token FROM subscribers").fetchone()[0]
    assert "News from: Karnataka" in sent[0][2]
    subscribers.confirm(token)
    assert subscribers.send_due_digests(ALL) == 1
    assert "Mysuru" in sent[1][2] and "Japan" not in sent[1][2]


def test_note_is_escaped_in_the_email():
    html = email_template.digest([JAPAN], "http://x", "http://y", "<b>note</b>")
    assert "&lt;b&gt;note" in html
