"""Sports records and team values, read from Wikipedia (CC BY-SA).

Each list is one entry in LISTS: which page, which table, which columns. They
are saved in a file and fetched again each month. A list that cannot be read
keeps its old rows. To rebuild the bundled copy by hand:
    python -m app.sports
"""

import json
import logging
import os
import re
import time
import urllib.parse
from datetime import datetime, timezone
from pathlib import Path

from .facts import _get, save
from .wikitables import read_tables

logger = logging.getLogger(__name__)

BUNDLED = Path(__file__).with_name("sports.json")
PICKS = Path(__file__).with_name("sports_picks.json")
MAX_AGE_DAYS = 7  # player rankings change every week
ICC_URL = "https://www.icc-cricket.com/rankings"
ROWS = 25


def _list(sport, group, title, page, heading="", name="", value="", detail=(), kind="table"):
    key = re.sub(r"[^a-z0-9]+", "-", f"{sport} {group} {title}".lower()).strip("-")
    return {
        "id": key, "sport": sport, "group": group, "title": title, "page": page,
        "heading": heading, "name": name, "value": value, "detail": detail, "kind": kind,
    }


def _cricket() -> list[dict]:
    lists = []
    test = "List_of_players_who_have_scored_10,000_or_more_runs_in_Test_cricket"
    lists.append(_list("Cricket", "Test", "Most runs", test, "10,000", "^Player", "^Runs", ("^Team", "^Career")))
    lists.append(_list("Cricket", "Test", "Most wickets",
                       "List_of_bowlers_who_have_taken_300_or_more_wickets_in_Test_cricket",
                       "300 or more", "^Bowler", "^W", ("^Team",)))
    lists.append(_list("Cricket", "Test", "Best batting average", "Batting_average_(cricket)",
                       "male batting averages > Test", "^(Batter|Batsm)", "^(Average|Ave)"))
    lists.append(_list("Cricket", "Test", "Best bowling average", "Bowling_average",
                       "Records$", "^Bowler", "^Average"))
    lists.append(_list("Cricket", "Women’s Test", "Best batting average", "Batting_average_(cricket)",
                       "female batting averages > Test", "^(Batter|Batsm)", "^(Average|Ave)"))
    # Centuries, one column per format on one page.
    centuries = "List_of_cricketers_by_number_of_international_centuries_scored"
    for prefix, heading in (("", "^Men's|> Men's|Men's international"), ("Women’s ", "Women's international")):
        for form, column in (("Test", "^Test"), ("ODI", "^ODI"), ("T20I", "^T20I")):
            lists.append(_list("Cricket", prefix + form, "Most centuries", centuries, heading,
                               "^Player", column, ("^Team",), "sorted"))
    for group, page in (
        ("ODI", "List_of_One_Day_International_cricket_records"),
        ("T20I", "List_of_Twenty20_International_records"),
        ("Women’s ODI", "List_of_women's_One_Day_International_cricket_records"),
        ("Women’s T20I", "List_of_women's_Twenty20_International_records"),
        ("Women’s Test", "List_of_women's_Test_cricket_records"),
    ):
        who, team = "^(Player|Batter|Batsman|Bowler)", ("^Team", "^(Span|Period|Career)")
        for title, heading, value in (
            ("Most runs", r"(Most career runs|Most runs|Highest career runs|Most runs in career)$", "^Runs"),
            ("Best batting average", r"(Highest career|Highest|Best career) (batting )?average$", "^(Average|Ave|Batting)"),
            ("Most wickets", r"(Most career wickets|Most wickets|Most wickets in career)$", "^(Wickets|Wkts)"),
            ("Best bowling average", r"(Best career bowling|Lowest bowling|Lowest career bowling|Best bowling|Best career) averages?$", "^(Bowling|Average|Ave)"),
            ("Best economy rate", r"(Best career economy rate|Best economy rate|Best career economy)$", "^(Economy|Econ)"),
        ):
            if group == "Women’s Test" and title == "Best batting average":
                continue  # taken from the page on averages
            lists.append(_list("Cricket", group, title, page, heading, who, value, team))
    return lists


