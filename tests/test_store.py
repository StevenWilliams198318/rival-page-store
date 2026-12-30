import csv
from types import SimpleNamespace as NS

import pytest
from firecrawl.v2.utils.error_handler import RateLimitError, UnauthorizedError
from tenacity import wait_none

from page_store.fetcher import default_retrying, fetch_page
from page_store.links import read_links
from page_store.store import Snapshot

URL = "https://www.walmart.com/ip/1"


class FakeClient:
    """Plays back one outcome per call; the last one repeats."""

    def __init__(self, *outcomes):
        self.outcomes, self.calls = list(outcomes), []

    def scrape(self, url, **options):
        self.calls.append(options)
        outcome = self.outcomes.pop(0) if len(self.outcomes) > 1 else self.outcomes[0]
        if isinstance(outcome, Exception):
            raise outcome
        return outcome


def page(text, status=200):
    return NS(markdown=text, metadata=NS(status_code=status))


def fetch(client, url=URL):
    return fetch_page(client, url, default_retrying().copy(wait=wait_none()))


def test_rate_limit_is_retried_then_saved():
    client = FakeClient(RateLimitError("slow down", 429), page("", 429), page("TV $999"))
    result = fetch(client)
    assert (result.status, result.markdown, result.attempts) == ("saved", "TV $999", 3)
    assert client.calls[0]["max_age"] == 0


def test_rate_limit_that_never_clears_is_marked_failed():
    result = fetch(FakeClient(RateLimitError("slow down", 429)))
    assert result.status == "failed" and result.attempts == 5 and "slow down" in result.reason


@pytest.mark.parametrize("outcome, reason", [
    (page("gone", 404), "HTTP 404"),
    (page("  "), "empty"),
    (page("Robot or human? Press & Hold"), "robot check"),
])
def test_bad_pages_fail_without_retry(outcome, reason):
    result = fetch(FakeClient(outcome))
    assert result.status == "failed" and reason in result.reason and result.attempts == 1


def test_long_page_mentioning_captcha_is_not_a_block_page():
    assert fetch(FakeClient(page("captcha " + "product " * 1000))).status == "saved"


def test_bad_key_stops_the_run():
    with pytest.raises(UnauthorizedError):
        fetch(FakeClient(UnauthorizedError("bad key", 401)))


def test_every_link_gets_a_row_and_copies_are_exact(tmp_path):
    source = tmp_path / "links.csv"
    source.write_text(f"id,link\na,{URL}\nb,\nc,https://www.target.com/p/x/-/A-2\n")
    links = read_links(source, "link")
    text = "TV  $999\r\nOnly for members \n"
    snapshot = Snapshot(tmp_path / "snap", "Test")
    for link, client in zip(links, [FakeClient(page(text)), None, FakeClient(page("x", 404))]):
        snapshot.add(link, fetch(client, link.url))
    rows = list(csv.DictReader(open(tmp_path / "snap" / "index.csv")))
    assert [(r["row"], r["rival"], r["status"]) for r in rows] == [
        ("1", "walmart", "saved"), ("2", "", "failed"), ("3", "target", "failed")]
    assert all(r["reason"] for r in rows if r["status"] == "failed")
    assert (tmp_path / "snap" / rows[0]["page_file"]).read_bytes() == text.encode()


def test_a_snapshot_is_never_overwritten(tmp_path):
    Snapshot(tmp_path / "snap", "Test")
    with pytest.raises(FileExistsError):
        Snapshot(tmp_path / "snap", "Test")
