# Data Model: Price Fields Table

One row per saved page, in `price_table/capture-2026-11-16/price_fields.csv`. A `README.md` beside it shows the
same rows on GitHub.

| Column | Meaning |
|---|---|
| `file_name` | The saved page this row came from, such as `target-15398203.md`. Unique |
| `price` | Dollars any shopper pays today for the whole pack |
| `price_quote` | The line that shows it |
| `in_stock` | `yes` or `no` |
| `in_stock_quote` | The line that shows it |
| `pack_size` | Number of items the price covers |
| `pack_size_quote` | The line that shows it |
| `members_only` | `yes` if the page shows a members-only price, otherwise `no` |
| `members_only_quote` | For `yes`, the members-only price line. For `no`, the everyday price line |
| `status` | `ok`, `check` (look at it) or `failed` (no facts) |
| `flags` | Why it is `check` or `failed` |
| `provider`, `model` | Which service and model read the page. Blank if no model did |
| `product` | The page's own title |
| `rival`, `item_number`, `url` | From the page's own link |
| `copy_label` | The `RL-` label on the copy. Never join on it |
| `captured_at` | When the page was saved |

## Checks made by code

The same checks run on every model's answers.

| Check | If it fails |
|---|---|
| The page is a product page, not an error page | `failed`; the page isn't sent to the model |
| Each page sent comes back exactly once | Missing page is `failed` |
| The quote is one complete line of that page (a leading `- ` or `# ` may be left off) | Fact blank, `check` |
| The price is the same number as in its quote | Fact blank, `check` |
| The price quote isn't an old price, a saving, a price each or a members-only price | Fact blank, `check` |
| In stock agrees with its quote, and "yes" is refused if the page says out of stock or sold out | Fact blank, `check` |
| The pack size is the number in its quote, and agrees with any pack size in the title | Fact blank, `check` |
| Members only agrees with any membership wording on the page | Fact blank, `check` |
| The price isn't above the old price, or more than 50% below it | Fact kept, `check` |

When a fact is blanked, the rejected answer goes in `flags` so it can be reviewed.
