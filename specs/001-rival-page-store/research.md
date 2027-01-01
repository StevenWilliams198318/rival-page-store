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

## Can the copies be matched by what they show?

**Partly.** On 31 December 2026 every link was compared with all 40 copies by retailer and product, ignoring
the `link_id`. Seven more copies show the product a link asks for, at the same retailer. Each one is a
**different listing**: its item number is not the one in our link.

| Link | Product | Copy | Link's item | Copy's item | Price in copy | Check before using |
|---|---|---|---|---|---|---|
| RL-009 | PS5 Slim Digital, Walmart | RL-028 | 758301462 | 609253184 | $399.00 | |
| RL-013 | MacBook Air M3 256GB Midnight, Walmart | RL-007 | 744019628 | 602417938 | $799.00 | Copy says 16GB RAM; our list gives none |
| RL-015 | Sony WH-1000XM5 Black, Walmart | RL-021 | 719045382 | 283615497 | $279.99 | Copy doesn't name the seller |
| RL-023 | Ninja AF101, Target | RL-033 | 88360194 | 54470436 | $69.99 | |
| RL-029 | Shark NV352, Target | RL-037 | 89572340 | 15398203 | $169.99 | Also shows a $129.99 members-only price |
| RL-030 | Galaxy Tab A9+ 11" 64GB, Target | RL-014 | 88274905 | 89201563 | $149.99 | Copy is Graphite; our list gives no colour |
| RL-036 | Keurig K-Mini, Walmart | RL-036 | 613529048 | 347915620 | $49.00 | Copy is Black and doesn't name the seller |

**Two are too uncertain to propose:**

- RL-014 (MacBook Air, Target): copy RL-008 is Starlight, and our list says Midnight.
- RL-040 (Dyson V8 Origin, Walmart): copy RL-038 says Dyson V8, not V8 Origin, and is out of stock.

**Nine have a same-retailer lookalike that is a different product:**

| Link | We want | Copy shows |
|---|---|---|
| RL-003 | LG C4 55" | RL-003: 65" |
| RL-011 | PS5 Slim Digital | RL-029: PS5 Slim with disc drive |
| RL-012 | Hisense U6 50" | RL-005: U8 55" |
| RL-018 | HP 15.6" Intel Core i5 | RL-009: AMD Ryzen 5 |
| RL-020 | Echo Dot 2-pack | RL-016: single |
| RL-022 | Lenovo Slim 3 14", 8GB/256GB | RL-010: 15.6", 8GB/512GB |
| RL-025 | iPad 10.9" 64GB, Walmart | RL-013: 11" 128GB |
| RL-027 | iPad 10.9" 64GB, Target | RL-012: 11" 128GB |
| RL-034 | Sonos Era 100, single | RL-025: set of 2 |

**The other 18 links have no copy of the product at that retailer.** There is no Hisense TV at Target in the
file; the only Hisense copy is at Walmart.

So shuffled labels explain at most a few rows. Content alone also can't settle which listing a page is: the
file holds two Walmart AirPods Pro 2 listings (RL-004 and RL-017) with the same title and price, and only
the first says it is sold by Walmart.

**Status**: proposed, not applied. The seven stay marked as failed in the November snapshot until
that is decided. If accepted, the safe way is to change those rows to the copy's own link and item number, so that
the link, the page and any quote all come from the same listing.

## Do the links load live?

**No usable page came back.** All 40 links were run on 1 January 2027, and links that couldn't connect to
Firecrawl were run again. The saved responses show:

| Result | Links | What the page says |
|---|---|---|
| Walmart, HTTP 404 | 18 | "We couldn't find this page" |
| Target, HTTP 404 | 10 | "Item not available" |
| Target, HTTP 404 | 7 | "Something went wrong" |
| Target, HTTP 200 | 2 (RL-008, RL-023) | "Something went wrong" |
| Could not connect to Firecrawl | 2 (RL-019, RL-025) | Nothing, so these are still unknown |
| Wrong product | 1 (RL-021) | A music box, out of stock |

For 28 links the retailer says plainly that the page or item isn't there. The 9 Target pages that say
"Something went wrong" are less certain, because that could be a temporary error or a block.

**RL-021 was nearly a wrong match.** The links list says Walmart item 684037519 is a Ninja air fryer. Walmart
uses that number for a music box. The run first marked the page as saved, because the address and item number
were right. The page also shows prices for other products. The row is now marked failed and the page text is
unchanged.

**Decision**: the fetcher now also compares the page's title with the product we expect. The title must have
our brand and at least half of our words. This catches unrelated products, but not a different size, pack or
model. The match or hold stage has to check those.

## Retry policy

**Decision**: at most 4 retries after the first try, on HTTP 429 only, waiting 2, 8, 16, then 24 seconds, capped
at 30. The brief suggested 3 retries. One more, with longer gaps, gives a slow rate limit more time to clear. The reasons for the
waits are in the [README](../../README.md#wait-choice). The Firecrawl library's own retries are switched off
so there is one policy.

## Fresh pages

**Decision**: `max_age=0`. By default Firecrawl can return a copy up to two days old, which could hold a
price that has since changed. ([Firecrawl docs](https://docs.firecrawl.dev/features/scrape))
