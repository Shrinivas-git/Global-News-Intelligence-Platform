"""Read the tables of a rendered Wikipedia page, with the headings above each."""

import re
from html.parser import HTMLParser

SKIP = {"style", "script", "sup"}  # footnote marks and styling
VOID = {"br", "img", "hr", "input", "meta", "link", "wbr", "source"}


class _Reader(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.tables: list[dict] = []
        self.headings: dict[int, str] = {}
        self.heading: int = 0
        self.text: list[str] = []
        self.table: dict | None = None
        self.depth = 0  # tables inside tables
        self.cell: dict | None = None
        self.skipping: list[str] = []
        self.link: list[str] | None = None  # text of the link being read

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        hidden = "display:none" in (attrs.get("style") or "").replace(" ", "")
        if self.skipping:
            if tag == self.skipping[0]:
                self.skipping.append(tag)
        elif tag in SKIP or (hidden and tag not in VOID):
            self.skipping = [tag]
        elif re.fullmatch("h[2-5]", tag):
            self.heading, self.text = int(tag[1]), []
        elif tag == "table":
            self.depth += 1
            if self.depth == 1 and "wikitable" in (attrs.get("class") or ""):
                path = [self.headings[k] for k in sorted(self.headings)]
                self.table = {"headings": " > ".join(path), "rows": []}
        elif self.table is not None and self.depth == 1:
            if tag == "tr":
                self.table["rows"].append([])
            elif tag in ("td", "th") and self.table["rows"]:
                span = lambda key: int(re.sub(r"\D", "", attrs.get(key) or "") or 1)
                self.cell = {
                    "text": "", "links": [], "head": tag == "th",
                    "down": span("rowspan"), "across": span("colspan"),
                }
                self.table["rows"][-1].append(self.cell)
        if tag == "a" and self.cell is not None and not self.skipping:
            self.link = []
        if tag in ("br", "li") and self.cell is not None and not self.skipping:
            self.cell["text"] += " "

    def handle_endtag(self, tag):
        if self.skipping:
            if tag == self.skipping[0]:
                self.skipping.pop()
        elif tag == "a" and self.link is not None:
            text = " ".join("".join(self.link).split())
            if text and self.cell is not None:
                self.cell["links"].append(text)
            self.link = None
        elif self.heading and tag == f"h{self.heading}":
            self.headings = {k: v for k, v in self.headings.items() if k < self.heading}
            self.headings[self.heading] = " ".join("".join(self.text).split())
            self.heading = 0
        elif tag == "table":
            if self.depth == 1 and self.table is not None:
                self.tables.append(self.table)
                self.table = None
            self.depth -= 1
        elif tag in ("td", "th") and self.depth == 1:
            self.cell = None

    def handle_data(self, data):
        if self.skipping:
            return
        if self.heading:
            self.text.append(data)
        elif self.cell is not None:
            self.cell["text"] += data
            if self.link is not None:
                self.link.append(data)


def _grid(rows: list[list[dict]]) -> list[list[tuple[str, list[str]]]]:
    """Repeat cells that cover several rows or columns, so columns line up."""
    grid = []
    waiting: dict[int, tuple] = {}  # column: (rows left, cell)
    for row in rows:
        line: list = []
        cells = iter(row)
        while True:
            column = len(line)
            if column in waiting:
                left, text = waiting.pop(column)
                line.append(text)
                if left > 1:
                    waiting[column] = (left - 1, text)
                continue
            cell = next(cells, None)
            if cell is None:
                if any(c > column for c in waiting):
                    line.append(("", []))
                    continue
                break
            text = (" ".join(cell["text"].split()), cell["links"])
            for _ in range(cell["across"]):
                if cell["down"] > 1:
                    waiting[len(line)] = (cell["down"] - 1, text)
                line.append(text)
        grid.append(line)
    return grid


def read_tables(html: str) -> list[dict]:
    """[{headings, columns, rows, links}] for each data table on the page."""
    reader = _Reader()
    reader.feed(html)
    tables = []
    for table in reader.tables:
        rows = [row for row in table["rows"] if row]
        top = 0  # header rows come first and hold only header cells
        while top < len(rows) and all(cell["head"] for cell in rows[top]):
            top += 1
        grid = _grid(rows)
        if not top or top >= len(grid):
            continue
        width = max(len(row) for row in grid[:top])
        columns = []
        for i in range(width):
            parts = dict.fromkeys(
                row[i][0] for row in grid[:top] if i < len(row) and row[i][0]
            )
            columns.append(" ".join(parts))
        tables.append(
            {
                "headings": table["headings"],
                "columns": columns,
                "rows": [[cell[0] for cell in row] for row in grid[top:]],
                "links": [[cell[1] for cell in row] for row in grid[top:]],
            }
        )
    return tables
