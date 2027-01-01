"""The saved pages as files, one per page, named by retailer and item number.

    uv run python -m price_table.pages data/saved_copies_2026-11-16.json

This writes the folder once. The pages are evidence, so nothing here ever changes them afterwards.
"""
import argparse
import csv
import hashlib
import json
import sys
from dataclasses import dataclass
from pathlib import Path

from page_store.links import item_id, rival_of

FIELDS = ["file_name", "rival", "item_number", "url", "copy_label", "captured_at", "sha256"]


@dataclass(frozen=True)
class Page:
    file_name: str
    text: str
    rival: str
    item_number: str
    url: str
    copy_label: str  # the RL- number on the copy. NEVER join on it: most point to another product
    captured_at: str


def write_pages(copies: list[dict], folder: Path) -> int:
    rows, files = [], {}
    for copy in copies:
        url = copy["rival_url"]
        rival, number = rival_of(url), item_id(url)
        if not rival or not number:
            raise ValueError(f"No retailer and item number in {url!r}")
        name = f"{rival}-{number}.md"
        if name in files:
            raise ValueError(f"Two copies are both {name}")
        files[name] = copy["page_markdown"].encode("utf-8")
        rows.append({"file_name": name, "rival": rival, "item_number": number, "url": url,
                     "copy_label": copy["link_id"], "captured_at": copy["captured_at"],
                     "sha256": hashlib.sha256(files[name]).hexdigest()})
    (folder / "pages").mkdir(parents=True, exist_ok=False)
    for name, data in files.items():
        (folder / "pages" / name).write_bytes(data)
    with open(folder / "index.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    return len(rows)


def load_pages(folder: Path) -> list[Page]:
    with open(folder / "index.csv", newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    pages = []
    for row in rows:
        data = (folder / "pages" / row["file_name"]).read_bytes()
        if hashlib.sha256(data).hexdigest() != row.pop("sha256"):
            raise ValueError(f"{row['file_name']} has changed since it was saved, so it can't be used as evidence")
        pages.append(Page(text=data.decode("utf-8"), **row))
    return pages


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("copies", type=Path)
    parser.add_argument("--store", type=Path, default=Path("store"))
    args = parser.parse_args()
    copies = json.loads(args.copies.read_text(encoding="utf-8"))
    day = min(c["captured_at"] for c in copies)[:10]
    folder = args.store / f"copies-{day}"
    print(f"{len(copies)} copies given, {write_pages(copies, folder)} pages written to {folder}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
