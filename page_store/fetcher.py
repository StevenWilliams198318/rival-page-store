"""Fetch one rival page with Firecrawl. Never raises for a page that won't load."""
import re
from dataclasses import dataclass

import requests
from firecrawl.v2.utils.error_handler import (
    FirecrawlError,
    PaymentRequiredError,
    UnauthorizedError,
)
from tenacity import Retrying, retry_if_exception, stop_after_attempt, wait_chain, wait_fixed

from .links import item_id

# The wait choice: only rate limits are retried, once after each of these waits.
# Waiting gives the limit time to clear, longer gaps ask less of a site that is still refusing us,
# and staying under 30 seconds keeps one link from holding up the run.
RETRY_WAITS_SECONDS = (2, 8, 16, 24)
LONGEST_WAIT_SECONDS = 30

ERROR_PAGE = re.compile(
    r"robot or human|press\s*(&|and)\s*hold|verify (that )?you are (a )?human|"
    r"access denied|unusual traffic|captcha|something went wrong|trouble loading this page",
    re.I,
)
# Real product pages are far longer. Short pages carrying one of these phrases are not the product.
ERROR_PAGE_MAX_CHARS = 3000


class PageStatusError(Exception):
    """Firecrawl answered, but the rival's site returned an error status."""

    def __init__(self, status_code: int, markdown: str):
        super().__init__(f"rival site returned HTTP {status_code}")
        self.status_code = status_code
        self.markdown = markdown


@dataclass
class Result:
    status: str  # "saved" or "failed"
    reason: str = ""
    markdown: str = ""  # kept for failed pages too when the site sent anything
    http_status: int | None = None
    attempts: int = 0


def _is_rate_limit(error: BaseException) -> bool:
    """True for a 429 from Firecrawl itself or from the rival's site."""
    return getattr(error, "status_code", None) == 429


def _print_wait(state) -> None:
    wait = state.next_action.sleep
    print(f"      rate limited on try {state.attempt_number}, waiting {wait:.0f}s", flush=True)


def default_retrying() -> Retrying:
    return Retrying(
        retry=retry_if_exception(_is_rate_limit),
        wait=wait_chain(*(wait_fixed(min(w, LONGEST_WAIT_SECONDS)) for w in RETRY_WAITS_SECONDS)),
        stop=stop_after_attempt(1 + len(RETRY_WAITS_SECONDS)),
        before_sleep=_print_wait,
        reraise=True,
    )


def _scrape(client, url: str):
    doc = client.scrape(
        url,
        formats=["markdown"],
        # Keep the whole page: seller, member-only and stock wording can sit outside the
        # main block, and later stages need it.
        only_main_content=False,
        # Firecrawl otherwise serves copies up to two days old, which could be a stale price.
        max_age=0,
        location={"country": "US", "languages": ["en-US"]},
        timeout=60_000,
    )
    status = doc.metadata.status_code if doc.metadata else None
    markdown = doc.markdown or ""
    if status is not None and not (200 <= status < 300 or status == 304):
        raise PageStatusError(status, markdown)
    landed_on = (doc.metadata.url if doc.metadata else None) or ""
    return markdown, status, landed_on


def never_reached_firecrawl(reason: str) -> bool:
    """True when our own connection failed. Also reads the wording used by older runs."""
    return bool(re.match(r"could not reach Firecrawl|\w*(Timeout|ConnectionError|SSLError): ", reason))


def page_problem(markdown: str) -> str:
    """Why this text is not a usable product page, or "" if nothing looks wrong."""
    if not markdown.strip():
        return "page loaded but was empty"
    # A long page can still be an error page wrapped in the site's menus, so always check headings.
    headings = "\n".join(line for line in markdown.splitlines() if line.lstrip().startswith("#"))
    text = markdown if len(markdown) < ERROR_PAGE_MAX_CHARS else headings
    if ERROR_PAGE.search(text):
        return "error page or robot check instead of the product page"
    return ""


def _words(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", text.lower()))


def product_problem(product: str, markdown: str) -> str:
    """Why this page is clearly not for the product we expect, or "" if it may be.

    An item number can belong to something else entirely, so the page's own title has to carry our
    brand (the first word) and at least half of our words. This catches unrelated products only. It
    does not catch a different size, pack or model: the match or hold stage must check those.
    """
    if not product:
        return ""
    title = next((line.lstrip("# ").strip() for line in markdown.splitlines() if re.match(r"#\s", line)), "")
    if not title:
        return "could not find a product name on the page"
    wanted, shown = _words(product), _words(title)
    brand = re.findall(r"[a-z0-9]+", product.lower())[0]
    if brand in shown and 2 * len(wanted & shown) >= len(wanted):
        return ""
    return f"page shows a different product: \"{title}\""


def fetch_page(client, url: str, retrying: Retrying | None = None, product: str = "") -> Result:
    if not url:
        return Result("failed", "no link in the list for this row")
    retrying = retrying or default_retrying()
    attempts = 0

    def attempt():
        nonlocal attempts
        attempts += 1
        return _scrape(client, url)

    try:
        markdown, status, landed_on = retrying(attempt)
    except (UnauthorizedError, PaymentRequiredError):
        raise  # Bad key or no credits: every page would fail, so stop the run.
    except PageStatusError as error:
        return Result("failed", str(error), error.markdown, error.status_code, attempts)
    except requests.RequestException as error:  # no answer from Firecrawl, so nothing about the page
        return Result("failed", f"could not reach Firecrawl: {type(error).__name__}", attempts=attempts)
    except FirecrawlError as error:
        reason = f"{type(error).__name__}: {error}"[:300]
        return Result("failed", reason, attempts=attempts)

    problem = page_problem(markdown)
    if not problem and landed_on and item_id(landed_on) != item_id(url):
        problem = f"landed on a different page: {landed_on}"
    problem = problem or product_problem(product, markdown)
    if problem:
        return Result("failed", problem, markdown, status, attempts)
    return Result("saved", "", markdown, status, attempts)
