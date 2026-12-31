# Research: Rival Page Store

## Why the links and the saved copies won't pair

**Finding**: the two files cover mostly different products. Both have 40 rows numbered RL-001 to RL-040, so
they look like a pair, but the same number usually means a different product in each file.

| Check | Result |
|---|---|
| Rows with the same `link_id` | 40 of 40 |
| Rows with an identical URL | 1 (RL-006) |
| Rows with the same retailer and item number | 4 (RL-001, RL-002, RL-004, RL-006) |
| Rows where even the retailer differs | 13 |
| The other 36 items found under any other `link_id` | 0 |

- **Joining on URL finds only 1 pair**, because the wording inside a URL can change for the same item.
- **Joining on `link_id` finds 40 pairs, and 36 are wrong.** RL-005 is an LG TV at Target in the links list
  and a Hisense TV at Walmart in the copies.
- **Two copies are failed loads**: RL-015 says "Access denied" and RL-031 "Something went wrong".

**Likely cause**: the copies were captured from a different version of the list, with the numbers assigned
again. The files alone can't prove this.

**Decision**: pair on retailer plus item number. Mark the other 36 links as failed in the November snapshot.

**Rejected**: matching on product name. For example, both files have a Keurig K-Mini at Walmart (RL-036),
but the item numbers differ, so they could be different listings with different prices.

## Retry policy

**Decision**: at most 5 tries on HTTP 429, waiting 2, 4, 8, then 16 seconds, capped at 30. These are the
user's settings. The Firecrawl library's own retries are switched off so there is one policy.

## Fresh pages

**Decision**: `max_age=0`. By default Firecrawl can return a copy up to two days old, which could hold a
price that has since changed. ([Firecrawl docs](https://docs.firecrawl.dev/features/scrape))
