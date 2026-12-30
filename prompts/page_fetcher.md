# Page fetcher prompt

Paste this into Claude Code from the root of this repo.

---

Build a page fetcher in Python that saves a copy of every rival page in our links list.
Later stages decide whether to match a price using only these copies, so a missing row or a
wrong page can cost us real money.

**Input.** A CSV of Walmart and Target links, one per row. Read the file first and tell me which
column holds the rival link. Do not guess from the column name alone.

**Fetch.** Use Firecrawl to get each page as markdown. Ask for a fresh page, not Firecrawl's
cached copy (`max_age=0`). Keep the full page, not just the main content, because pack size,
member-only and stock wording may sit outside it. Read the key from `FIRECRAWL_API_KEY`. Never
print it, write it to a file or commit it.

**Retry.** Use Tenacity. Retry rate limits (429), timeouts and server errors with growing, random
waits, at most 5 tries. Do not retry a page that is simply gone (404). If the key is rejected or
the credits run out, stop the whole run and tell me.

**Save.** Put each link next to its saved copy in one index, using the row number from the links
list to tie them together. Save the page text exactly as received: no trimming, summarising or
tidying, because quotes are later checked against it word for word. Start a new dated folder for
each run and never overwrite an old one.

**Failures.** Every link gets a row, whatever happens. If a page won't load, mark it `failed` with
the reason. These also count as failed, even though something loaded: an error status from the
rival's site, an empty page, and a robot check. Never fill a gap with an older copy, another
page or made-up content.

**Do not** judge prices or call match or hold. That is a later stage.

**Done when** the number of rows in the index equals the number of links in the list, every
`saved` row has a file, every `failed` row has a reason, and the tests pass. Try 5 links first and
show me the result before running them all. Finish by telling me how many were saved, how many
failed and why.
