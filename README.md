# Rival page store

One place that holds every Walmart and Target page we are watching. Each link sits next to a saved
copy of its page. A page that won't load keeps its row and is marked **FAILED** with the reason.

## The 40 links

**[See all 40 links and their copies from 16 November 2026](store/capture-2026-11-16/README.md)**

4 links have a saved copy. The other 36 are marked **FAILED**, because the copies we were given for them show
different products. [Why the links and copies won't pair](specs/001-rival-page-store/research.md). No live
run has been added yet.

## What is here

| Path | What it holds |
|---|---|
| `store/<snapshot>/README.md` | The table to read: every link, its status and its saved copy |
| `store/<snapshot>/index.csv` | The same rows for later stages to read |
| `store/<snapshot>/pages/` | The page copies, exactly as received |
| `prompts/page_fetcher.md` | The Claude Code prompt for the page fetcher |
| `data/` | The links list and the supplied copies, as received |
| `specs/`, `.specify/` | [Spec Kit](https://github.github.io/spec-kit/) documents: principles, spec, plan and tasks |
| `page_store/` | The fetcher: Firecrawl to load pages, Tenacity to retry rate limits |

Every run gets its own dated folder, so a new fetch never overwrites an older capture.

## Run it

You need [uv](https://docs.astral.sh/uv/). Run these from the project folder.

1. Copy `.env.example` to `.env` and put your key after `FIRECRAWL_API_KEY=`. Git ignores `.env`.
   The name `FIRECRAWL_KEY` works too.
2. Try the first 5 links: `uv run python -m page_store.fetch_all data/links.csv --limit 5`
3. Run them all: `uv run python -m page_store.fetch_all data/links.csv`

You will see each page as it is fetched, each wait, and a final count of links given against rows
in the store. Failed links are listed with the command that tries only those again.

To keep a live run, commit its new folder in `store/`.

Run the tests with `uv run pytest`. To rebuild the November folder, delete it and run
`uv run python -m page_store.import_copies data/links.csv data/saved_copies_2026-11-16.json`.

## Wait choice

Only rate limits (429) are retried: at most 5 tries, waiting 2, 4, 8, then 16 seconds, with a cap of
30 seconds. The settings are at the top of `page_store/fetcher.py`. Any other error is marked
as failed at once.

## Spec Kit

Start the next stage in Claude Code from this folder: `/speckit-specify`, then `/speckit-plan`,
`/speckit-tasks`, `/speckit-implement` and `/speckit-converge`.

## Rule for later stages

Use only rows where `status` is `saved`. Treat every `failed` row as a hold.