def _icc() -> list[dict]:
    """ICC's own top tens, credited to ICC, as Wikipedia lists them."""
    lists = []
    for prefix, page, forms in (
        ("", "ICC_Men's_Player_Rankings", (("Test", "Test"), ("ODI", "ODI"), ("T20I", "T20I"))),
        ("Women’s ", "ICC_Women's_Player_Rankings", (("ODI", "WODI"), ("T20I", "WT20I"))),
    ):
        batters = "batters" if prefix else "batsmen"
        for form, code in forms:
            for title, heading in (("batters", batters), ("bowlers", "bowlers"), ("all-rounders", "all-rounders")):
                lists.append(_list("Cricket", prefix + form, f"ICC ranking: {title}", page,
                                   f"Top 10 {code} {heading}$", "Name$", "Rating$", (), "icc"))
    return lists


GRAND_SLAM = ("^AO", "^FO", "^WIM", "^USO")
MEDALS = ("^Silver", "^Bronze")
NBA = "List_of_National_Basketball_Association_career_{}_leaders"
NFL = "List_of_National_Football_League_career_{}_leaders"
MLB = "List_of_Major_League_Baseball_career_{}_leaders"

LISTS = [
    *_icc(),
    *_cricket(),
    # Football
    _list("Football", "Men", "Most international goals",
          "List_of_men's_footballers_with_50_or_more_international_goals",
          "By player", "^Player", "^Goals", ("^Nation", "^Caps")),
    _list("Football", "Women", "Most international goals",
          "List_of_women's_footballers_with_100_or_more_international_goals",
          "international goals$", "^Player", "^Goals", ("^Nation", "^Caps")),
    _list("Football", "Men", "Most career goals", "List_of_footballers_with_500_or_more_goals",
          "500 or more goals$", "^Player", "^(Career total|Total)", ()),
    _list("Football", "Men", "Most matches played",
          "List_of_men's_footballers_with_the_most_official_appearances",
          "Ranking", "^Player", "^Total", ("^Span",)),
    _list("Football", "Men", "Most Ballon d’Or wins", "Ballon_d'Or",
          "Wins by player", "^Player", "^Winner", ()),
    _list("Football", "Clubs", "Most valuable clubs", "Forbes'_list_of_the_most_valuable_football_clubs",
          r"> \d{4}$|^\d{4}$", "^Team", "^Value", ("^Country",), "billion"),
    # Tennis
    _list("Tennis", "Men", "Most Grand Slam singles titles", "List_of_Grand_Slam_men's_singles_champions",
          "Champions list", "^Player", "^Titles", GRAND_SLAM),
    _list("Tennis", "Women", "Most Grand Slam singles titles", "List_of_Grand_Slam_women's_singles_champions",
          "Champions list", "^Player", "^Titles", GRAND_SLAM),
    _list("Tennis", "Men", "Most weeks at world No. 1",
          "List_of_ATP_number_1_ranked_singles_tennis_players",
          "ATP No. 1", "^Player", "^Total", (), "weeks"),
    _list("Tennis", "Women", "Most weeks at world No. 1",
          "List_of_WTA_number_1_ranked_singles_tennis_players",
          "WTA No. 1", "^Player", "^Total", (), "weeks"),
    # Olympics, by athlete
    _list("Olympics", "All sports", "Most gold medals", "List_of_multiple_Olympic_gold_medalists",
          "gold medals over career$", "^Athlete", "^Gold", ("^Nation", "^Sport", "^Years")),
    _list("Olympics", "All sports", "Most medals", "List_of_multiple_Olympic_medalists",
          "medals over career$", "^Athlete", "^Total", ("^Nation", "^Sport", "^Years")),
    # Basketball
    _list("Basketball", "NBA", "Most points", NBA.format("scoring"), "Scoring leaders$", "^Player", "^Total"),
    _list("Basketball", "NBA", "Most rebounds", NBA.format("rebounding"), "Rebounding leaders$", "^Player", "^Total"),
    _list("Basketball", "NBA", "Most assists", NBA.format("assists"), "Assist leaders$", "^Player", "^Total"),
    _list("Basketball", "WNBA", "Most points",
          "List_of_Women's_National_Basketball_Association_career_scoring_leaders",
          "Scoring leaders$", "^Player", "^Total"),
    _list("Basketball", "Teams", "Most valuable NBA teams", "Forbes_list_of_the_most_valuable_NBA_teams",
          "Ranking", "^Team", "^Value", ("^State",)),
    # Baseball
    _list("Baseball", "MLB batting", "Most home runs", MLB.format("home_run"), "List", "^Player", "^HR"),
    _list("Baseball", "MLB batting", "Most hits", MLB.format("hits"), "hits", "^Player", "^Hits"),
    _list("Baseball", "MLB batting", "Best batting average", MLB.format("batting_average"), "List", "^Player", "^BA"),
    _list("Baseball", "MLB pitching", "Most strikeouts", MLB.format("strikeout"), "List", "^Player", "^K"),
    _list("Baseball", "Teams", "Most valuable MLB teams", "Forbes_list_of_the_most_valuable_MLB_teams",
          "Ranking", "^Team", "^Value", ("^State",)),
    # American football
    _list("American football", "NFL", "Most passing yards", NFL.format("passing_yards"),
          "Regular season", "^Player", "^Yds", ("^Seasons",)),
    _list("American football", "NFL", "Most rushing yards", NFL.format("rushing_yards"),
          "at least 10,000", "^Player", "^Yards", ()),
    _list("American football", "NFL", "Most receiving yards", NFL.format("receiving_yards"),
          "Regular season", "^Player", "^Yards", ("^Position",)),
    _list("American football", "NFL", "Most points", NFL.format("scoring"), "List", "^Player", "^Points"),
    _list("American football", "Teams", "Most valuable NFL teams", "Forbes_list_of_the_most_valuable_NFL_teams",
          "Ranking", "^Team", "^Value", ("^State",)),
    # Australian football
    _list("Australian football", "AFL", "Most games", "VFL/AFL_games_records",
          "Most VFL/AFL games", "^Player", "^Games", ("^Club",)),
    _list("Australian football", "AFL", "Most premierships by club", "AFL_records",
          "> Premierships$", "^Club", "^Titles"),
    # Badminton and table tennis: counted from each year's winners
    *[
        _list(sport, event, title, page, heading, kind="winners")
        for sport, title, page in (
            ("Badminton", "Most world titles", "List_of_BWF_World_Championships_medalists"),
            ("Badminton", "Most Olympic golds", "List_of_Olympic_medalists_in_badminton"),
            ("Table tennis", "Most world titles", "List_of_World_Table_Tennis_Championships_medalists"),
            ("Table tennis", "Most Olympic golds", "List_of_Olympic_medalists_in_table_tennis"),
        )
        for event, heading in (("Men’s singles", r"(?<!o)[Mm]en's singles$"), ("Women’s singles", r"[Ww]omen's singles$"))
    ],
    # Volleyball, by country
    _list("Volleyball", "Men", "Most Olympic golds", "Volleyball_at_the_Summer_Olympics",
          "Men's tournaments > Medal table", "^Nation", "^Gold", MEDALS),
    _list("Volleyball", "Women", "Most Olympic golds", "Volleyball_at_the_Summer_Olympics",
          "Women's tournaments > Medal table", "^Nation", "^Gold", MEDALS),
    _list("Volleyball", "Men", "Most world titles", "FIVB_Men's_Volleyball_World_Championship",
          "Medals summary", "^Nation", "^Gold", MEDALS),
    _list("Volleyball", "Women", "Most world titles", "FIVB_Women's_Volleyball_World_Championship",
          "Medals summary|Medal table", "^Nation", "^Gold", MEDALS),
    # Richest of all
    _list("All sports", "Teams", "Most valuable teams", "Forbes_list_of_the_most_valuable_sports_teams",
          "Current ranking", "^Team", "^Value", ("^Sport", "^League"), "billion"),
]


