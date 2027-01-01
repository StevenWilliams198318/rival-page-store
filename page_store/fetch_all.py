"""Fetch every rival link into the store, then check that none went missing.

    uv run python -m page_store.fetch_all data/links.csv
    uv run python -m page_store.fetch_all --rerun-failed store/live-<date>
"""
import argparse
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv
from firecrawl import Firecrawl
from firecrawl.v2.utils.error_handler import PaymentRequiredError, UnauthorizedError

from .fetcher import Result, fetch_page, never_reached_firecrawl
from .links import read_links
from .store import Snapshot


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("links", type=Path, nargs="?", help="CSV of rival links")
    parser.add_argument("--url-column", help="column holding the rival link, if it can't be found")
    parser.add_argument("--limit", type=int, help="only the first N links, for a trial run")
    parser.add_argument("--rerun-failed", type=Path, metavar="FOLDER",
                        help="try only the failed links of an earlier run again")
    parser.add_argument("--connection-errors-only", action="store_true",
                        help="with --rerun-failed: leave out links the rival site answered, such as 404s")
    parser.add_argument("--store", type=Path, default=Path("store"))
    args = parser.parse_args()
    if bool(args.links) == bool(args.rerun_failed):
        parser.error("give either a links CSV or --rerun-failed FOLDER")
    if args.connection_errors_only and not args.rerun_failed:
        parser.error("--connection-errors-only needs --rerun-failed FOLDER")

    load_dotenv()
    key = os.environ.get("FIRECRAWL_API_KEY") or os.environ.get("FIRECRAWL_KEY")
    if not key:  # without this check the SDK silently falls back to its limited keyless tier
        sys.exit("FIRECRAWL_API_KEY is not set. Copy .env.example to .env and add your key.")
    # The SDK has its own retries; switch them off so Tenacity is the only retry policy.
    client = Firecrawl(api_key=key, max_retries=1, timeout=90)

    if args.rerun_failed:
        snapshot = Snapshot.open(args.rerun_failed)
        links = snapshot.failed_links()
        if args.connection_errors_only:
            unreached = {r["link_id"] for r in snapshot.rows if never_reached_firecrawl(r["reason"])}
            links = [link for link in links if link.link_id in unreached]
        expected = {r["link_id"] for r in snapshot.rows}
    else:
        links = read_links(args.links, args.url_column)[: args.limit]
        expected = {link.link_id for link in links}
        now = datetime.now(timezone.utc)
        snapshot = Snapshot.create(
            args.store / f"live-{now:%Y%m%dT%H%M%SZ}", f"Live fetch, {now:%Y-%m-%d %H:%M} UTC")

    unchecked = sum(not link.product for link in links)
    if unchecked:
        print(f"NOTE: {unchecked} links have no product name, so their pages can't be checked against it")

    stopped = ""
    for count, link in enumerate(links, start=1):
        if stopped:
            snapshot.add(link, Result("failed", stopped))
            continue
        print(f"[{count}/{len(links)}] {link.link_id} {link.url or '(no link)'}", flush=True)
        try:
            result = fetch_page(client, link.url, product=link.product)
        except (UnauthorizedError, PaymentRequiredError) as error:
            # Every later page would fail the same way. Record them all instead of losing them.
            stopped = f"run stopped: {type(error).__name__}"
            print(f"      {stopped}: {error}", file=sys.stderr)
            result = Result("failed", stopped, attempts=1)
        snapshot.add(link, result)
        print(f"      {result.status} {result.reason}", flush=True)

    failed = [r for r in snapshot.rows if r["status"] == "failed"]
    print(f"\n{len(expected)} links given, {len(snapshot.rows)} rows in the store: "
          f"{len(snapshot.rows) - len(failed)} saved, {len(failed)} failed")
    for r in failed:
        print(f"  FAILED {r['link_id']}: {r['url'] or '(no link)'} ({r['reason']})")
    if failed:
        rerun = f"uv run python -m page_store.fetch_all --rerun-failed {snapshot.folder}"
        print(f"Try those again: {rerun}")
        unreached = sum(never_reached_firecrawl(r["reason"]) for r in failed)
        if unreached:
            print(f"Try only the {unreached} that never reached Firecrawl: {rerun} --connection-errors-only")
    missing = expected - {r["link_id"] for r in snapshot.rows}
    if missing:
        print(f"ERROR: rows missing from the store: {sorted(missing)}", file=sys.stderr)
    return 1 if missing or stopped else 0


if __name__ == "__main__":
    sys.exit(main())
