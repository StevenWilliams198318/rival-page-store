import csv
import json
from pathlib import Path
from types import SimpleNamespace as NS

import pytest
import requests
from firecrawl.v2.utils.error_handler import (
    InternalServerError,
    RateLimitError,
    UnauthorizedError,
)
from tenacity import wait_none

from page_store import fetch_all
from page_store.fetcher import default_retrying, fetch_page, product_problem
from page_store.import_copies import key, pair
from page_store.links import Link, read_links
from page_store.store import Snapshot

ROOT = Path(__file__).parent.parent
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


def page(text, status=200, url=URL):
    return NS(markdown=text, metadata=NS(status_code=status, url=url))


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
    (page("TV $5", url="https://www.walmart.com/ip/TV/99"), "different page"),
    (page("TV $5", url="https://www.walmart.com/search?q=tv"), "different page"),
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
    source.write_text(f"link_id,link\nA1,{URL}\nA2,\nA3,https://www.target.com/p/x/-/A-2\n")
    links = read_links(source)
    text = "TV  $999\r\nOnly for members \n"
    snapshot = Snapshot.create(tmp_path / "snap", "Test")
    for link, client in zip(links, [FakeClient(page(text)), None, FakeClient(page("x", 404))]):
        snapshot.add(link, fetch(client, link.url))
    rows = list(csv.DictReader(open(tmp_path / "snap" / "index.csv")))
    assert [(r["link_id"], r["rival"], r["status"]) for r in rows] == [
        ("A1", "walmart", "saved"), ("A2", "", "failed"), ("A3", "target", "failed")]
    assert all(r["reason"] for r in rows if r["status"] == "failed")
    assert (tmp_path / "snap" / rows[0]["page_file"]).read_bytes() == text.encode()


def test_a_snapshot_is_never_overwritten(tmp_path):
    Snapshot.create(tmp_path / "snap", "Test")
    with pytest.raises(FileExistsError):
        Snapshot.create(tmp_path / "snap", "Test")


def test_waits_are_2_8_16_24_and_only_for_rate_limits():
    waits = []
    retrying = default_retrying().copy(sleep=waits.append)
    fetch_page(FakeClient(RateLimitError("slow down", 429)), URL, retrying)
    assert waits == [2, 8, 16, 24]
    waits.clear()
    result = fetch_page(FakeClient(InternalServerError("oops", 500)), URL, retrying)
    assert (result.status, result.attempts, waits) == ("failed", 1, [])


def run(monkeypatch, tmp_path, client, *args, key_name="FIRECRAWL_API_KEY"):
    monkeypatch.setattr(fetch_all, "load_dotenv", lambda: None)
    monkeypatch.delenv("FIRECRAWL_API_KEY", raising=False)
    monkeypatch.setenv(key_name, "fc-test")
    monkeypatch.setattr(fetch_all, "Firecrawl", lambda **_: client)
    monkeypatch.setattr("sys.argv", ["fetch_all", *args, "--store", str(tmp_path / "store")])
    return fetch_all.main()


def test_failed_pages_can_be_rerun_in_place(monkeypatch, tmp_path, capsys):
    source = tmp_path / "links.csv"
    source.write_text(f"link_id,link\nA1,{URL}\nA2,{URL}2\n")
    assert run(monkeypatch, tmp_path, FakeClient(page("TV $1"), page("", 500)), str(source)) == 0
    assert "2 links given, 2 rows in the store: 1 saved, 1 failed" in capsys.readouterr().out
    folder = next((tmp_path / "store").iterdir())
    run(monkeypatch, tmp_path, FakeClient(page("TV $2", url=URL + "2")), "--rerun-failed", str(folder))
    rows = Snapshot.open(folder).rows
    assert [(r["link_id"], r["status"]) for r in rows] == [("A1", "saved"), ("A2", "saved")]
    assert (folder / rows[0]["page_file"]).read_text() == "TV $1"


def test_stopped_run_still_records_every_link(monkeypatch, tmp_path):
    source = tmp_path / "links.csv"
    source.write_text(f"link_id,link\nA1,{URL}\nA2,{URL}2\n")
    client = FakeClient(page("TV $1"), UnauthorizedError("bad key", 401))
    assert run(monkeypatch, tmp_path, client, str(source), key_name="FIRECRAWL_KEY") == 1
    rows = Snapshot.open(next((tmp_path / "store").iterdir())).rows
    assert [r["status"] for r in rows] == ["saved", "failed"] and "stopped" in rows[1]["reason"]


def test_missing_key_is_refused(monkeypatch, tmp_path):
    monkeypatch.setattr(fetch_all, "load_dotenv", lambda: None)
    monkeypatch.delenv("FIRECRAWL_KEY", raising=False)
    monkeypatch.delenv("FIRECRAWL_API_KEY", raising=False)
    monkeypatch.setattr("sys.argv", ["fetch_all", "links.csv"])
    with pytest.raises(SystemExit, match="FIRECRAWL_API_KEY"):
        fetch_all.main()


def copy_of(link_id, url, text):
    return {"link_id": link_id, "rival_url": url, "captured_at": "2026-11-16T05:00:00Z",
            "page_markdown": text}


def pair_one(link, *copies):
    return pair(link, {key(c["rival_url"]): c for c in copies}, {c["link_id"]: c for c in copies})


def test_copy_pairs_on_item_number_even_when_the_name_in_the_link_differs():
    link = Link("A1", "https://www.walmart.com/ip/TV-2024/123?ref=x", "walmart")
    result, when = pair_one(link, copy_of("A9", "https://www.walmart.com/ip/TV-QN65/123", "TV $1"))
    assert (result.status, result.markdown, when) == ("saved", "TV $1", "2026-11-16T05:00:00Z")


