# Quickstart: Price Fields Table

The commands below are the plan. They will work once the extractor is built.

## Save the key

1. Create a key at [openrouter.ai/keys](https://openrouter.ai/keys). No credits are needed.
2. Open `.env` in the project folder and add this line, with your key after the `=`:
   `OPENROUTER_API_KEY=`
3. Check that Git ignores the file: `git check-ignore .env` should print `.env`.

Never paste the key into a chat, a prompt or any other file. If it leaks, delete it on that page and make another.

## Run

| Step | Command | Expect |
|---|---|---|
| Test 3 trap pages | `uv run python -m price_table.extract --files target-15398203.md walmart-917346082.md target-89496245.md` | 3 rows |
| Run all 40 | `uv run python -m price_table.extract` | 40 rows, 2 of them failed |
| Retry flagged or failed rows | `uv run python -m price_table.extract --flagged-only` | Only those rows change |

The 3 test pages cover one trap each:

| Page | Price | In stock | Pack size | Members only |
|---|---|---|---|---|
| `target-15398203.md` (Shark vacuum) | 169.99 | yes | 1 | yes |
| `walmart-917346082.md` (JBL 2-pack) | 49.88 | yes | 2 | no |
| `target-89496245.md` (PlayStation 5) | 399.99 | no | 1 | no |

If OpenRouter says no provider matches your data policy, check
[your privacy settings](https://openrouter.ai/settings/privacy). The pages are public shop pages, with nothing
private in them.

After the full run, open every row marked `check` and the 5 random rows it names, and compare them with their pages.