def _clean(text: str) -> str:
    """Drop the marks Wikipedia puts after names."""
    return re.sub(r"\[[^\]]*\]|[*^†‡§#ǂ]+", "", text).strip()


def _column(columns: list[str], pattern: str) -> int | None:
    return next((i for i, c in enumerate(columns) if re.search(pattern, c, re.I)), None)


def _places(rows: list[dict]) -> list[dict]:
    """Equal values share a place."""
    for index, row in enumerate(rows):
        same = index and rows[index - 1]["value"] == row["value"]
        row["place"] = rows[index - 1]["place"] if same else index + 1
    return rows


def _number(text: str) -> float:
    found = re.search(r"\d*\.?\d+", text.replace(",", ""))
    return float(found.group()) if found else 0.0


def as_of(tables: list[dict], heading: str) -> str:
    """The date under a ranking table: "Reference: ICC Rankings, 22 December 2026"."""
    for table in tables:
        if re.search(heading, table["headings"], re.I):
            for row in reversed(table["rows"]):
                found = re.search(r"\d{1,2} [A-Z][a-z]+ \d{4}", " ".join(row))
                if found:
                    return found.group()
    return ""


def _tidy(rows: list[dict], kind: str) -> list[dict]:
    """Changes that some lists need after reading."""
    if kind == "weeks":  # one row per spell at the top: keep each player's total
        best: dict[str, int] = {}
        for row in rows:
            name = re.sub(r"\s*\([^)]*\)", "", row["name"]).strip()
            best[name] = max(best.get(name, 0), int(_number(row["value"])))
        order = sorted(best, key=lambda n: (-best[n], n))
        return [{"name": n, "value": f"{best[n]} weeks"} for n in order]
    if kind == "sorted":  # the page is in another order
        return sorted(
            (r for r in rows if _number(r["value"])), key=lambda r: -_number(r["value"])
        )
    if kind == "billion":
        for row in rows:
            row["value"] = f"${row['value'].lstrip('$')} billion"
    return rows


