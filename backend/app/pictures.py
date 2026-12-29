"""The picture a publisher sends with a story. Only its address is kept: the
visitor's browser loads it from the publisher."""

import html
import re

WIDE_ENOUGH = 140  # pixels; the site shows a small thumbnail


def web_address(value) -> str:
    """value if it is a https address, else nothing."""
    url = html.unescape(value).strip() if isinstance(value, str) else ""
    return url if url.startswith("https://") else ""


def _width(media: dict) -> int:
    value = str(media.get("width") or "")
    return int(value) if value.isdigit() else 0


def from_entry(entry) -> str:
    """The picture of one feed entry, or nothing."""
    media = [*entry.get("media_thumbnail", []), *entry.get("media_content", [])]
    media += [
        {"url": link.get("href"), "type": link.get("type")}
        for link in entry.get("links", [])
        if link.get("rel") == "enclosure"
    ]
    found = [
        item
        for item in media
        if web_address(item.get("url"))
        and item.get("medium", "image") == "image"
        and (item.get("type") or "image").startswith("image")
    ]
    if found:
        # The smallest that is wide enough, so that pages stay light.
        wide = [item for item in found if _width(item) >= WIDE_ENOUGH]
        best = min(wide, key=_width) if wide else max(found, key=_width)
        return web_address(best["url"])
    inline = re.search(r"<img[^>]+src=[\"']([^\"']+)", entry.get("summary", ""))
    return web_address(inline[1]) if inline else ""
