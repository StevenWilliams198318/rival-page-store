"""Read the rival links list. Every row comes back, including unusable ones."""
import csv
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse

RIVALS = {"walmart.com": "walmart", "target.com": "target"}


@dataclass
class Link:
    row: int  # 1-based position in the links list; the key for this link in the store
    url: str
    rival: str  # "walmart", "target" or "" when the URL belongs to neither


def rival_of(url: str) -> str:
    host = (urlparse(url).hostname or "").lower()
    for domain, name in RIVALS.items():
        if host == domain or host.endswith("." + domain):
            return name
    return ""


def find_url_column(rows: list[dict], columns: list[str]) -> str:
    """The one column that holds Walmart and Target links. Refuses to guess between several."""
    found = [c for c in columns if any(rival_of((r[c] or "").strip()) for r in rows)]
    if len(found) != 1:
        raise ValueError(f"Expected one column of rival links, found {found}. Pass --url-column.")
    return found[0]


def read_links(path: Path, url_column: str | None = None) -> list[Link]:
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        rows, columns = list(reader), list(reader.fieldnames or [])
    if url_column is None:
        url_column = find_url_column(rows, columns)
    elif url_column not in columns:
        raise ValueError(f"No column {url_column!r}. Columns are: {columns}")
    links = []
    for number, row in enumerate(rows, start=1):
        url = (row[url_column] or "").strip()
        links.append(Link(number, url, rival_of(url)))
    return links
