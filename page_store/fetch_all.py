"""python -m page_store.fetch_all data/links.csv --url-column "<column>" [--limit 5]"""
import argparse
import sys
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv
from firecrawl import Firecrawl

from .fetcher import fetch_page
from .links import read_links
from .store import Snapshot


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("links", type=Path)
    parser.add_argument("--url-column", required=True)
    parser.add_argument("--store", type=Path, default=Path("store"))
    parser.add_argument("--limit", type=int, help="only the first N links, for a trial run")
    args = parser.parse_args()

    load_dotenv()
    links = read_links(args.links, args.url_column)[: args.limit]
    # The SDK has its own retries; switch them off so Tenacity is the only retry policy.
    client = Firecrawl(max_retries=1, timeout=90)
    now = datetime.now(timezone.utc)
    snapshot = Snapshot(args.store / f"live-{now:%Y%m%dT%H%M%SZ}", f"Live fetch, {now:%Y-%m-%d %H:%M} UTC")
    for link in links:
        result = fetch_page(client, link.url)
        snapshot.add(link, result)
        print(f"{link.row:>3} {result.status:<6} {link.url} {result.reason}", flush=True)

    if len(snapshot.rows) != len(links):
        print("ERROR: the store does not hold every link", file=sys.stderr)
        return 1
    print(f"{len(snapshot.rows)} links in {snapshot.folder}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
