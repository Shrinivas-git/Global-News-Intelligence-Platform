"""Country facts from Wikidata (CC0); leaders and a short description from Wikipedia
(CC BY-SA).

They are saved in a file and read from there. The server fetches them again
when the file is a month old. To rebuild the bundled copy by hand:
    python -m app.facts
"""

import json
import logging
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

logger = logging.getLogger(__name__)

BUNDLED = Path(__file__).with_name("country_facts.json")
NAMES = json.loads(Path(__file__).with_name("country_names.json").read_text("utf-8"))
MAX_AGE_DAYS = 7  # leaders change
LEADERS_URL = (
    "https://en.wikipedia.org/w/index.php?action=raw"
    "&title=List_of_current_heads_of_state_and_government"
)

# Map names that Wikidata spells differently.
TITLES = {
    "Aland": "Åland",
    "Cabo Verde": "Cape Verde",
    "Czechia": "Czech Republic",
    "East Timor": "Timor-Leste",
    "Gambia": "The Gambia",
    "Hong Kong S.A.R.": "Hong Kong",
    "Ireland": "Republic of Ireland",
    "Macao S.A.R": "Macau",
    "Republic of Serbia": "Serbia",
    "Saint Barthelemy": "Saint Barthélemy",
    "Saint Helena": "Saint Helena, Ascension and Tristan da Cunha",
    "Saint Martin": "Collectivity of Saint Martin",
    "São Tomé and Principe": "São Tomé and Príncipe",
    "United Republic of Tanzania": "Tanzania",
    "United States of America": "United States",
    "Vatican": "Vatican City",
    "eSwatini": "Eswatini",
}
# Names with more than one entry, or none under the usual search.
IDS = {"Cyprus": "Q229", "Netherlands": "Q55"}
# Spellings used only in the list of leaders.
ALSO = {"Netherlands": ("Kingdom of the Netherlands",), "The Bahamas": ("Bahamas",)}
# Where Wikidata's list would mislead.
FIXES = {
    "China": {"languages": ["Mandarin Chinese"]},
    "United States of America": {"languages": ["English"]},
}


