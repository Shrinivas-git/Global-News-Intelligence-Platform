"""Show one story once, even when several publishers report it."""

import re
from collections import Counter

STOPWORDS = frozenset(
    "a an and are as at be by for from has have in is it its of on or says say "
    "that the to was were will with after over new more".split()
)
SIMILAR = 0.5
# One publisher often reports the same event twice, with other headlines.
SIMILAR_SAME_PUBLISHER = 0.4


def _words(title: str) -> frozenset[str]:
    return frozenset(re.findall(r"[a-z0-9]+", title.lower())) - STOPWORDS


def group(articles: list[dict]) -> list[dict]:
    """Merge articles whose titles share most words. Keeps the given order."""
    stories: list[dict] = []
    words_of: list[frozenset[str]] = []
    index: dict[str, list[int]] = {}

    for article in articles:
        words = _words(article["title"])
        shared = Counter(i for word in words for i in index.get(word, []))
        match = next(
            (
                i
                for i, common in shared.most_common()
                if common >= 3
                and common / len(words | words_of[i])
                >= (
                    SIMILAR_SAME_PUBLISHER
                    if common >= 4 and stories[i]["source"] == article["source"]
                    else SIMILAR
                )
            ),
            None,
        )
        if match is None:
            for word in words:
                index.setdefault(word, []).append(len(stories))
            words_of.append(words)
            stories.append({**article, "also": []})
            continue

        story = stories[match]
        publishers = {story["source"], *(a["source"] for a in story["also"])}
        if article["source"] not in publishers:
            story["also"].append({"source": article["source"], "url": article["url"]})

    return stories
