"""India by state: Indian news feeds, and which states a headline is about."""

import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor

from .categories import classify
from .news import _fetch

_HINDU = "https://www.thehindu.com/news/{}/feeder/default.rss"
# (source, address, state the whole feed is about, if any)
FEEDS = [
    ("The Hindu", _HINDU.format("national"), None),
    ("The Hindu", _HINDU.format("national/karnataka"), "Karnataka"),
    ("The Hindu", _HINDU.format("national/kerala"), "Kerala"),
    ("The Hindu", _HINDU.format("national/tamil-nadu"), "Tamil Nadu"),
    ("The Hindu", _HINDU.format("national/andhra-pradesh"), "Andhra Pradesh"),
    ("The Hindu", _HINDU.format("national/telangana"), "Telangana"),
    ("The Hindu", _HINDU.format("cities/Delhi"), "Delhi"),
    ("The Hindu", _HINDU.format("cities/mumbai"), "Maharashtra"),
    ("Indian Express", "https://indianexpress.com/section/india/feed/", None),
    ("NDTV", "https://feeds.feedburner.com/ndtvnews-india-news", None),
]
CACHE_SECONDS = 600

# State or union territory (as named on the map) → cities and other words for it.
STATES: dict[str, list[str]] = {
    "Andhra Pradesh": ["Visakhapatnam", "Vijayawada", "Tirupati", "Amaravati", "Guntur"],
    "Arunachal Pradesh": ["Itanagar", "Tawang"],
    "Assam": ["Guwahati", "Dibrugarh", "Silchar"],
    "Bihar": ["Patna", "Muzaffarpur", "Bhagalpur"],
    "Chhattisgarh": ["Raipur", "Bastar", "Bilaspur"],
    "Goa": ["Panaji"],
    "Gujarat": ["Ahmedabad", "Surat", "Vadodara", "Rajkot", "Kandla", "Mundra"],
    "Haryana": ["Gurugram", "Gurgaon", "Faridabad"],
    "Himachal Pradesh": ["Shimla", "Manali", "Dharamshala"],
    "Jharkhand": ["Ranchi", "Jamshedpur", "Dhanbad"],
    "Karnataka": ["Bengaluru", "Bangalore", "Mysuru", "Mangaluru", "Hubballi", "Belagavi"],
    "Kerala": ["Kochi", "Thiruvananthapuram", "Kozhikode", "Wayanad", "Thrissur"],
    "Madhya Pradesh": ["Bhopal", "Indore", "Gwalior", "Jabalpur"],
    "Maharashtra": ["Mumbai", "Pune", "Nagpur", "Nashik", "Thane"],
    "Manipur": ["Imphal"],
    "Meghalaya": ["Shillong"],
    "Mizoram": ["Aizawl"],
    "Nagaland": ["Kohima", "Dimapur"],
    "Odisha": ["Bhubaneswar", "Cuttack", "Puri", "Paradip"],
    "Punjab": ["Amritsar", "Ludhiana", "Jalandhar"],
    "Rajasthan": ["Jaipur", "Jodhpur", "Udaipur", "Kota"],
    "Sikkim": ["Gangtok"],
    "Tamil Nadu": ["Chennai", "Coimbatore", "Madurai", "Tiruchi", "Thoothukudi"],
    "Telangana": ["Hyderabad", "Warangal"],
    "Tripura": ["Agartala"],
    "Uttar Pradesh": ["Lucknow", "Kanpur", "Varanasi", "Noida", "Ayodhya", "Prayagraj", "Agra"],
    "Uttarakhand": ["Dehradun", "Haridwar", "Rishikesh"],
    "West Bengal": ["Kolkata", "Darjeeling", "Siliguri"],
    "Andaman & Nicobar": ["Andaman", "Nicobar", "Port Blair"],
    "Chandigarh": [],
    "Dadra and Nagar Haveli and Daman and Diu": ["Daman", "Diu", "Silvassa"],
    "Delhi": [],
    "Jammu & Kashmir": ["Jammu", "Kashmir", "Srinagar"],
    "Ladakh": ["Leh", "Kargil"],
    "Lakshadweep": ["Kavaratti"],
    "Puducherry": ["Pondicherry"],
}
_PATTERNS = {
    state: re.compile(r"\b(?:" + "|".join(map(re.escape, [state, *words])) + r")\b")
    for state, words in STATES.items()
}
# These names are also places in Pakistan.
_ALSO_IN_PAKISTAN = {"Punjab", "Hyderabad"}


def states_in(text: str) -> list[str]:
    # "New Delhi" usually means the Indian government, not news from Delhi.
    text = text.replace("New Delhi", " ")
    pakistan = "Pakistan" in text
    found = []
    for state, pattern in _PATTERNS.items():
        names = set(pattern.findall(text))
        if pakistan:
            names -= _ALSO_IN_PAKISTAN
        if names:
            found.append(state)
    return found


_lock = threading.Lock()
_cache: tuple[float, list[dict]] | None = None


def _prepare(article: dict, feed_state: str | None) -> dict:
    found = states_in(f"{article['title']} {article['summary']}")
    if feed_state and feed_state not in found:
        found.append(feed_state)
    article["states"] = found
    article["category"] = classify(article["title"], article["summary"])
    return article


def merge(batches: list[tuple[str | None, list[dict]]]) -> list[dict]:
    """One entry per link, keeping every state that any feed gave it."""
    by_url: dict[str, dict] = {}
    for feed_state, articles in batches:
        for article in articles:
            prepared = _prepare({**article}, feed_state)
            known = by_url.setdefault(prepared["url"], prepared)
            known["states"] = list(dict.fromkeys(known["states"] + prepared["states"]))
    return list(by_url.values())


def get_india_articles() -> list[dict] | None:
    """Articles from the Indian feeds, or None if every feed failed."""
    global _cache
    with _lock:
        if _cache and time.monotonic() - _cache[0] < CACHE_SECONDS:
            return _cache[1]
        with ThreadPoolExecutor() as pool:
            results = list(pool.map(_fetch, *zip(*[(s, u) for s, u, _ in FEEDS])))
        if all(result is None for result in results):
            return _cache[1] if _cache else None
        articles = merge(
            [(feed[2], result) for feed, result in zip(FEEDS, results) if result]
        )
        _cache = (time.monotonic(), articles)
        return articles
