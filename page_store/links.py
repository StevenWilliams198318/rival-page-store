"""Read the rival links list. Every row comes back, including unusable ones."""
import csv
import re
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse

ITEM_ID = re.compile(r"/ip/(?:[^/]+/)?(\d+)|/A-(\d+)")  # Walmart, Target
PRODUCT_COLUMN = "amazon_product_title"
RIVALS = {"walmart.com": "walmart", "target.com": "target"}


@dataclass
class Link:
    link_id: str  # names this link in the store; it does NOT prove which product a page shows
    url: str
    rival: str  # "walmart", "target" or "" when the URL belongs to neither
    product: str = ""  # what we expect the page to sell; "" means it can\'t be checked


def rival_of(url: str) -> str:
    host = (urlparse(url).hostname or "").lower()
    for domain, name in RIVALS.items():
        if host == domain or host.endswith("." + domain):
            return name
    return ""


def item_id(url: str) -> str:
    """The retailer's own item number. The only safe way to tell if two URLs are one product."""
    found = ITEM_ID.search(urlparse(url).path)
    return (found.group(1) or found.group(2)) if found else ""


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
    if "link_id" not in columns:
        raise ValueError(f"No link_id column. Columns are: {columns}")
    links = []
    for row in rows:
        url = (row[url_column] or "").strip()
        product = (row.get(PRODUCT_COLUMN) or "").strip()
        links.append(Link(row["link_id"].strip(), url, rival_of(url), product))
    ids = [link.link_id for link in links]
    if "" in ids or len(set(ids)) != len(ids):
        raise ValueError("Every row needs its own link_id")
    return links