def from_tables(tables: list[dict], spec: dict) -> list[dict]:
    """Rows in the page's own order, from every table that fits."""
    rows, seen = [], set()
    for table in tables:
        if not re.search(spec["heading"], table["headings"], re.I):
            continue
        name = _column(table["columns"], spec["name"])
        value = _column(table["columns"], spec["value"])
        if name is None or value is None:
            continue
        extra = [_column(table["columns"], pattern) for pattern in spec["detail"]]
        for cells in table["rows"]:
            if max(name, value) >= len(cells):
                continue
            who, amount = _clean(cells[name]), _clean(cells[value])
            # A number, perhaps with a currency sign, and not a row of notes.
            if not who or who == amount or not re.match(r"[$£€]?\s?\.?\d", amount):
                continue
            if (who, amount) in seen:
                continue
            seen.add((who, amount))
            wins = re.match(r"(\d+) \((.*)\)$", amount)  # "8 (2009, 2010)"
            if wins:
                amount = wins[1]
            detail = " · ".join(
                _clean(cells[i]) for i in extra if i is not None and i < len(cells) and cells[i]
            )
            if wins:
                detail = wins[2]
            rows.append({"name": who, "value": amount, **({"detail": detail} if detail else {})})
        if rows:
            break  # the first table that fits holds the top of the list
    return _places(_tidy(rows, spec["kind"])[:ROWS])


def from_winners(tables: list[dict], spec: dict) -> list[dict]:
    """Count gold, silver and bronze per player from a table of winners."""
    for table in tables:
        if not re.search(spec["heading"], table["headings"]):
            continue
        columns = [_column(table["columns"], f"^{medal}") for medal in ("Gold", "Silver", "Bronze")]
        if None in columns:
            continue
        counts: dict[str, list[int]] = {}
        counted = set()  # a year spread over two rows repeats its winners
        for cells, links in zip(table["rows"], table["links"]):
            for medal, column in enumerate(columns):
                if column < len(links) and links[column]:
                    player = _clean(links[column][0])  # the first link names the player
                    if (cells[0], medal, player) not in counted:
                        counted.add((cells[0], medal, player))
                        counts.setdefault(player, [0, 0, 0])[medal] += 1
        best = sorted(counts, key=lambda n: ([-c for c in counts[n]], n))
        return _places(
            [
                {
                    "name": n,
                    "value": str(counts[n][0]),
                    "detail": f"{counts[n][1]} silver · {counts[n][2]} bronze",
                }
                for n in best
                if counts[n][0]
            ][:ROWS]
        )
    return []


