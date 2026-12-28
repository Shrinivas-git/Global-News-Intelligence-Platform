"""Who really published a story, and whether a government runs the publisher."""

from urllib.parse import urlparse

# Services that collect stories. Their name is not the publisher's.
SERVICES = {"NewsAPI", "GNews", "Currents", "NewsData", "NewsData.io", "Guardian"}
NAMES = {
    "globalnews.ca": "Global News",
    "smh.com.au": "Sydney Morning Herald",
    "theage.com.au": "The Age",
    "theguardian.com": "The Guardian",
    "thestar.com.my": "The Star (Malaysia)",
}
# Owned or controlled by a government. Readers should know.
STATE_MEDIA = {
    "tass.com": "TASS",
    "rt.com": "RT",
    "sputnikglobe.com": "Sputnik",
    "xinhuanet.com": "Xinhua",
    "news.cn": "Xinhua",
    "cgtn.com": "CGTN",
    "chinadaily.com.cn": "China Daily",
    "globaltimes.cn": "Global Times",
    "presstv.ir": "Press TV",
    "irna.ir": "IRNA",
    "kcna.kp": "KCNA",
    "aa.com.tr": "Anadolu Agency",
}


def publisher(url: str, source: str) -> str:
    """The name to show for a story."""
    host = (urlparse(url).hostname or "").removeprefix("www.")
    for domain, name in STATE_MEDIA.items():
        if host == domain or host.endswith("." + domain):
            return f"{name} (state media)"
    if host and source in SERVICES:
        return NAMES.get(host, host)
    # A web address used as a name is the same publisher in any case.
    if "." in source and " " not in source:
        return source.lower().removeprefix("www.")
    return source


def not_in_future(published: str | None, now: str) -> str | None:
    """Some feeds date a story hours ahead, which would pin it to the top.
    Keep its day, from midnight. All times are ISO text in UTC."""
    if not published or published <= now:
        return published
    midnight = f"{published[:10]}T00:00:00+00:00"
    return midnight if midnight <= now else now
