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

**Model.** Use the free OpenRouter model `z-ai/glm-5.3:free`. Send 5 pages in each request, with the instructions in
`prompts/read_page.md`. Use a Pydantic form and strict structured output, so every answer has the same boxes. Read
the key from `OPENROUTER_API_KEY` in `.env`. Never print it, write it to a file or commit it. Don't switch to another
model unless I ask.

**Check.** Don't trust the model. In Python, check that each quote is a line in that exact page and that the value
agrees with it. If a check fails, leave that fact blank and flag the row with the reason. Never fill a gap with a
guess. Also flag a price that is above the old price, or more than 50% below it.

**Failures.** Every page gets a row. Mark error pages as failed without sending them to the model.

**Do not** compare with Amazon or call match or hold. That is a later stage.

**Test** with a fake model, so the tests use no requests. Include every trap in
`specs/002-price-fields-table/fake-deal-traps.md`.

**Final check.** Compare the number of pages with the number of rows. List every flagged row with its reason, and
name 5 random rows for me to check by hand.

**Done when** there are 40 rows, every quote is found in its own page, and the tests pass. Run 3 pages first and stop,
so I can compare them with the pages before running all 40. Show me how to run it myself.
