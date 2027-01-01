"""Code has the final say: every answer from a model is checked against the saved page.

A fact that fails is left blank and the row is flagged. Nothing here ever fills a gap or picks a
better answer itself.
"""
import re

from .models import PageFacts
from .pages import Page

MONEY = re.compile(r"\$\s?(\d[\d,]*(?:\.\d{1,2})?)")
MEMBERS = re.compile(r"\bmembers?(hip)?\b|target circle|circle 360|walmart\s?\+|\bsubscribers?\b", re.I)
OLD_PRICE = re.compile(r"\b(was|reg|regular|list price|msrp)\b", re.I)
SAVING = re.compile(r"\b(you )?saved?\b|\bsavings?\b|\boff\b", re.I)
PART_PRICE = re.compile(r"/\s?(ea|each|ct|count|oz|lb|mo|month)\b|\b(each|per|a month)\b", re.I)
NOT_FOR_SALE = re.compile(r"out of stock|sold out|\bunavailable\b|\bnot available\b", re.I)
IN_STOCK = re.compile(r"\bin stock\b", re.I)
COUNT_LINE = re.compile(r"^(?:count|package quantity|pack size|number of items)\s*:\s*(\d+)", re.I)
TITLE_PACK = re.compile(r"\b(\d+|two|twin)[\s-]?(?:packs?|pk)\b|\b(?:set|pack|bundle) of (\d+|two)\b", re.I)


def clean(line: str) -> str:
    """A line without its list or heading mark. Still word for word what the page says."""
    return re.sub(r"^\s*(?:[-*]|#{1,6})\s+", "", line).strip()


def page_lines(page: Page) -> list[str]:
    return [text for line in page.text.splitlines() if (text := clean(line))]


def title(page: Page) -> str:
    return next((clean(l) for l in page.text.splitlines() if re.match(r"#\s", l)), "")


def amounts(line: str) -> list[int]:
    """Every dollar amount on a line, in cents."""
    return [round(float(m.replace(",", "")) * 100) for m in MONEY.findall(line)]


def not_everyday(line: str) -> str:
    """Why this line doesn't show the price any shopper pays today, or "" if it may."""
    for pattern, reason in ((MEMBERS, "a members-only price"), (OLD_PRICE, "an old price"),
                            (SAVING, "a saving"), (PART_PRICE, "a price for one item or one part")):
        if pattern.search(line):
            return f"is {reason}"
    if len(amounts(line)) != 1:
        return "doesn't show exactly one price"
    return ""


def pack_in_title(text: str) -> set[int]:
    words = {"two": 2, "twin": 2}
    found = [a or b for a, b in TITLE_PACK.findall(text)]
    return {words.get(w.lower()) or int(w) for w in found}


def _price(page, facts, quote) -> str:
    if problem := not_everyday(quote):
        return f"the quote {problem}"
    if amounts(quote) != [round(facts.price * 100)]:
        return "the price isn't the one in the quote"
    return ""


def _in_stock(page, facts, quote) -> str:
    says_no = any(NOT_FOR_SALE.search(l) for l in page_lines(page))
    says_yes = any(IN_STOCK.search(l) and not NOT_FOR_SALE.search(l) for l in page_lines(page))
    if says_no and says_yes:
        return "the page says both in stock and not available"
    wanted = IN_STOCK if facts.in_stock == "yes" else NOT_FOR_SALE
    if not wanted.search(quote) or (facts.in_stock == "yes" and says_no):
        return "the answer doesn't agree with the page"
    return ""


def _pack_size(page, facts, quote) -> str:
    stated = pack_in_title(title(page))
    for line in page_lines(page):
        if found := COUNT_LINE.match(line):
            stated.add(int(found[1]))
    if len(stated) > 1:
        return f"the page gives more than one pack size ({', '.join(map(str, sorted(stated)))})"
    counted = COUNT_LINE.match(quote)
    in_quote = {int(counted[1])} if counted else pack_in_title(quote)
    if in_quote != {facts.pack_size}:
        return "the pack size isn't the one in the quote"
    return ""


def _members_only(page, facts, quote) -> str:
    if facts.members_only == "yes":
        return "" if MEMBERS.search(quote) and amounts(quote) else "the quote isn't a members-only price"
    if any(MEMBERS.search(l) for l in page_lines(page)):
        return "the page has membership wording"
    if problem := not_everyday(quote):  # "no" is proved by the everyday price line
        return f"the quote {problem}"
    return ""


CHECKS = {"price": _price, "in_stock": _in_stock, "pack_size": _pack_size, "members_only": _members_only}


def check(page: Page, facts: PageFacts) -> tuple[dict, list[str]]:
    """The facts that survived, and why any others were left blank or need a look."""
    kept, flags = {}, []
    lines = set(page_lines(page))
    for name, rule in CHECKS.items():
        value, quote = getattr(facts, name), clean(getattr(facts, f"{name}_quote") or "")
        kept[name] = kept[f"{name}_quote"] = ""
        if value is None and not quote:
            flags.append(f"{name}: not stated, by the model's reading")
            continue
        if value is None or not quote:
            problem = "the value or its quote is missing"
        elif quote not in lines:
            problem = "the quote is not a line on the page"
        else:
            problem = rule(page, facts, quote)
        if problem:
            flags.append(f"{name}: {problem} (rejected answer: {value!r}, quote {quote!r})")
            continue
        kept[name], kept[f"{name}_quote"] = f"{value:.2f}" if name == "price" else str(value), quote
    if kept["price"]:
        flags += odd_price(page, round(facts.price * 100))
    return kept, flags


def odd_price(page: Page, price: int) -> list[str]:
    old = [amounts(l)[0] for l in page_lines(page) if re.match(r"(was|reg)\b", l, re.I) and amounts(l)]
    if old and price > min(old):
        return ["price: higher than the old price"]
    if old and round(100 * (1 - price / max(old))) > 50:
        return [f"price: {round(100 * (1 - price / max(old)))}% below the old price, worth a look"]
    return []