def _page(title: str) -> list[dict]:
    url = (
        "https://en.wikipedia.org/w/api.php?action=parse&prop=text&format=json"
        "&formatversion=2&redirects=1&page=" + urllib.parse.quote(title)
    )
    answer = _get(url)
    time.sleep(5)
    return read_tables(answer["parse"]["text"]) if "parse" in answer else []


def extract(tables: list[dict], spec: dict) -> list[dict]:
    reader = from_winners if spec["kind"] == "winners" else from_tables
    return reader(tables, spec)


def build(fetch=_page) -> dict:
    old = {r["id"]: r for r in load()["lists"]}
    pages: dict[str, list[dict]] = {}
    lists = []
    for spec in LISTS:
        if spec["page"] not in pages:
            try:
                pages[spec["page"]] = fetch(spec["page"])
            except Exception as error:  # keep what we had
                logger.warning("Could not read %s: %s", spec["page"], type(error).__name__)
                pages[spec["page"]] = []
        rows = extract(pages[spec["page"]], spec)
        if len(rows) < 3:  # the page changed, or there is no such table
            if spec["id"] in old:
                lists.append(old[spec["id"]])
            continue
        entry = {
            "id": spec["id"], "sport": spec["sport"], "group": spec["group"],
            "title": spec["title"], "rows": rows,
            "url": "https://en.wikipedia.org/wiki/" + urllib.parse.quote(spec["page"]),
        }
        if spec["kind"] == "icc":
            date = as_of(pages[spec["page"]], spec["heading"])
            entry.update(source="ICC", url=ICC_URL, as_of=date)
        lists.append(entry)
    return {"updated": datetime.now(timezone.utc).date().isoformat(), "lists": lists}


def _saved_path() -> Path:
    return Path(os.environ.get("DB_PATH") or "subscribers.db").parent / "sports.json"


def load() -> dict:
    """The newest copy: the server's own, or the one that came with the code."""
    path = _saved_path() if _saved_path().exists() else BUNDLED
    try:
        return json.loads(path.read_text("utf-8"))
    except (OSError, ValueError):
        return {"updated": "", "lists": []}


def everything() -> list[dict]:
    """Every sports list, in the same shape as the country rankings."""
    shared = {"category": "Sports", "unit": "text", "method": "", "ours": False}
    records = [{**shared, "source": "Wikipedia", **item} for item in load()["lists"]]
    picks = json.loads(PICKS.read_text("utf-8"))
    greats = [
        {
            **shared, "ours": True, "source": "", "method": picks["method"],
            "id": re.sub(r"[^a-z0-9]+", "-", f"{sport} {group} {title} greats".lower()).strip("-"),
            "sport": sport, "group": group, "title": f"Greatest {title.lower()}",
            "rows": [{"name": name, "value": ""} for name in names],
        }
        for sport, group, title, names in picks["lists"]
    ]
    # ICC's current rankings come first in each format.
    return sorted([*greats, *records], key=lambda item: item["source"] != "ICC")


def refresh_if_old() -> bool:
    updated = load()["updated"]
    today = datetime.now(timezone.utc).date()
    if updated and (today - datetime.fromisoformat(updated).date()).days < MAX_AGE_DAYS:
        return False
    save(build(), _saved_path())
    return True


if __name__ == "__main__":
    data = build()
    save(data, BUNDLED)
    done = {r["id"] for r in data["lists"]}
    for r in data["lists"]:
        top = "; ".join(f"{x['name']} {x['value']}" for x in r["rows"][:3])
        print(f"{r['id']} ({len(r['rows'])}): {top}")
    print("MISSING:", [spec["id"] for spec in LISTS if spec["id"] not in done])
