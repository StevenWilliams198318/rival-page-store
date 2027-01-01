# Research: Price Fields Table

## Which model comes first

**Decision**: `z-ai/glm-5.3:free` (GLM 5.3), on OpenRouter.

Checked against OpenRouter's public model list on 1 January 2027. There were 14 free entries, and 5 models
listed strict structured output, which makes the model fill in our exact form:

| Free model | Structured output | Uptime, last day | Verdict |
|---|---|---|---|
| `z-ai/glm-5.3:free` | Yes | 100% | **Use**: a large general model, with no end date listed |
| `particle-ai/particle-1:free` | Yes | 100% | Runner-up: also fits, but is described as a coding model |
| `prime-intellect/intellect-4:free` | Yes | 100% | Fits, but is built for long agent tasks |
| `nvidia/nemotron-3.5-super-vl:free` | Yes | 71% | Too unreliable that day |
| `liquid/lfm-3-1.7b:free` | Yes | 100% | Very small, so riskier on trap pages |
| `google/gemma-4-31b-it:free` | No, plain JSON only | 100% | Doesn't enforce our form |

Choosing GLM 5.3 over Particle-1 was a judgement from their listings. GLM 5.3 then passed the trial below.

## Which services back it up

**Decision**: one free model at each of the other services, in this order. Checked in their public pages on 1 January
2027. Some were copies saved earlier.

| Order | Service and model | Fills in our exact form? | Free limits |
|---|---|---|---|
| 1 | OpenRouter, `z-ai/glm-5.3:free` | Listed as yes | [20 requests a minute and 50 a day](https://openrouter.ai/docs/api-reference/limits) without buying credits |
| 2 | Groq, `openai/gpt-oss-120b` | [Yes, guaranteed](https://console.groq.com/docs/structured-outputs) | [10 requests a minute, 100 a day; 8,000 tokens a minute, 200,000 a day](https://console.groq.com/docs/rate-limits) |
| 3 | NVIDIA, `nvidia/nemotron-3.5-super-vl-120b-a12b` | [Yes](https://build.nvidia.com/nvidia/nemotron-3.5-super-vl-120b-a12b/apireference) | Not published |

- **Groq is second** because it guarantees the form and publishes its limits. Its page doesn't clearly say the
  limits are for the free plan, so the account's own limits page has the final word.
- **NVIDIA is third.** On OpenRouter the same model, served by NVIDIA, was up only 71% of the last day. A
  [third-party summary of its terms](https://shahriarlabs.com/products/freelm/free-tiers/nvidia-nim/) says free
  access is for trials, not production. Check the terms before daily use.
- **Z.ai was tried and dropped.** See the trial below.

**The second OpenRouter key doesn't add requests.** OpenRouter says extra accounts or keys
[don't affect its limits](https://openrouter.ai/docs/api-reference/limits). It is used only if the first key is
rejected.

At 5 pages a request, the 38 readable pages take 8 requests, so a full run fits inside OpenRouter's 50 a day. Backups
matter mainly for repeated runs in a day, or when a model is down.

## Trial with real keys

On 1 January 2027 the same 3 trap pages were read by each service:

| Service | Time | Facts right | Result |
|---|---|---|---|
| OpenRouter, GLM 5.3 | Not timed | 12 of 12 | First choice |
| Groq, GPT-OSS 120B | Not timed | 12 of 12 | First backup |
| NVIDIA, Nemotron 3.5 Super VL | 4s | 12 of 12 | Second backup |
| Z.ai, GLM 4.7 Flash | 5s | 8 of 12 | **Dropped** |

- **Z.ai** missed the members-only price on RL-037 and left three facts out on RL-029. The code checks left all four
  blank, so no wrong fact got through, but a backup that misses a trap isn't worth having.
- **NVIDIA and Z.ai** had gone about 30 seconds without answering in an earlier try. They answered after long thinking was
  switched off, which may be the reason.
- **90 seconds is enough.** In the full run, the slowest batch that one service answered took 48 seconds, including
  its waits for rate limits.

## Full run

All 40 pages, the same day: 35 ok, 3 to check, 2 failed. Against the answer sheet there were 0 wrong facts and 0
blank. OpenRouter read 25 pages, then its rate limit wouldn't clear, and Groq read the other 13.

## When to switch

**Decision**: between batches, when a service can't continue. A short rate limit is waited out first. The run
doesn't go back to an earlier service, so it can't bounce between them.

**A failed quote check doesn't cause a switch.** Asking model after model until one passes would make a wrong fact
more likely to get through. The row is flagged instead.

## Can we trust the model?

**No, so code checks every answer.** OpenRouter says some providers
[treat the form as a strong hint](https://openrouter.ai/docs/guides/features/structured-outputs) rather than a
guarantee. Even a perfect form can hold a wrong price. So Pydantic checks the shape, then Python checks the quote
and the value against the saved page. The checks are listed in [data-model.md](./data-model.md).

## Which price goes in the price column

**Decision**, approved on 2027-01-01: the price anyone can pay. On RL-037 that is $169.99, with members only "yes" and the quote "Target
Circle 360 price $129.99". Both prices stay visible, and the low one can't be mistaken for the normal one.

**Rejected**: put $129.99 in the price column with members only "yes". A later step that forgets to read the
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
