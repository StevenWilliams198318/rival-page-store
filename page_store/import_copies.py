"""Pair each link with its supplied saved copy, by retailer and item number.

    uv run python -m page_store.import_copies data/links.csv data/saved_copies_2026-11-16.json

A shared link_id is not enough: the two files number different products with the same ids.
"""
import argparse
import json
import sys
from pathlib import Path

from .fetcher import Result, page_problem, product_problem
from .links import item_id, read_links, rival_of
from .store import Snapshot


def key(url: str) -> tuple[str, str]:
    return rival_of(url), item_id(url)


def title(copy: dict) -> str:
    return copy["page_markdown"].strip().splitlines()[0].lstrip("# ")


def pair(link, copies_by_key: dict, copies_by_id: dict) -> tuple[Result, str]:
    copy = copies_by_key.get(key(link.url)) if item_id(link.url) else None
    if copy:
        text = copy["page_markdown"]
        problem = page_problem(text) or product_problem(link.product, text)
        return Result("failed" if problem else "saved", problem, text), copy["captured_at"]
    reason = "no saved copy of this item"
    other = copies_by_id.get(link.link_id)
    if other:
        rival, number = key(other["rival_url"])
        reason += f"; the copy numbered {link.link_id} is {rival} item {number}, \"{title(other)}\""
    return Result("failed", reason), ""


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("links", type=Path)
    parser.add_argument("copies", type=Path)
    parser.add_argument("--store", type=Path, default=Path("store"))
    args = parser.parse_args()

    links = read_links(args.links)
    copies = json.loads(args.copies.read_text(encoding="utf-8"))
    by_key = {key(c["rival_url"]): c for c in copies}
    by_id = {c["link_id"]: c for c in copies}
    if len(by_key) != len(copies) or len(by_id) != len(copies):
        sys.exit("The saved copies repeat an item or a link_id, so pairing would be ambiguous.")

    day = min(c["captured_at"] for c in copies)[:10]
    snapshot = Snapshot.create(args.store / f"capture-{day}", f"Supplied copies, captured {day}")
    for link in links:
        result, captured_at = pair(link, by_key, by_id)
        snapshot.add(link, result, captured_at)
    saved = sum(r["status"] == "saved" for r in snapshot.rows)
    print(f"{len(links)} links given, {len(snapshot.rows)} rows in {snapshot.folder}: "
          f"{saved} saved, {len(links) - saved} failed")
    return 0 if len(snapshot.rows) == len(links) else 1


if __name__ == "__main__":
    sys.exit(main())
