"""Read the saved pages with a free model, check every answer, and write the price fields table.

    uv run python -m price_table.extract --files target-15398203.md walmart-917346082.md
    uv run python -m price_table.extract
    uv run python -m price_table.extract --flagged-only
"""
import argparse
import csv
import os
import random
import sys
import time
from pathlib import Path

import httpx
from dotenv import load_dotenv

from page_store.fetcher import page_problem

from .checks import check, title
from .models import LONGEST_ANSWER_SECONDS, SERVICES, AllStopped, Batch, Reader
from .pages import Page, load_pages

BATCH_SIZE = 5
ROWS_TO_SPOT_CHECK = 5
FACTS = ["price", "price_quote", "in_stock", "in_stock_quote", "pack_size", "pack_size_quote",
         "members_only", "members_only_quote"]
FIELDS = ["file_name", *FACTS, "status", "flags", "provider", "model", "product", "rival",
          "item_number", "url", "copy_label", "captured_at"]


def blank_row(page: Page, flags: str, provider: str = "", model: str = "") -> dict:
    return {**dict.fromkeys(FACTS, ""), "file_name": page.file_name, "status": "failed", "flags": flags,
            "provider": provider, "model": model, "product": title(page), "rival": page.rival,
            "item_number": page.item_number, "url": page.url, "copy_label": page.copy_label,
            "captured_at": page.captured_at}


def rows_from(pages: list[Page], batch: Batch, provider: str, model: str) -> list[dict]:
    """One row per page sent, whatever came back."""
    rows = []
    for page in pages:
        answers = [a for a in batch.pages if a.file_name == page.file_name]
        if len(answers) != 1:
            why = "the model left this page out" if not answers else "the model answered twice for this page"
            rows.append(blank_row(page, why, provider, model))
            continue
        facts, flags = check(page, answers[0])
        row = blank_row(page, "; ".join(flags), provider, model) | facts
        row["status"] = "check" if flags else "ok"
        rows.append(row)
    return rows


class Table:
    def __init__(self, folder: Path, pages_folder: Path, order: list[str]):
        self.folder, self.pages_folder, self.order = folder, pages_folder, order
        self.rows: dict[str, dict] = {}
        if (folder / "price_fields.csv").exists():
            with open(folder / "price_fields.csv", newline="", encoding="utf-8") as f:
                self.rows = {r["file_name"]: r for r in csv.DictReader(f)}

    def put(self, row: dict) -> None:
        old = self.rows.get(row["file_name"])
        if old and old["status"] != "failed" and row["status"] == "failed":
            return  # a failed second look must not wipe facts we already proved
        self.rows[row["file_name"]] = row

    def save(self) -> None:
        self.folder.mkdir(parents=True, exist_ok=True)
        rows = [self.rows[name] for name in self.order if name in self.rows]
        # Write beside the table, then swap, so stopping the run can't leave half a table.
        draft = self.folder / "price_fields.csv.tmp"
        with open(draft, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, FIELDS)
            writer.writeheader()
            writer.writerows(rows)
        draft.replace(self.folder / "price_fields.csv")
        (self.folder / "README.md").write_text(self._readme(rows), encoding="utf-8")

    def _readme(self, rows: list[dict]) -> str:
        def cell(text):
            return str(text).replace("|", "\\|").replace("<", "&lt;")

        def fact(row, name):
            if not row[name]:
                return "blank"
            value = f"${float(row[name]):,.2f}" if name == "price" else row[name]
            return f"**{value}**<br>\"{cell(row[name + '_quote'])}\""

        link = Path(os.path.relpath(self.pages_folder / "pages", self.folder)).as_posix()
        count = {s: sum(r["status"] == s for r in rows) for s in ("ok", "check", "failed")}
        lines = ["# Price fields table", "",
                 f"{len(rows)} saved pages: {count['ok']} ok, {count['check']} to check, {count['failed']} failed. "
                 "Every quote is a line in the saved page beside it. The same rows are in "
                 "[price_fields.csv](price_fields.csv).", "",
                 "**Price** is what any shopper pays for the whole pack. **Members only** is \"yes\" when the page "
                 "also shows a members-only price; its quote is that price.", "",
                 "| Saved page | Product | Price | In stock | Pack size | Members only | Status | Read by |",
                 "|---|---|---|---|---|---|---|---|"]
        for r in rows:
            status = r["status"] if r["status"] == "ok" else f"**{r['status']}**<br>{cell(r['flags'])}"
            lines.append(f"| [{r['file_name']}]({link}/{r['file_name']}) | {cell(r['product'])} | "
                         + " | ".join(fact(r, n) for n in ("price", "in_stock", "pack_size", "members_only"))
                         + f" | {status} | {cell(r['provider'])}<br>{cell(r['model'])} |")
        return "\n".join(lines) + "\n"


