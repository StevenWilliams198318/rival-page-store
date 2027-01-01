# Page fetcher prompt

Paste this into Claude Code from the root of this repo.

---

Show me your plan before you write any code.

Build a page fetcher in Python that saves a copy of every rival page in our links list.
Later stages decide whether to match a price using only these copies, so a missing row or a
wrong page can cost us real money.

**Input.** A CSV of Walmart and Target links, one per row. Read the file first and tell me which
column holds the rival link. Do not guess from the column name alone. Use `link_id` to name each row.

**Fetch.** Use Firecrawl to get each page as markdown. Ask for a fresh page, not Firecrawl's
cached copy (`max_age=0`). Keep the full page, not just the main content, because pack size,
member-only and stock wording may sit outside it. Read the key from `FIRECRAWL_API_KEY`. Never
print it, write it to a file or commit it.

**Retry.** Wrap every scrape in a Tenacity retry that only acts on rate limits (429). Retry at
most 4 times after the first try, waiting 2, 8, 16, then 24 seconds, and never more than 30. Any other
error is recorded as a failure straight away. If the key is rejected or the credits run out, stop
fetching, but still record every remaining link as failed.

**Save.** Put each link next to its saved copy in one index, using `link_id` to
name the row. Only ever pair a link with a page that has the same retailer and the same item
number: a matching `link_id` or product name is not proof. Save the page text exactly as received: no trimming, summarising or
tidying, because quotes are later checked against it word for word. Start a new dated folder for
each run. Only a rerun of failed links may change an existing folder, and only its failed rows.

**Failures.** Every link gets a row, whatever happens. If a page won't load, mark it `failed` with
the reason. These also count as failed, even though something loaded: an error status from the
rival's site, an empty page, a robot check, a page for a different item number,
and a page whose title is for an unrelated product. Never fill a gap with an older copy, another
page or made-up content.

**Do not** judge prices or call match or hold. That is a later stage.

**Test** the retries, error pages and pairing with a fake Firecrawl client, so the tests use no credits.

**Final check.** Print each page as it is fetched, and each wait. At the end, compare the number of
links given with the number of rows in the store, list every failed link with its reason, and give
me one command that tries only the failed ones again.

**Done when** the two numbers are equal, every `saved` row has a file, every `failed` row has a
reason, and the tests pass. Try 5 links first and show me the result before running them all. Show
me how to run it myself so I can watch the output.
