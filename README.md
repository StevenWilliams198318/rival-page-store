# Rival page store and price fields table

One place that holds every Walmart and Target page we are watching. Each link sits next to a saved
copy of its page. A page that won't load keeps its row and is marked **FAILED** with the reason.

## The 40 links

Every link has a row in both tables, with its saved copy or the reason it failed.

| Table | Usable pages | What happened to the rest |
|---|---|---|
| **[Copies from 16 November 2026](store/capture-2026-11-16/README.md)** | 4 | 36 copies are for a different item than our link |
| **[Live run, 1 January 2027](store/live-20270101T105426Z/README.md)** | 0 | 35 not found (404), 2 error pages, 2 connection failures, 1 wrong product |

The failed pages are kept too, so each reason can be checked.
[What we found, and why the links and copies won't pair](specs/001-rival-page-store/research.md).

## The price fields table

**[Open the table](price_table/capture-2026-11-16/README.md)** ([CSV](price_table/capture-2026-11-16/price_fields.csv)):
40 pages, 35 ok, 3 to check, 2 failed. The 2 failed pages are error pages. The 3 to check are more than 50% off.

Reads each saved page and writes down four facts, each with the line that proves it: the price, whether it is in stock,
the pack size, and whether the page shows a members-only price. It uses all 40 copies from 16 November 2026, which are
in [`store/copies-2026-11-16/`](store/copies-2026-11-16/pages) as one file per page.

There are three layers, and code has the final say:

1. **Written rules.** The [instructions](prompts/read_page.md) tell the model what counts as each fact.
2. **A fixed form.** Pydantic refuses any answer that doesn't fit.
3. **Checks in code.** Python checks every quote and value against the saved page. A fact that fails is left blank
   and the row is flagged.

[How to run it](specs/002-price-fields-table/quickstart.md) ·
[Fake deal traps we found](specs/002-price-fields-table/fake-deal-traps.md) ·
[Prompt for Claude Code](prompts/field_extractor.md)

## What is here

| Path | What it holds |
|---|---|
| `store/<snapshot>/README.md` | The table to read: every link, its status and its saved copy |
| `store/<snapshot>/index.csv` | The same rows for later stages to read |
| `store/<snapshot>/pages/` | The page copies, exactly as received |
| `prompts/` | The Claude Code prompts, and the instructions sent to the AI models |
| `data/` | The links list and the supplied copies, as received |
| `specs/`, `.specify/` | [Spec Kit](https://github.github.io/spec-kit/) documents: principles, spec, plan and tasks |
| `page_store/` | The fetcher: Firecrawl to load pages, Tenacity to retry rate limits |
| `price_table/` | The price fields extractor: free AI models to read pages, Python to check every answer |

Every run gets its own dated folder, so a new fetch never overwrites an older capture.

## Run the page fetcher

You need [uv](https://docs.astral.sh/uv/). Run these from the project folder.

1. Copy `.env.example` to `.env` and put your key after `FIRECRAWL_API_KEY=`. Git ignores `.env`.
   The name `FIRECRAWL_KEY` works too.
2. Try the first 5 links: `uv run python -m page_store.fetch_all data/links.csv --limit 5`
3. Run them all: `uv run python -m page_store.fetch_all data/links.csv`

You will see each page as it is fetched, each wait, and a final count of links given against rows
in the store. Failed links are listed with the command that tries only those again.

If your computer couldn't reach Firecrawl for some links, add `--connection-errors-only` to that command. It
skips links the rival's site has already answered, such as pages that no longer exist.

To keep a live run, commit its new folder in `store/`.

Run the tests with `uv run pytest`. To rebuild the November folder, delete it and run
`uv run python -m page_store.import_copies data/links.csv data/saved_copies_2026-11-16.json`.

## Wait choice

Only rate limits (429) are retried: at most 4 retries after the first try, waiting 2, 8, 16, then 24
seconds, with a cap of 30 seconds. A link that is refused every time takes about 50 seconds of waiting.

- **Why wait:** a rate limit means we asked too often, so asking again at once would fail again. A pause
  gives the limit time to clear.
- **Why grow the gap:** a short wait is enough for a brief limit. If we are still refused, a longer gap
  gives the limit more time and sends fewer requests.
- **Why cap it:** one blocked link can't hold up the other 39. These waits stay under the
  cap, and it still applies if they are changed.

A link that is still refused is marked as failed and can be rerun later. Any other error is marked as failed
at once, because waiting won't bring back a missing page. The settings are at the top of
`page_store/fetcher.py`.

## Spec Kit

Start the next stage in Claude Code from this folder: `/speckit-specify`, then `/speckit-plan`,
`/speckit-tasks`, `/speckit-implement` and `/speckit-converge`.

## Rule for later stages

Use only rows where `status` is `saved`. Treat every `failed` row as a hold.