def show(row: dict) -> None:
    print(f"   {row['status']:6} {row['file_name']}  {row['product'][:60]}")
    if row["status"] != "failed":
        for name in ("price", "in_stock", "pack_size", "members_only"):
            print(f"            {name:13}{row[name] or '(blank)':10} {row[name + '_quote']!r}")
    for flag in filter(None, row["flags"].split("; ")):
        print(f"            ! {flag}")


def run(args, client, sleep=time.sleep, keys=os.environ) -> int:
    everything = load_pages(args.pages)
    pages = everything
    if args.files:
        by_name = {p.file_name: p for p in everything}
        names = list(dict.fromkeys(Path(f).name for f in args.files))
        if missing := [n for n in names if n not in by_name]:
            sys.exit(f"Not in {args.pages}: {', '.join(missing)}")
        pages = [by_name[n] for n in names]
        # A trial never touches the real table, so each service can be tried on the same pages.
        table = Table(args.out / "test-runs" / (args.provider or "all-services"), args.pages, names)
        table.rows = {}
    else:
        folder = args.out / args.pages.name.replace("copies-", "capture-")
        table = Table(folder, args.pages, [p.file_name for p in pages])
        if args.fresh:
            table.rows = {}

    def wanted(page: Page) -> bool:
        old = table.rows.get(page.file_name)
        if args.flagged_only:
            return old is None or old["status"] != "ok"
        return old is None or old["status"] == "failed"

    to_read = []
    for page in pages:
        if problem := page_problem(page.text):
            table.put(blank_row(page, problem))
        elif wanted(page):
            to_read.append(page)
    kept = len(pages) - len(to_read) - sum(bool(page_problem(p.text)) for p in pages)
    if kept:
        print(f"{kept} pages are already in the table and won't be read again (use --fresh to start over)")

    services = [s for s in SERVICES if args.provider in (None, s.name)]
    stopped = ""
    if to_read:
        reader = Reader(client, services, sleep, keys)
        for start in range(0, len(to_read), BATCH_SIZE):
            batch = to_read[start:start + BATCH_SIZE]
            if not stopped:
                using = reader.left[0][0] if reader.left else None
                print(f"[{start + 1}-{start + len(batch)} of {len(to_read)}] "
                      + (f"{using.name} ({using.model}), waiting up to {LONGEST_ANSWER_SECONDS}s" if using else "no service to ask"), flush=True)
                try:
                    began = time.monotonic()
                    answer, service = reader.read(batch)
                    print(f"      answered by {service.name} after {time.monotonic() - began:.0f}s")
                    for row in rows_from(batch, answer, service.name, service.model):
                        table.put(row)
                        show(row)
                except AllStopped as error:
                    stopped = f"not read, every service stopped ({error})"
            if stopped:
                for page in batch:
                    table.put(blank_row(page, stopped))
            table.save()  # after every batch, so an interrupted run keeps what it has
    table.save()

    rows = [table.rows[p.file_name] for p in pages if p.file_name in table.rows]
    count = {s: [r for r in rows if r["status"] == s] for s in ("ok", "check", "failed")}
    print(f"\n{len(pages)} pages given, {len(rows)} rows in {table.folder / 'price_fields.csv'}: "
          + ", ".join(f"{len(v)} {k}" for k, v in count.items()))
    for r in count["check"] + count["failed"]:
        print(f"  {r['status'].upper():6} {r['file_name']}: {r['flags']}")
    readable = count["ok"] + count["check"]
    if not args.files and readable:
        print("Compare these random rows with their pages by hand:")
        for r in random.sample(readable, min(ROWS_TO_SPOT_CHECK, len(readable))):
            print(f"  {args.pages / 'pages' / r['file_name']}")
    if stopped:
        print(f"\nSTOPPED EARLY: {stopped}\nRun the same command again later. Pages already read are kept.")
    return 0 if len(rows) == len(pages) and not stopped else 1


def parse(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--files", nargs="+", metavar="FILE", help="only these pages, as a trial run")
    parser.add_argument("--provider", choices=[s.name for s in SERVICES], help="use only this service")
    parser.add_argument("--flagged-only", action="store_true", help="read only the check and failed rows again")
    parser.add_argument("--fresh", action="store_true", help="read every page again")
    parser.add_argument("--pages", type=Path, default=Path("store/copies-2026-11-16"))
    parser.add_argument("--out", type=Path, default=Path("price_table"))
    args = parser.parse_args(argv)
    if args.flagged_only and (args.fresh or args.files):
        parser.error("--flagged-only can't be combined with --fresh or --files")
    return args


def main() -> int:
    args = parse()
    load_dotenv()
    # Only connecting is retried here. Everything else goes through the rules in models.py.
    timeout = httpx.Timeout(LONGEST_ANSWER_SECONDS, connect=10)
    try:
        with httpx.Client(timeout=timeout, transport=httpx.HTTPTransport(retries=3)) as client:
            return run(args, client)
    except KeyboardInterrupt:
        print("\nStopped by you. Finished batches of a full run are kept: run the same command to carry on.")
        return 130


if __name__ == "__main__":
    sys.exit(main())
