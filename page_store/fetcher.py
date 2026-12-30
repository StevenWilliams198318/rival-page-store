"""Fetch one rival page with Firecrawl. Never raises for a page that won't load."""
import re
from dataclasses import dataclass

import requests
from firecrawl.v2.utils.error_handler import (
    FirecrawlError,
    PaymentRequiredError,
    UnauthorizedError,
)
from tenacity import Retrying, retry_if_exception, stop_after_attempt, wait_random_exponential

RETRY_STATUSES = {408, 429, 500, 502, 503, 504}
BLOCK_PAGE = re.compile(
    r"robot or human|press\s*(&|and)\s*hold|verify (that )?you are (a )?human|"
    r"access denied|unusual traffic|captcha",
    re.I,
)
# Real product pages are far longer. Short pages carrying a block phrase are block pages.
BLOCK_PAGE_MAX_CHARS = 3000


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


def _retryable(error: BaseException) -> bool:
    if isinstance(error, (requests.ConnectionError, requests.Timeout)):
        return True
    return getattr(error, "status_code", None) in RETRY_STATUSES


def default_retrying() -> Retrying:
    return Retrying(
        retry=retry_if_exception(_retryable),
        wait=wait_random_exponential(multiplier=2, min=2, max=60),
        stop=stop_after_attempt(5),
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
    return markdown, status


def fetch_page(client, url: str, retrying: Retrying | None = None) -> Result:
    if not url:
        return Result("failed", "no link in the list for this row")
    retrying = retrying or default_retrying()
    attempts = 0

    def attempt():
        nonlocal attempts
        attempts += 1
        return _scrape(client, url)

    try:
        markdown, status = retrying(attempt)
    except (UnauthorizedError, PaymentRequiredError):
        raise  # Bad key or no credits: every page would fail, so stop the run.
    except PageStatusError as error:
        return Result("failed", str(error), error.markdown, error.status_code, attempts)
    except (FirecrawlError, requests.RequestException) as error:
        reason = f"{type(error).__name__}: {error}"[:300]
        return Result("failed", reason, attempts=attempts)

    if not markdown.strip():
        return Result("failed", "page loaded but was empty", "", status, attempts)
    if len(markdown) < BLOCK_PAGE_MAX_CHARS and BLOCK_PAGE.search(markdown):
        return Result("failed", "robot check instead of the product page", markdown, status, attempts)
    return Result("saved", "", markdown, status, attempts)
