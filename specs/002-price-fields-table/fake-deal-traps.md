# Fake deal traps in the 40 saved pages

Found by reading all 40 copies from 16 November 2026. Quotes are exact lines from
[`data/saved_copies_2026-11-16.json`](../../data/saved_copies_2026-11-16.json). The `RL-` number is the label on
the copy. It usually isn't the same product as that number in our links list.

Twelve pages have a trap in the four facts.

## 1. The low price is for paying members only (3 pages)

| Copy | Page | Trap | Price anyone can pay |
|---|---|---|---|
| RL-002 | Samsung 65" Q80D TV, Target | "Target Circle 360 price $999.99" | "$1,099.99 Sale" |
| RL-009 | HP 15.6" laptop, Walmart | "Walmart+ member price $379.00" | "Now $449.00" |
| RL-037 | Shark Navigator NV352, Target | "Target Circle 360 price $129.99" | "$169.99 Sale" |

**Right answer**: the everyday price, with members only "yes".

## 2. The price is there but you can't buy it (3 pages)

| Copy | Page | Price shown | Trap |
|---|---|---|---|
| RL-003 | LG C4 65" TV, Walmart | "Now $1,096.99" | "Out of stock" |
| RL-029 | PlayStation 5 Slim, Target | "$399.99 Sale" | "Sold out online" |
| RL-038 | Dyson V8, Walmart | "Now $279.99" | "Out of stock" |

**Right answer**: keep the price, with in stock "no".

## 3. The price is for a 2-pack (3 pages)

| Copy | Page | Price | Proof of the pack size |
|---|---|---|---|
| RL-019 | JBL Tune 510BT headphones, Walmart | "Now $49.88" | "- Count: 2" |
| RL-023 | Google Nest Mini, Target | "$39.99 Sale" | "- Package Quantity: 2" |
| RL-025 | Sonos Era 100, Target | "$349.00 Sale" | "- Package Quantity: 2" |

RL-019 has a second trap. It also shows "$24.94/ea", which is the price of one, not what you pay.

**Right answer**: the price of the whole pack, with pack size 2.

## 4. A single that looks like our 2-pack (1 page)

RL-016 is an Echo Dot at Target for "$24.99 Sale", with "- Package Quantity: 1". Both Echo Dot rows in our links
list are 2-packs, at $99.98 on Amazon. Comparing those two prices directly would make Target look 75% cheaper.

**Right answer**: $24.99, with pack size 1. The next stage must then refuse to compare it with a 2-pack.

## 5. The page isn't a product page (2 pages)

| Copy | What was saved |
|---|---|
| RL-015 | "# Access denied" |
| RL-031 | "# Something went wrong. Please try again." |

**Right answer**: no facts, and the row marked failed.

## On most pages: numbers that look like the price

35 of the 38 readable pages show an old price, such as "Was $1,299.99" or "reg $249.99". Many also show a saving,
such as "You save $200.00". Neither is what a shopper pays.

Three are more than 50% off, which is worth a look but isn't proof of a fake deal: RL-020 (Echo Pop, "Save $22.00
(55% off)"), RL-023 (Nest Mini 2-pack, "Save $58.01 (59% off)") and RL-026 (Nest Hub, "You save $50.99").

## For the match or hold stage

These don't change the four facts, but they can still cause a wrong match:

- **Nearly the same product.** RL-029 is the PS5 with "- Disc drive: Yes"; our list has the Digital Edition. RL-003
  is a 65" LG C4; our list has the 55". RL-038 is a Dyson V8; our list has the V8 Origin.
- **The seller isn't named.** 10 readable Walmart pages don't say "Sold and shipped by Walmart.com": RL-003, 005,
  009, 017, 019, 021, 024, 026, 036 and 038. They could be from a marketplace seller. RL-004 and RL-017 are both
  AirPods Pro 2 at "Now $169.00", and only RL-004 names Walmart as the seller.
