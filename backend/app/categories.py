"""Sort a headline into a category by its words. Simple on purpose."""

import re

KEYWORDS = {
    "War & Conflict": "war|attacks?|strikes?|military|troops|missiles?|drones?|ceasefire|army|killed|bomb\\w*|militants?|rebels?",
    "Politics": "elections?|president|prime minister|parliament|government|minister|votes?|protests?|opposition|coup",
    "Diplomacy": "talks|summit|diplomat\\w*|treaty|sanctions?|ambassador|united nations|nato|agreement",
    "Economy": "econom\\w*|markets?|trade|tariffs?|inflation|bank\\w*|stocks?|oil prices?|jobs|gdp|exports?|imports?",
    "Technology": "tech\\w*|ai|artificial intelligence|software|cyber\\w*|chips?|smartphones?|internet|robots?",
    "Science": "scien\\w*|space|nasa|research\\w*|discover\\w*|satellites?|moon|physics",
    "Health": "health|disease|virus|hospitals?|vaccin\\w*|outbreak|medical|doctors?|cancer",
    "Climate & Disasters": "climate|floods?|earthquakes?|storms?|cyclone|hurricane|wildfires?|drought|heatwave|emissions",
    "Sports": "sports?|cricket|football|soccer|olympics?|tennis|world cup|championship|tournament",
    "Crime": "police|crime|murder\\w*|arrest\\w*|court|trial|fraud|prison|shooting|smuggl\\w*",
}
CATEGORIES = [*KEYWORDS, "General"]
_PATTERNS = {
    name: re.compile(rf"\b(?:{words})\b", re.IGNORECASE)
    for name, words in KEYWORDS.items()
}


def classify(title: str, summary: str = "") -> str:
    """The category with the most matching words. The title counts three times."""
    scores = {
        name: 3 * len(pattern.findall(title)) + len(pattern.findall(summary))
        for name, pattern in _PATTERNS.items()
    }
    best = max(scores, key=scores.get)
    return best if scores[best] else "General"
