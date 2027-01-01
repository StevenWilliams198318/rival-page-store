# Implementation Plan: Rival Page Store

**Branch**: `main` | **Date**: 2026-12-31 | **Spec**: [spec.md](./spec.md)

## Summary

A small command-line tool fetches each link with Firecrawl, retries rate limits with Tenacity, and writes a
dated folder holding an index and the page copies. A second command loads the supplied November copies,
pairing them by retailer and item number. See [research.md](./research.md) for why.

## Technical Context

**Language/Version**: Python 3.11+, run with uv

**Primary Dependencies**: firecrawl-py, tenacity, python-dotenv

**Storage**: Files in `store/`, committed to GitHub

**Testing**: pytest, with a fake Firecrawl client

**Target Platform**: The analyst's own computer

**Project Type**: CLI

**Performance Goals**: None. Links are fetched one at a time to stay under rate limits.

**Constraints**: Key only in the environment; copies stored byte for byte

**Scale/Scope**: 40 links per run

## Constitution Check

| Principle | How the design meets it |
|---|---|
| I. Never a wrong match | Failed rows are holds; error pages and wrong items are never "saved" |
| II. No link goes missing | One row per link, even when a run stops early; final count check |
| III. Saved pages are evidence | Copies are written unchanged with a SHA-256; each run has a new folder |
| IV. Prove which product a page shows | `import_copies.py` pairs, and `fetcher.py` checks where a link landed and what the page sells |
| V. Keys stay out of the repo | `.env` is git-ignored; `.env.example` holds names only |

## Project Structure

```text
page_store/
├── links.py           # reads the links list; retailer and item number
├── fetcher.py         # fetches one page; wait settings; error-page checks
├── store.py           # writes a snapshot: index.csv, README.md, pages/
├── fetch_all.py       # command: fetch all links, or rerun failures
└── import_copies.py   # command: pair and load supplied copies
tests/test_store.py
data/                  # links.csv and the supplied copies, as received
store/<snapshot>/      # output
```

**Structure Decision**: One package. The columns of `index.csv` are the contract for later stages and are
described in [data-model.md](./data-model.md). How to run it is in the root README.
