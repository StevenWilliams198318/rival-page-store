# Implementation Plan: Price Fields Table

**Branch**: `002-price-fields-table` | **Date**: 2027-01-01 | **Spec**: [spec.md](./spec.md)

**Status**: Waiting for approval

## Summary

Write the 40 November copies to a folder as page files. Send the 38 readable ones to a free OpenRouter model, 5 at
a time, and ask for four facts with a quoted line each. Python then checks every answer against the saved page
before it goes in the table. See [research.md](./research.md) for the choices.

## Steps

1. Write the 40 copies to `store/copies-2026-11-16/`, unchanged, with an index of their links.
2. Mark error pages as failed without sending them to the model.
3. Send the rest in batches of 5, with the [instructions for the model](../../prompts/read_page.md).
4. Check the shape of each answer with Pydantic, then each quote and value against its page.
5. Write the table, then print the count, the flagged rows and 5 random rows to check.
6. You test 3 pages, we compare them by hand, then you run all 40 and push.

## Technical Context

**Language/Version**: Python 3.11+, run with uv

**Primary Dependencies**: pydantic (the form), httpx (calls OpenRouter), tenacity and python-dotenv (already used)

**Storage**: Files in `store/` and `price_table/`, committed to GitHub

**Testing**: pytest with a fake model, so tests use no requests. An answer sheet for the 38 readable pages, written
by reading them, is compared with the real run

**Target Platform**: The analyst's own computer

**Project Type**: CLI

**Performance Goals**: None

**Constraints**: 50 free requests a day; a full run uses 8 plus any retries. Rate limits are retried with the same
waits as the page fetcher. A rejected key or used-up daily limit stops the run

**Scale/Scope**: 40 pages

## Constitution Check

| Principle | How the design meets it |
|---|---|
| I. Never a wrong match | Facts that fail a check are blank and flagged. This stage never says "match" |
| II. No link goes missing | One row per page, including the 2 error pages; final count check |
| III. Saved pages are evidence | Copies are written byte for byte to a new folder; every quote is checked against them |
| IV. Prove which product a page shows | Rows use the page's own link and item number, never the `RL-` label |
| V. Keys stay out of the repo | `OPENROUTER_API_KEY` is read from `.env`, which Git ignores |

## Project Structure

```text
price_table/
├── pages.py           # writes the 40 copies as files; reads them back
├── model.py           # the Pydantic form, and the call to OpenRouter
├── checks.py          # checks each quote and value against its page
├── extract.py         # command: run pages, write the table, list rows to check
└── capture-2026-11-16/   # output: price_fields.csv and README.md
prompts/field_extractor.md   # the Claude Code prompt that builds this
prompts/read_page.md         # the instructions sent to the model
store/copies-2026-11-16/     # the 40 pages and their index
tests/test_price_table.py
tests/expected_price_fields.csv   # the answer sheet
```

**Structure Decision**: One new package beside `page_store`. The table's columns are the contract for the next stage
and are in [data-model.md](./data-model.md). How to run it is in [quickstart.md](./quickstart.md).
