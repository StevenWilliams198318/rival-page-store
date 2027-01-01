# Implementation Plan: Price Fields Table

**Branch**: `002-price-fields-table` | **Date**: 2027-01-01 | **Spec**: [spec.md](./spec.md)

**Status**: Approved on 2027-01-01, with the everyday price in the price column

## Summary

Write the 40 November copies to a folder as page files. Send the 38 readable ones to a free model, 5 at a
time, and ask for four facts with a quoted line each. Start with OpenRouter, and move to Groq, NVIDIA, then Z.ai if a
service can't continue. Python then checks every answer against the saved page before it goes in the
table. See [research.md](./research.md) for the choices.

## Steps

1. Write the 40 copies to `store/copies-2026-11-16/`, unchanged, with an index of their links.
2. Mark error pages as failed without sending them to the model.
3. Send the rest in batches of 5, with the [instructions for the model](../../prompts/read_page.md).
4. Check the shape of each answer with Pydantic, then each quote and value against its page.
5. Save the rows after every batch, with the service and model that read them. If the service can't continue, send
   the failed batch to the next one and stay there.
6. Write the table, then print the count, the flagged rows and 5 random rows to check.
7. You test 3 pages, and the same 3 on each backup you have a key for. We compare them by hand, then you run all 40
   and push.

## When a service can't continue

| What happens | What the run does |
|---|---|
| Short rate limit | Waits and tries again, with the same waits as the page fetcher, or as long as the service asks up to 60 seconds |
| Daily limit used up, or the rate limit won't clear | Moves to the next service |
| No full answer within 90 seconds | Moves to the next service at once, without trying again |
| Key rejected | Tries the second key if there is one, then moves on |
| Model gone or down | Tries once more if it is down, then moves on |
| Answer doesn't fit the form | Asks once more, then moves on |
| A quote or value fails a check | Flags the row. Never switches |
| No key for a service | Skips it and says so |
| No service left | Marks the pages left as failed, to run again later |

## Technical Context

**Language/Version**: Python 3.11+, run with uv

**Primary Dependencies**: pydantic (the form), httpx (calls all four services), tenacity and python-dotenv (already used)

**Storage**: Files in `store/` and `price_table/`, committed to GitHub

**Testing**: pytest with fake models, so tests use no requests. Every row of the table above has a test. An answer sheet for the 38 readable pages, written
by reading them, is compared with the real run

**Target Platform**: The analyst's own computer

**Project Type**: CLI

**Performance Goals**: None

**Constraints**: OpenRouter allows 50 free requests a day; a full run uses 8 plus any retries. Groq allows 8,000 tokens
a minute, so its batches may need to wait

**Scale/Scope**: 40 pages

## Constitution Check

| Principle | How the design meets it |
|---|---|
| I. Never a wrong match | Facts that fail a check are blank and flagged. This stage never says "match" |
| II. No link goes missing | One row per page, including the 2 error pages; final count check |
| III. Saved pages are evidence | Copies are written byte for byte to a new folder; every quote is checked against them |
| IV. Prove which product a page shows | Rows use the page's own link and item number, never the `RL-` label |
| V. Keys stay out of the repo | All keys are read from `.env`, which Git ignores |

## Project Structure

```text
price_table/
├── pages.py           # writes the 40 copies as files; reads them back
├── models.py          # the Pydantic form, the ordered list of services, and when to switch
├── checks.py          # checks each quote and value against its page
├── extract.py         # command: run pages, write the table, list rows to check
├── compare.py         # command: compare a finished table with the answer sheet
└── capture-2026-11-16/   # output: price_fields.csv and README.md
prompts/field_extractor.md   # the Claude Code prompt that builds this
prompts/read_page.md         # the instructions sent to the model
store/copies-2026-11-16/     # the 40 pages and their index
tests/test_price_table.py
tests/expected_price_fields.csv   # the answer sheet
```

**Structure Decision**: One new package beside `page_store`. The table's columns are the contract for the next stage
and are in [data-model.md](./data-model.md). How to run it is in [quickstart.md](./quickstart.md).
