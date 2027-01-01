# Research: Price Fields Table

## Which model

**Decision**: `z-ai/glm-5.3:free` (GLM 5.3), on OpenRouter. Backup: `particle-ai/particle-1:free`.

Checked against OpenRouter's public model list on 1 January 2027. There were 14 free entries, and 5 models
listed strict structured output, which makes the model fill in our exact form:

| Free model | Structured output | Uptime, last day | Verdict |
|---|---|---|---|
| `z-ai/glm-5.3:free` | Yes | 100% | **Use**: a large general model, with no end date listed |
| `particle-ai/particle-1:free` | Yes | 100% | Backup: also fits, but is described as a coding model |
| `prime-intellect/intellect-4:free` | Yes | 100% | Fits, but is built for long agent tasks |
| `nvidia/nemotron-3.5-super-vl:free` | Yes | 71% | Too unreliable that day |
| `liquid/lfm-3-1.7b:free` | Yes | 100% | Very small, so riskier on trap pages |
| `google/gemma-4-31b-it:free` | No, plain JSON only | 100% | Doesn't enforce our form |

**Not tested yet.** Choosing between the top two is a judgement from their listings, because calling them needs
the key. The 3-page test is the real check. The model is a setting, so switching is one option on the command.
The script never switches by itself, so a table always comes from one named model. Free models can be withdrawn.

## Free limits

[50 free requests a day](https://openrouter.ai/docs/faq) without buying credits. At 5 pages a request, the 38
readable pages take 8 requests, and the 3-page test takes 1.

## Can we trust the model?

**No, so code checks every answer.** OpenRouter says some providers
[treat the form as a strong hint](https://openrouter.ai/docs/guides/features/structured-outputs) rather than a
guarantee. Even a perfect form can hold a wrong price. So Pydantic checks the shape, then Python checks the quote
and the value against the saved page. The checks are listed in [data-model.md](./data-model.md).

## Which price goes in the price column

**Proposed**: the price anyone can pay. On RL-037 that is $169.99, with members only "yes" and the quote "Target
Circle 360 price $129.99". Both prices stay visible, and the low one can't be mistaken for the normal one.

**Alternative**: put $129.99 in the price column with members only "yes". A later step that forgets to read the
members-only column would then treat it as a normal price.

## What proves "members only: no"

Pages don't say "not for members". **Decision**: quote the everyday price line, and have code confirm that no
membership wording appears anywhere on the page. Leaving it blank would flag 35 normal pages and hide the real
problems.

## Batches of 5

**Decision**: 5 pages a request, as in the brief. The risk is mixing up pages in a batch. Each page is sent
with its file name, and each quote is checked only against its own page.

## Where the 40 pages come from

Stage 1 saved only the 4 copies that pair with our links as page files. The other 36 are in the supplied JSON.
**Decision**: write all 40 to a new folder, unchanged, named by retailer and item number, such as
`target-15398203.md`. Stage 1's folders stay as they are.

## No pandas

The slides use pandas. Forty rows don't need it: Python's own CSV tools write the same table, and GitHub shows a
CSV as a table.
