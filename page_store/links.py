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
    source: dict  # the original CSV row, untouched


def rival_of(url: str) -> str:
    host = (urlparse(url).hostname or "").lower()
    for domain, name in RIVALS.items():
        if host == domain or host.endswith("." + domain):
            return name
    return ""


def read_links(path: Path, url_column: str) -> list[Link]:
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        if url_column not in (reader.fieldnames or []):
            raise ValueError(f"No column {url_column!r}. Columns are: {reader.fieldnames}")
        links = []
        for number, row in enumerate(reader, start=1):
            url = (row[url_column] or "").strip()
            links.append(Link(number, url, rival_of(url), row))
        return links