def _get(url: str, parse=json.load):
    request = urllib.request.Request(url, headers={"User-Agent": "news-map-facts/1.0"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(request, timeout=90) as response:
                return parse(response)
        except urllib.error.HTTPError as error:
            if attempt == 3 or error.code not in (429, 503):
                raise
            # Wait as long as the service asks, within reason.
            asked = error.headers.get("Retry-After", "")
            time.sleep(min(int(asked), 120) if asked.isdigit() else 60)
        except OSError:
            if attempt == 3:
                raise
            time.sleep(10)


def _query(sparql: str) -> list[dict]:
    url = "https://query.wikidata.org/sparql?format=json&query="
    rows = _get(url + urllib.parse.quote(sparql))["results"]["bindings"]
    time.sleep(1)
    return [{key: cell["value"] for key, cell in row.items()} for row in rows]


def _find_countries() -> dict[str, tuple[str, str]]:
    """map name: (Wikidata id, Wikipedia title)"""
    rows = _query(
        "SELECT ?item ?label ?title WHERE { ?item wdt:P297 ?iso; rdfs:label ?label. "
        'FILTER(lang(?label)="en") ?page schema:about ?item; '
        "schema:isPartOf <https://en.wikipedia.org/>; schema:name ?title }"
    )
    by_name: dict[str, tuple[str, str]] = {}
    by_id: dict[str, tuple[str, str]] = {}
    for key in ("title", "label"):
        for row in rows:
            found = (row["item"].rsplit("/", 1)[1], row["title"])
            by_name.setdefault(row[key], found)
            by_id[found[0]] = found
    result = {}
    for name in NAMES:
        if name in IDS:
            found = by_id.get(IDS[name], (IDS[name], name))
        else:
            found = by_name.get(TITLES.get(name, name))
        if found:
            result[name] = found
    return result


def _statements(ids: list[str], prop: str, value: str) -> dict:
    """id: [(value, date)] for the statements Wikidata ranks best and still current."""
    rows = _query(
        f"SELECT ?item ?value ?date WHERE {{ VALUES ?item {{ {' '.join('wd:' + i for i in ids)} }} "
        f"?item p:{prop} ?s. ?s a wikibase:BestRank. {value} "
        "FILTER NOT EXISTS { ?s pq:P582 ?end } "
        "OPTIONAL { ?s pq:P580 ?date } }"
    )
    found: dict[str, list[tuple[str, str]]] = {}
    for row in rows:
        item = row["item"].rsplit("/", 1)[1]
        found.setdefault(item, []).append((row["value"], row.get("date", "")))
    return found


def _population(ids: list[str]) -> dict:
    """id: (number, year) of the latest count. The top-ranked one is often old."""
    rows = _query(
        f"SELECT ?item ?value ?date WHERE {{ VALUES ?item {{ {' '.join('wd:' + i for i in ids)} }} "
        "?item p:P1082 ?s. ?s ps:P1082 ?value; pq:P585 ?date; wikibase:rank ?rank. "
        "FILTER(?rank != wikibase:DeprecatedRank && ?date <= NOW()) "
        "FILTER NOT EXISTS { ?s pq:P518 ?part } }"  # not the count of a part
    )
    found: dict[str, tuple[str, str]] = {}
    for row in rows:
        item = row["item"].rsplit("/", 1)[1]
        if item not in found or row["date"] > found[item][1]:
            found[item] = (row["value"], row["date"])
    return found


def _without_notes(text: str) -> str:
    """Drop footnotes and comments, which hold other people's names."""
    text = re.sub(r"<!--.*?-->|<ref[^>]*/>|<ref.*?</ref>", "", text, flags=re.S)
    while "{{efn" in text:
        start = text.index("{{efn")
        depth, end = 0, len(text)
        for match in re.finditer(r"\{\{|\}\}", text[start:]):
            depth += 1 if match.group() == "{{" else -1
            if not depth:
                end = start + match.end()
                break
        text = text[:start] + text[end:]
    return text


LINK = r"\[\[(?:[^\]|]*\|)?([^\]]+)\]\]"
# "Office – Person". The office is usually a link, sometimes plain words.
PAIR = re.compile(
    rf"(Acting )?(?:{LINK}[^\[\n]*?|([A-Z][A-Za-z ]+?))\s[–—]\s[^\[\n]*?{LINK}"
)


def parse_leaders(wikitext: str) -> dict[str, dict]:
    """Name on Wikipedia: who is head of state and head of government."""
    found: dict[str, dict] = {}
    for row in re.split(r"\n\|-", _without_notes(wikitext)):
        country = re.search(r'scope="?row"?[^\n]*?\{\{flag\w*\|([^|}]+)', row)
        if not country:
            continue
        cells = [line for line in row.split("\n") if line.startswith("|")]
        entry = {}
        for key, cell in zip(("state", "government"), cells):
            pair = PAIR.search(cell)
            if pair:
                acting, linked, plain, person = pair.groups()
                office = linked or plain
                entry[key] = person
                entry[f"{key}_title"] = f"{acting or ''}{office}"
        # One cell across both columns: the same person does both jobs.
        if len(cells) == 1 and "colspan" in cells[0] and "state" in entry:
            entry["government"] = entry["state"]
            entry["government_title"] = entry["state_title"]
        found.setdefault(country.group(1).strip(), entry)
    return found


def _names(prop: str) -> str:
    return f'?s ps:{prop} ?thing. ?thing rdfs:label ?value FILTER(lang(?value)="en")'


def _descriptions(titles: list[str]) -> dict[str, str]:
    found = {}
    for start in range(0, len(titles), 20):
        query = urllib.parse.urlencode(
            {
                "action": "query",
                "prop": "extracts",
                "exintro": 1,
                "explaintext": 1,
                "exlimit": 20,
                "titles": "|".join(titles[start : start + 20]),
                "format": "json",
                "formatversion": 2,
            }
        )
        for page in _get(f"https://en.wikipedia.org/w/api.php?{query}")["query"]["pages"]:
            found[page["title"]] = shorten(page.get("extract", ""))
        time.sleep(5)
    return found


def shorten(text: str, limit: int = 320) -> str:
    """Whole sentences from the first paragraph, up to about `limit` letters."""
    paragraph = " ".join(next((p for p in text.split("\n") if p.strip()), "").split())
    result = ""
    for sentence in re.split(r"(?<=[a-z0-9\)\]]{2}\.) (?=[A-Z])", paragraph.strip()):
        if result and len(result) + len(sentence) > limit:
            break
        result = f"{result} {sentence}".strip()
    return result


def build() -> dict:
    countries = _find_countries()
    ids = sorted({item for item, _ in countries.values()})
    population = _population(ids)
    area = _statements(ids, "P2046", "?s psn:P2046/wikibase:quantityAmount ?value.")
    lists = {
        key: _statements(ids, prop, _names(prop))
        for key, prop in (
            ("capital", "P36"),
            ("languages", "P37"),
            ("currencies", "P38"),
        )
    }
    descriptions = _descriptions([title for _, title in countries.values()])
    leaders = _get(LEADERS_URL, lambda response: parse_leaders(response.read().decode()))

    facts = {}
    for name, (item, title) in countries.items():
        entry: dict = {
            "description": descriptions.get(title, ""),
            "wiki": "https://en.wikipedia.org/wiki/"
            + urllib.parse.quote(title.replace(" ", "_")),
        }
        if item in population:
            number, date = population[item]
            entry["population"] = round(float(number))
            entry["population_year"] = date[:4]
        if item in area:  # given in square metres
            entry["area"] = round(float(area[item][0][0]) / 1_000_000)
        for key in ("capital", "languages", "currencies"):
            entry[key] = sorted({v for v, _ in lists[key].get(item, [])})[:6]
        for wanted in (name, TITLES.get(name, name), title, *ALSO.get(name, ())):
            if wanted in leaders:
                entry.update(leaders[wanted])
                break
        facts[name] = {**entry, **FIXES.get(name, {})}
    return {"updated": datetime.now(timezone.utc).date().isoformat(), "countries": facts}


def _saved_path() -> Path:
    return Path(os.environ.get("DB_PATH") or "subscribers.db").parent / "country_facts.json"


_loaded: tuple[Path, float, dict] | None = None


def load() -> dict:
    """The newest copy: the server's own, or the one that came with the code."""
    global _loaded
    path = _saved_path() if _saved_path().exists() else BUNDLED
    try:
        changed = path.stat().st_mtime
        if _loaded is None or _loaded[:2] != (path, changed):
            _loaded = (path, changed, json.loads(path.read_text("utf-8")))
        return _loaded[2]
    except (OSError, ValueError):
        return {"updated": "", "countries": {}}


def save(data: dict, path: Path) -> None:
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(data, ensure_ascii=False, indent=1), "utf-8")
    temporary.replace(path)


def refresh_if_old() -> bool:
    updated = load()["updated"]
    today = datetime.now(timezone.utc).date()
    if updated and (today - datetime.fromisoformat(updated).date()).days < MAX_AGE_DAYS:
        return False
    data = build()
    # A half-empty answer must not replace a good file.
    if len(data["countries"]) < len(load()["countries"]) * 0.9:
        logger.warning("Country facts came back incomplete; keeping the old ones")
        return False
    save(data, _saved_path())
    return True


if __name__ == "__main__":
    save(build(), BUNDLED)
