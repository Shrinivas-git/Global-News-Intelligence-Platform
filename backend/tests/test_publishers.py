from app.dedupe import group
from app.publishers import not_in_future, publisher


def test_shows_the_real_publisher_and_marks_state_media():
    assert publisher("https://tass.com/politics/1", "Currents") == "TASS (state media)"
    assert publisher("https://www.smh.com.au/a", "Currents") == "Sydney Morning Herald"
    assert publisher("https://example.org/a", "Currents") == "example.org"
    assert publisher("https://www.bbc.co.uk/a", "BBC") == "BBC"
    # Running it again changes nothing.
    assert publisher("https://tass.com/1", "TASS (state media)") == "TASS (state media)"


def test_one_publisher_repeating_a_story_shows_it_once():
    titles = [
        "Putin, Fico to discuss Russia-EU relations — Kremlin aide",
        "Putin, Fico to discuss conflict in Ukraine in all details — Kremlin aide",
    ]
    same = [{"title": t, "source": "TASS", "url": str(i)} for i, t in enumerate(titles)]
    assert len(group(same)) == 1
    other = [same[0], {**same[1], "source": "BBC"}]
    assert len(group(other)) == 2


def test_one_spelling_for_a_web_address():
    assert publisher("https://abcnews.com/a", "Abcnews.com") == "abcnews.com"
    assert publisher("https://x.org/a", "ABC News") == "ABC News"


def test_a_story_cannot_be_from_the_future():
    now = "2026-12-28T10:00:00+00:00"
    assert not_in_future("2026-12-28T12:00:00+00:00", now) == "2026-12-28T00:00:00+00:00"
    assert not_in_future("2026-12-29T12:00:00+00:00", now) == now
    assert not_in_future("", now) == ""
    assert not_in_future(None, now) is None
    assert not_in_future("2026-12-27T09:00:00+00:00", now) == "2026-12-27T09:00:00+00:00"