@pytest.mark.parametrize("copy_url", [
    "https://www.walmart.com/ip/TV-2024/999",  # same id and name, other item
    "https://www.target.com/p/tv/-/A-123",  # same item number, other retailer
])
def test_a_shared_link_id_never_pairs_a_different_product(copy_url):
    link = Link("A1", "https://www.walmart.com/ip/TV-2024/123", "walmart")
    result, _ = pair_one(link, copy_of("A1", copy_url, "# Other thing\n$1"))
    assert (result.status, result.markdown) == ("failed", "") and "Other thing" in result.reason


def test_supplied_error_page_is_failed():
    link = Link("A1", "https://www.walmart.com/ip/TV/123", "walmart")
    result, _ = pair_one(link, copy_of("A1", link.url, "# Something went wrong. Please try again."))
    assert result.status == "failed" and result.markdown


def test_duplicate_link_ids_are_refused(tmp_path):
    source = tmp_path / "links.csv"
    source.write_text(f"link_id,link\nA1,{URL}\nA1,{URL}2\n")
    with pytest.raises(ValueError, match="own link_id"):
        read_links(source)


def test_error_page_wrapped_in_site_menus_is_failed():
    menus = "[Deals](https://www.target.com/deals)\n" * 200
    result = fetch(FakeClient(page(menus + "# Something went wrong. Please try again.\n" + menus)))
    assert result.status == "failed" and "error page" in result.reason


def test_item_number_is_stored_and_filled_in_for_older_folders(tmp_path):
    snapshot = Snapshot.create(tmp_path / "snap", "Test")
    snapshot.add(Link("A1", URL, "walmart"), fetch(FakeClient(page("TV $1"))))
    index = tmp_path / "snap" / "index.csv"
    with open(index) as f:
        rows = list(csv.DictReader(f))
    assert rows[0]["item_number"] == "1"
    with open(index, "w", newline="") as f:
        writer = csv.DictWriter(f, [c for c in rows[0] if c != "item_number"], extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    assert Snapshot.open(tmp_path / "snap").rows[0]["item_number"] == "1"


def test_supplied_copies_are_stored_byte_for_byte():
    copies = json.loads((ROOT / "data/saved_copies_2026-11-16.json").read_text(encoding="utf-8"))
    by_key = {key(c["rival_url"]): c["page_markdown"] for c in copies}
    folder = ROOT / "store/capture-2026-11-16"
    saved = [r for r in Snapshot.open(folder).rows if r["status"] == "saved"]
    assert len(saved) == 4
    for r in saved:
        assert (folder / r["page_file"]).read_bytes() == by_key[key(r["url"])].encode("utf-8")


def test_connection_errors_can_be_rerun_without_the_404s(monkeypatch, tmp_path, capsys):
    source = tmp_path / "links.csv"
    source.write_text(f"link_id,link\nA1,{URL}\nA2,{URL}2\nA3,{URL}3\n")
    timeout = requests.ConnectTimeout("timed out")
    run(monkeypatch, tmp_path, FakeClient(page("gone", 404), timeout, timeout), str(source))
    assert "Try only the 2 that never reached Firecrawl" in capsys.readouterr().out
    folder = next((tmp_path / "store").iterdir())
    index = folder / "index.csv"  # give A3 the wording that older runs wrote
    head, _, last = index.read_text().rpartition("could not reach Firecrawl: ConnectTimeout")
    index.write_text(head + "ConnectTimeout: HTTPSConnectionPool(host='api.firecrawl.dev')" + last)

    client = FakeClient(page("TV $2", url=URL + "2"), page("TV $3", url=URL + "3"))
    run(monkeypatch, tmp_path, client, "--rerun-failed", str(folder), "--connection-errors-only")
    rows = Snapshot.open(folder).rows
    assert [r["status"] for r in rows] == ["failed", "saved", "saved"]
    assert len(client.calls) == 2 and "404" in rows[0]["reason"]


def test_connection_errors_are_not_retried_automatically():
    result = fetch(FakeClient(requests.ConnectTimeout("timed out")))
    assert (result.status, result.attempts) == ("failed", 1)


MUSIC_BOX = "menus\n# Classic Royal Blue Arabesque Wood Inlay Music Box - Twinkle Twinkle Little Star\n$70.99"


def test_an_unrelated_product_is_failed_even_when_the_item_number_agrees(monkeypatch, tmp_path):
    """Seen live: Walmart item 684037519 is listed as a Ninja air fryer but sells a music box."""
    source = tmp_path / "links.csv"
    source.write_text(f"link_id,amazon_product_title,link\nA1,Ninja AF101 Air Fryer 4 Qt,{URL}\n")
    run(monkeypatch, tmp_path, FakeClient(page(MUSIC_BOX)), str(source))
    folder = next((tmp_path / "store").iterdir())
    run(monkeypatch, tmp_path, FakeClient(page(MUSIC_BOX)), "--rerun-failed", str(folder))
    row = Snapshot.open(folder).rows[0]  # the rerun must make the same check
    assert row["status"] == "failed" and "Music Box" in row["reason"] and row["page_file"]


@pytest.mark.parametrize("product, title", [
    ("Ninja AF101 Air Fryer 4 Qt", "Ninja Air Fryer 4qt - AF101"),
    ("PlayStation 5 Console Slim Digital Edition", "Sony PlayStation 5 Digital Edition Console (Slim)"),
    ("Apple AirPods Pro 2 with USB-C", "Apple AirPods Pro (2nd Generation) with USB-C"),
])
def test_the_right_product_passes_when_the_rival_words_it_differently(product, title):
    assert product_problem(product, f"# {title}\n$1") == ""


def test_a_page_without_a_product_name_is_failed():
    assert "product name" in product_problem("Ninja AF101", "$5 only")
