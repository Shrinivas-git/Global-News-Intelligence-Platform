"""Match headlines to countries by name. Rough on purpose; the AI stage can improve it."""

import re

# Extra words that point to a country, keyed by the name used on the map.
ALIASES: dict[str, list[str]] = {
    "Afghanistan": ["Afghan", "Kabul"],
    "Australia": ["Australian"],
    "Bangladesh": ["Bangladeshi", "Dhaka"],
    "Brazil": ["Brazilian"],
    "Canada": ["Canadian"],
    "China": ["Chinese", "Beijing"],
    "Czechia": ["Czech"],
    "Democratic Republic of the Congo": ["DR Congo", "DRC"],
    "Egypt": ["Egyptian", "Cairo"],
    "France": ["French"],
    "Germany": ["German"],
    "India": ["Indian", "New Delhi"],
    "Indonesia": ["Indonesian"],
    "Iran": ["Iranian", "Tehran"],
    "Iraq": ["Iraqi", "Baghdad"],
    "Israel": ["Israeli"],
    "Italy": ["Italian"],
    "Japan": ["Japanese", "Tokyo"],
    "Lebanon": ["Lebanese", "Beirut"],
    "Mexico": ["Mexican"],
    "Myanmar": ["Burmese"],
    "Nepal": ["Nepali", "Nepalese"],
    "North Korea": ["North Korean", "Pyongyang"],
    "Pakistan": ["Pakistani", "Islamabad"],
    "Palestine": ["Palestinian", "Gaza", "West Bank"],
    "Philippines": ["Filipino"],
    "Poland": ["Polish"],
    "Republic of Serbia": ["Serbia", "Serbian"],
    "Russia": ["Russian", "Kremlin", "Moscow"],
    "South Africa": ["South African"],
    "South Korea": ["South Korean", "Seoul"],
    "Spain": ["Spanish"],
    "Sri Lanka": ["Sri Lankan"],
    "Sudan": ["Sudanese"],
    "Syria": ["Syrian"],
    "Turkey": ["Turkish", "Türkiye"],
    "Ukraine": ["Ukrainian", "Kyiv"],
    "United Kingdom": ["UK", "Britain", "British"],
    "United Republic of Tanzania": ["Tanzania", "Tanzanian"],
    "United States of America": ["US", "USA", "United States", "Washington"],
    "Venezuela": ["Venezuelan"],
    "Yemen": ["Yemeni", "Houthi", "Houthis"],
}

# Phrases that contain a country's name but mean somewhere else.
EXCLUDE: dict[str, list[str]] = {
    "India": ["Indian Ocean"],
    "Sudan": ["South Sudan", "South Sudanese"],
    "Guinea": ["Papua New Guinea", "Equatorial Guinea"],
}


def mentions(text: str, country: str) -> bool:
    for phrase in EXCLUDE.get(country, []):
        text = text.replace(phrase, " ")
    terms = [country, *ALIASES.get(country, [])]
    # Case-sensitive, so that "US" does not match "us".
    pattern = r"\b(?:" + "|".join(re.escape(term) for term in terms) + r")\b"
    return re.search(pattern, text) is not None
