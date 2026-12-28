"""Mark headlines that can affect trade: tariffs, shipping, ports, export bans."""

import re

_PATTERN = re.compile(
    r"\b(?:tariffs?|exports?|exporters?|imports?|importers?|trade|shipping|shipments?|"
    r"cargo|freight|seaports?|ports|port strike|port congestion|container ships?|"
    r"tankers?|supply chains?|customs dut(?:y|ies)|sanctions?|embargo(?:es)?|"
    r"red sea|suez|hormuz|malacca|panama canal)\b",
    re.IGNORECASE,
)


def is_trade(title: str, summary: str = "") -> bool:
    """A match in the title, or at least two different ones in the summary."""
    if _PATTERN.search(title):
        return True
    return len({word.lower() for word in _PATTERN.findall(summary)}) >= 2
