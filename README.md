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

```bash
pip install -r requirements.txt
cp .env.example .env        # then put your Firecrawl key in .env
python -m page_store.fetch_all data/links.csv --url-column "<rival link column>" --limit 5
python -m pytest
```

Drop `--limit 5` to fetch them all. The key stays in `.env`, which git ignores.

## Rule for later stages

Use only rows where `status` is `saved`. Treat every `failed` row as a hold.
