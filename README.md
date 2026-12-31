# Rival page store

One place that holds every Walmart and Target page we are watching. Each link sits next to a saved
copy of its page. A page that won't load keeps its row and is marked **FAILED** with the reason.

**Status:** the fetcher is ready. No pages are in the store yet.

## What is here

| Path | What it holds |
|---|---|
| `store/<snapshot>/README.md` | The table to read: every link, its status and its saved copy |
| `store/<snapshot>/index.csv` | The same rows for later stages to read |
| `store/<snapshot>/pages/` | The page copies, exactly as received |
| `prompts/page_fetcher.md` | The Claude Code prompt for the page fetcher |
| `page_store/` | The fetcher: Firecrawl to load pages, Tenacity to retry rate limits |

Every run gets its own dated folder, so a new fetch never overwrites an older capture.

## Run it

You need [uv](https://docs.astral.sh/uv/). Run these from the project folder.

1. Copy `.env.example` to `.env` and put your key after `FIRECRAWL_KEY=`. Git ignores `.env`.
2. Try the first 5 links: `uv run python -m page_store.fetch_all data/links.csv --limit 5`
3. Run them all: `uv run python -m page_store.fetch_all data/links.csv`

You will see each page as it is fetched, each wait, and a final count of links given against rows
in the store. Failed links are listed with the command that tries only those again.

Run the tests with `uv run pytest`.

## Wait choice

Only rate limits (429) are retried: at most 5 tries, waiting 2, 4, 8, then 16 seconds, with a cap of
30 seconds. The settings are at the top of `page_store/fetcher.py`. Any other error is marked
as failed at once.

## Rule for later stages

Use only rows where `status` is `saved`. Treat every `failed` row as a hold.
