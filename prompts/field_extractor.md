# Field extractor prompt

Paste this into Claude Code from the root of this repo.

---

Show me your plan before you write any code. Follow `specs/002-price-fields-table/`.

Build a field extractor in Python that turns our 40 saved rival pages into one table. Each row is one page, and a
column says exactly which file it came from. We use this table to decide whether to match a rival's price, so a
blank is fine but a wrong fact can cost us real money.

**Input.** The 40 copies in `data/saved_copies_2026-11-16.json`. First write each one to its own file, unchanged,
named by retailer and item number. Don't match them to our links list by `link_id`: the numbers don't agree.

**Fields.** For every page give the price, whether it is in stock, the pack size and whether it shows a
members-only price. Each needs a quote: one complete line copied word for word from that page. The price is
what anyone can pay today for the whole pack. It is never a members-only price, an old "Was" or "reg" price,
a saving or a price each.

**Models.** Send 5 pages in each request, with the instructions in `prompts/read_page.md`. Use one Pydantic form for
every model, so every answer has the same boxes. Keep the models in one ordered list, so I can change it in one place:

| Order | Service | Model | Key in `.env` |
|---|---|---|---|
| 1 | OpenRouter | `z-ai/glm-5.3:free` | `OPENROUTER_KEY`, or `OPENROUTER_SECOND_KEY` if the first is rejected |
| 2 | Groq | `openai/gpt-oss-120b` | `GROQ_KEY` |
| 3 | NVIDIA | `nvidia/nemotron-3.5-super-vl-120b-a12b` | `NVIDIA_KEY` |
| 4 | Z.ai | `glm-4.7-flash` | `ZAI_KEY` |

Ask the first three for strict structured output. Z.ai doesn't offer that, so ask it for JSON and put the form in the
instructions. Skip a service that has no key, and say so. Never print a key, write it to a file or commit it.

**Switching.** Start with the first service. For a short rate limit, wait and try again. Move to the next service when
the daily limit is used up, the limit won't clear, no full answer comes within 90 seconds, the key is rejected, the model is gone or down, or it can't fill
in the form after a second try. Then:
- Send the batch that failed to the next service, and stay there for the rest of the run.
- Keep every page already done. Save after each batch, so nothing is read twice.
- Print which service stopped, why, and which one took over.
- Record the service and model beside every row.
- If every service fails, mark the pages left as failed. I can run only those again later.

Don't use the second OpenRouter key to get past a limit. OpenRouter counts the limit across all keys.

Don't switch because a quote or value fails a check. Flag that row instead, so we never shop around for an answer
that passes. Let me choose one service for a run, so I can test each of them.

**Check.** Don't trust any model. Run the same checks on all of them. In Python, check that each quote is a line in
that exact page and that the value agrees with it. If a check fails, leave that fact blank and flag the row with the
reason. Never fill a gap with a guess. Also flag a price that is above the old price, or more than 50% below it.

**Failures.** Every page gets a row. Mark error pages as failed without sending them to the model.

**Do not** compare with Amazon or call match or hold. That is a later stage.

**Test** with fake models, so the tests use no requests. Include every trap in
`specs/002-price-fields-table/fake-deal-traps.md`, each reason to switch, and every service failing.

**Final check.** Compare the number of pages with the number of rows. List every flagged row with its reason, and
name 5 random rows for me to check by hand.

**Done when** there are 40 rows, every quote is found in its own page, and the tests pass. Run 3 pages first and stop,
so I can compare them with the pages before running all 40. Then show me how to run the same 3 pages on each
backup service. Show me how to run it myself.
