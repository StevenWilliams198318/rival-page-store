import csv
import json
from pathlib import Path

import httpx
import pytest

from price_table import extract, models
from price_table.checks import check
from price_table.compare import differences
from price_table.models import SERVICES, Batch, PageFacts, messages_for
from price_table.pages import Page, load_pages, write_pages

ROOT = Path(__file__).parent.parent
PAGES = ROOT / "store" / "copies-2026-11-16"
ANSWERS = ROOT / "tests" / "expected_price_fields.csv"
SAVED = {p.file_name: p for p in load_pages(PAGES)}
with open(ANSWERS, newline="") as f:
    EXPECTED = {r["file_name"]: r for r in csv.DictReader(f)}
KEYS = {"OPENROUTER_KEY": "or-1", "OPENROUTER_SECOND_KEY": "or-2", "GROQ_KEY": "gq",
        "NVIDIA_KEY": "nv", "ZAI_KEY": "za"}
SHARK, JBL, PS5 = "target-15398203.md", "walmart-917346082.md", "target-89496245.md"


def find(page, *starts):
    """The first line that begins with one of these. Kept apart from checks.py on purpose."""
    lines = page.text.split("\n")
    return next(line for start in starts for line in lines if line.startswith(start))


def right(name):
    """What a model that reads the page correctly would answer."""
    page, e = SAVED[name], EXPECTED[name]
    price = f"${float(e['price']):,.2f}"
    price_quote = find(page, f"Now {price}", f"{price} Sale", price)
    return {
        "file_name": name, "price": float(e["price"]), "price_quote": price_quote,
        "in_stock": e["in_stock"],
        "in_stock_quote": find(page, *(["In stock"] if e["in_stock"] == "yes" else ["Out of stock", "Sold out"])),
        "pack_size": int(e["pack_size"]), "pack_size_quote": find(page, "- Count:", "- Package Quantity:"),
        "members_only": e["members_only"],
        "members_only_quote": find(page, "Target Circle 360 price", "Walmart+ member price")
        if e["members_only"] == "yes" else price_quote,
    }


def checked(name, **changes):
    return check(SAVED[name], PageFacts(**(right(name) | changes)))


# --- The pages -------------------------------------------------------------------------------

def test_all_40_copies_are_saved_word_for_word():
    copies = json.loads((ROOT / "data/saved_copies_2026-11-16.json").read_text())
    assert sorted(c["page_markdown"] for c in copies) == sorted(p.text for p in SAVED.values())
    assert len(SAVED) == 40


def test_a_changed_page_is_refused(tmp_path):
    copy = {"rival_url": "https://www.walmart.com/ip/x/1", "link_id": "RL-001", "captured_at": "2026-11-16",
            "page_markdown": "# A\n\n$5.00"}
    write_pages([copy], tmp_path / "s")
    (tmp_path / "s/pages/walmart-1.md").write_text("# A\n\n$4.00")
    with pytest.raises(ValueError, match="has changed"):
        load_pages(tmp_path / "s")


def test_two_copies_of_one_item_are_refused(tmp_path):
    copy = {"rival_url": "https://www.walmart.com/ip/x/1", "link_id": "RL-001", "captured_at": "2026-11-16",
            "page_markdown": "x"}
    with pytest.raises(ValueError, match="both"):
        write_pages([copy, copy], tmp_path / "s")


# --- The checks ------------------------------------------------------------------------------

@pytest.mark.parametrize("name", EXPECTED)
def test_right_answers_pass(name):
    kept, flags = checked(name)
    assert {k: kept[k] for k in ("price", "in_stock", "pack_size", "members_only")} == {
        k: v for k, v in EXPECTED[name].items() if k != "file_name"}
    assert all(kept[f"{k}_quote"] in SAVED[name].text for k in ("price", "in_stock", "pack_size", "members_only"))
    assert all("worth a look" in f for f in flags)


def test_deep_discounts_are_kept_but_flagged():
    flagged = [n for n in EXPECTED if checked(n)[1]]
    assert sorted(SAVED[n].copy_label for n in flagged) == ["RL-020", "RL-023", "RL-026"]


@pytest.mark.parametrize("name, fact, changes", [
    # the traps
    (SHARK, "price", {"price": 129.99, "price_quote": "Target Circle 360 price $129.99"}),
    (SHARK, "members_only", {"members_only": "no", "members_only_quote": "$169.99 Sale"}),
    (SHARK, "members_only", {"members_only_quote": "$169.99 Sale"}),
    ("walmart-381560274.md", "price", {"price": 379.0, "price_quote": "Walmart+ member price $379.00"}),
    (PS5, "in_stock", {"in_stock": "yes", "in_stock_quote": "$399.99 Sale"}),
    (PS5, "in_stock", {"in_stock": "yes", "in_stock_quote": "Sold out online"}),
    (JBL, "price", {"price": 24.94, "price_quote": "$24.94/ea"}),
    (JBL, "price", {"price": 79.90, "price_quote": "Was $79.90"}),
    (JBL, "price", {"price": 30.02, "price_quote": "You save $30.02"}),
    (SHARK, "price", {"price": 199.99, "price_quote": "reg $199.99"}),
    (JBL, "pack_size", {"pack_size": 1}),
    (JBL, "pack_size", {"pack_size": 2, "pack_size_quote": "- Battery life: up to 40 hours"}),
    # quotes that don't prove the value
    (JBL, "price", {"price_quote": "Now $49.89"}),
    (JBL, "price", {"price_quote": "$49.88"}),  # part of a line
    (JBL, "price", {"price": 49.0}),
    (JBL, "price", {"price_quote": None}),
    (JBL, "in_stock", {"in_stock": None, "in_stock_quote": None}),
    (JBL, "members_only", {"members_only": "yes"}),
    (JBL, "members_only", {"members_only_quote": "Was $79.90"}),
])
def test_wrong_answers_are_left_blank(name, fact, changes):
    kept, flags = checked(name, **changes)
    assert kept[fact] == kept[f"{fact}_quote"] == ""
    assert any(f.startswith(f"{fact}:") for f in flags)


def made_up(text):
    return Page("p.md", text, "walmart", "1", "u", "RL-001", "d")


FACTS = {"file_name": "p.md", "price": 10.0, "price_quote": "$10.00", "in_stock": "yes", "in_stock_quote": "In stock",
         "pack_size": 1, "pack_size_quote": "Count: 1", "members_only": "no", "members_only_quote": "$10.00"}


@pytest.mark.parametrize("text, fact", [
    ("# Soap, 2-Pack\n$10.00\nIn stock\n- Count: 1", "pack_size"),
    ("# Soap, Set of 2\n$10.00\nIn stock\n- Count: 1", "pack_size"),
    ("# Soap\n$10.00\nIn stock\nSold out online\n- Count: 1", "in_stock"),
    ("# Soap\n$10.00\nMembers pay less\nIn stock\n- Count: 1", "members_only"),
])
def test_a_page_that_disagrees_with_itself_is_blank(text, fact):
    kept, flags = check(made_up(text), PageFacts(**FACTS))
    assert kept[fact] == "" and flags


def test_sold_out_is_not_trusted_when_the_page_also_says_in_stock():
    page = made_up("# Soap\n$10.00\nIn stock\nSold out online\n- Count: 1")
    kept, _ = check(page, PageFacts(**FACTS | {"in_stock": "no", "in_stock_quote": "Sold out online"}))
    assert kept["in_stock"] == ""


def test_a_line_with_two_prices_is_not_a_price_quote():
    page = made_up("# Soap\n$10.00 or 2 for $18.00\nIn stock\n- Count: 1")
    kept, _ = check(page, PageFacts(**FACTS | {"price_quote": "$10.00 or 2 for $18.00"}))
    assert kept["price"] == ""


def test_a_price_above_the_old_price_is_flagged():
    kept, flags = check(made_up("# Soap\n$10.00\nWas $8.00\nIn stock\n- Count: 1"), PageFacts(**FACTS))
    assert kept["price"] == "10.00" and "higher than the old price" in flags[0]


# --- The services ----------------------------------------------------------------------------

def reply(pages):
    return httpx.Response(200, json={"choices": [{"message": {"content": json.dumps({"pages": pages})}}]})


def good(names):
    return reply([right(n) for n in names])


def refuse(status, message="", **headers):
    return httpx.Response(status, json={"error": {"message": message}}, headers=headers)


class FakeServices:
    """Answers correctly unless a service has an outcome queued: a response, an error or a function."""

    def __init__(self, **queued):
        self.queued, self.calls = queued, []

    def __call__(self, request):
        service = next(s for s in SERVICES if s.url == str(request.url))
        body = json.loads(request.content)
        names = [n for n in SAVED if f'file_name="{n}"' in body["messages"][1]["content"]]
        names.sort(key=body["messages"][1]["content"].index)
        self.calls.append((service.name, request.headers["authorization"].split()[1], names, body))
        queue = self.queued.get(service.name, [])
        outcome = (queue.pop(0) if len(queue) > 1 else queue[0]) if queue else good
        if isinstance(outcome, Exception):
            raise outcome
        return outcome(names) if callable(outcome) else outcome

    @property
    def order(self):
        return [name for name, *_ in self.calls]


@pytest.fixture
def go(tmp_path):
    def _go(fake, *argv, keys=KEYS):
        args = extract.parse(["--pages", str(PAGES), "--out", str(tmp_path), *argv])
        waits = []
        with httpx.Client(transport=httpx.MockTransport(fake)) as client:
            code = extract.run(args, client, waits.append, keys)
        path = next(iter((tmp_path / "test-runs").rglob("*.csv")), None) if args.files else None
        path = path or tmp_path / "capture-2026-11-16/price_fields.csv"
        with open(path, newline="") as f:
            return code, {r["file_name"]: r for r in csv.DictReader(f)}, waits
    return _go


DAILY = refuse(429, "Rate limit exceeded: free-models-per-day")


def test_40_pages_give_40_rows(go, tmp_path):
    fake = FakeServices()
    code, rows, _ = go(fake)
    assert code == 0 and list(rows) == list(SAVED) and len(fake.calls) == 8
    failed = {n for n, r in rows.items() if r["status"] == "failed"}
    assert failed == {"walmart-229847105.md", "target-80790841.md"}
    assert not any(failed & set(names) for _, _, names, _ in fake.calls)  # error pages are never sent
    assert differences(tmp_path / "capture-2026-11-16/price_fields.csv", ANSWERS) == (38, [], [])
    assert {(r["provider"], r["model"]) for r in rows.values() if r["status"] != "failed"} == {
        ("openrouter", "z-ai/glm-5.3:free")}


def test_trial_run_leaves_the_real_table_alone(go, tmp_path):
    code, rows, _ = go(FakeServices(), "--files", SHARK, JBL, PS5)
    assert code == 0 and list(rows) == [SHARK, JBL, PS5]
    assert not (tmp_path / "capture-2026-11-16").exists()


def test_daily_limit_moves_on_and_keeps_finished_pages(go):
    fake = FakeServices(openrouter=[good, good, DAILY])
    code, rows, waits = go(fake)
    assert code == 0 and waits == [] and len(rows) == 40
    assert fake.order == ["openrouter"] * 3 + ["groq"] * 6  # stays on groq, never goes back
    assert fake.calls[2][2] == fake.calls[3][2]  # the batch that failed is the one sent on
    sent = [n for name, _, names, _ in fake.calls if name == "groq" for n in names]
    assert not set(sent) & set(fake.calls[0][2] + fake.calls[1][2])
    assert sum(r["provider"] == "openrouter" for r in rows.values()) == 10


def test_second_key_is_used_only_when_the_first_is_rejected(go):
    fake = FakeServices(openrouter=[refuse(401), good])
    go(fake, "--files", SHARK)
    assert [(n, k) for n, k, *_ in fake.calls] == [("openrouter", "or-1"), ("openrouter", "or-2")]
    fake = FakeServices(openrouter=[DAILY])
    go(fake, "--files", SHARK)
    assert [k for _, k, *_ in fake.calls] == ["or-1", "gq"]


def test_short_rate_limit_is_waited_out(go):
    fake = FakeServices(openrouter=[refuse(429, "slow down"), refuse(429, "slow down", **{"retry-after": "30"}), good])
    _, rows, waits = go(fake, "--files", SHARK)
    assert waits == [2, 30] and fake.order == ["openrouter"] * 3 and rows[SHARK]["status"] == "ok"


def test_rate_limit_that_never_clears_moves_on(go):
    fake = FakeServices(openrouter=[refuse(429, "slow down")])
    _, rows, waits = go(fake, "--files", SHARK)
    assert waits == [2, 8, 16, 24] and fake.order == ["openrouter"] * 5 + ["groq"]


def test_a_wait_over_a_minute_counts_as_used_up(go):
    fake = FakeServices(openrouter=[refuse(429, "slow down", **{"retry-after": "3600"})])
    _, _, waits = go(fake, "--files", SHARK)
    assert waits == [] and fake.order == ["openrouter", "groq"]


@pytest.mark.parametrize("outcome, tries", [
    (refuse(404, "no such model"), 1),
    (refuse(410), 1),
    (refuse(402), 1),
    (refuse(503), 2),
    (httpx.ConnectError("no route"), 2),
    (httpx.ReadTimeout("silent"), 1),
    (httpx.Response(200, json={"error": {"code": 502, "message": "upstream"}}), 2),
    (httpx.Response(200, json={"choices": [{"message": {"content": "Sorry, I can't"}}]}), 2),
    (httpx.Response(200, json={"choices": [{"message": {"content": None}}]}), 2),
    (httpx.Response(200, text="<html>"), 2),
    (reply([{"file_name": SHARK, "price": 1}]), 2),
    (httpx.Response(400, json={"error": {"code": "json_validate_failed"}}), 2),
])
def test_other_problems_move_on(go, outcome, tries):
    fake = FakeServices(openrouter=[outcome])
    code, rows, _ = go(fake, "--files", SHARK)
    assert code == 0 and fake.order == ["openrouter"] * tries + ["groq"]
    assert rows[SHARK]["provider"] == "groq"


def test_a_service_that_only_keeps_the_line_open_is_left_behind(go, monkeypatch, capsys):
    clock = iter(range(0, 10**6, 20))  # 20 seconds pass between looks at the clock
    monkeypatch.setattr(models.time, "monotonic", lambda: next(clock))
    sent = []

    def blanks():
        while len(sent) < 1000:
            sent.append(1)
            yield b" "

    fake = FakeServices(openrouter=[lambda names: httpx.Response(200, content=blanks())])
    _, rows, waits = go(fake, "--files", SHARK)
    assert fake.order == ["openrouter", "groq"] and waits == [] and len(sent) < 10
    assert rows[SHARK]["provider"] == "groq"
    assert "no full answer within 90s. switching to groq" in capsys.readouterr().out


def test_ctrl_c_ends_without_a_traceback(monkeypatch, capsys):
    def stop(*_):
        raise KeyboardInterrupt
    monkeypatch.setattr(extract, "run", stop)
    monkeypatch.setattr("sys.argv", ["extract"])
    assert extract.main() == 130 and "Stopped by you" in capsys.readouterr().out


def test_a_service_without_a_key_is_skipped(go, capsys):
    fake = FakeServices()
    go(fake, "--files", SHARK, keys={"NVIDIA_KEY": "nv", "OPENROUTER_KEY": " "})
    assert fake.order == ["nvidia"]
    assert "openrouter: skipped, OPENROUTER_KEY is not set" in capsys.readouterr().out


def test_a_failed_check_never_switches(go):
    lie = right(SHARK) | {"price": 129.99, "price_quote": "Target Circle 360 price $129.99"}
    fake = FakeServices(openrouter=[reply([lie])])
    _, rows, _ = go(fake, "--files", SHARK)
    assert fake.order == ["openrouter"]
    assert rows[SHARK]["status"] == "check" and rows[SHARK]["price"] == ""
    assert "129.99" in rows[SHARK]["flags"]  # the rejected answer stays visible


def test_every_service_failing_keeps_all_rows_and_can_resume(go):
    fake = FakeServices(openrouter=[good, DAILY], groq=[DAILY], nvidia=[refuse(410)], zai=[refuse(401)])
    code, rows, _ = go(fake)
    assert code == 1 and len(rows) == 40
    assert sum(r["status"] == "failed" for r in rows.values()) == 35
    assert len(fake.calls) == 5  # no service is asked again after it stopped
    fake = FakeServices()
    code, rows, _ = go(fake)
    assert code == 0 and len(fake.calls) == 7 and sum(r["status"] == "failed" for r in rows.values()) == 2


def test_flagged_only_reads_only_flagged_rows(go):
    go(FakeServices())
    fake = FakeServices()
    go(fake, "--flagged-only")
    assert sorted(SAVED[n].copy_label for *_, names, _ in fake.calls for n in names) == ["RL-020", "RL-023", "RL-026"]
    dead = [refuse(410)]
    code, rows, _ = go(FakeServices(openrouter=dead, groq=dead, nvidia=dead, zai=dead), "--flagged-only")
    assert code == 1 and rows["target-87453619.md"]["price"] == "17.99"  # proven facts survive a failed second look


def test_swapped_missing_repeated_and_unknown_pages(go):
    a, b = right(SHARK), right(JBL)
    swapped = reply([a | {"file_name": JBL}, b | {"file_name": SHARK}])
    _, rows, _ = go(FakeServices(openrouter=[swapped]), "--files", SHARK, JBL)
    assert rows[SHARK]["price"] == rows[JBL]["price"] == ""
    odd = reply([a, a, right(PS5) | {"file_name": "made-up.md"}])
    _, rows, _ = go(FakeServices(openrouter=[odd]), "--files", SHARK, JBL)
    assert set(rows) == {SHARK, JBL}
    assert "twice" in rows[SHARK]["flags"] and "left this page out" in rows[JBL]["flags"]


def test_keys_are_never_printed_or_saved(go, tmp_path, capsys):
    fake = FakeServices(openrouter=[refuse(401, "bad key or-1"), refuse(401, "bad key or-2")])
    go(fake, "--files", SHARK)
    written = capsys.readouterr().out + "".join(p.read_text() for p in tmp_path.rglob("*") if p.is_file())
    assert "bad key [key]" in written and "or-1" not in written and "or-2" not in written


def test_every_service_gets_the_same_instructions_and_form(go):
    for service in SERVICES:
        fake = FakeServices()
        go(fake, "--files", SHARK, "--provider", service.name)
        body = fake.calls[0][3]
        assert body["model"] == service.model and "a price for one item in a pack" in body["messages"][0]["content"]
        if service.enforces_form:
            assert body["response_format"]["json_schema"]["strict"] is True
        else:
            assert '"members_only_quote"' in body["messages"][0]["content"]


def test_the_form_is_allowed_by_strict_mode():
    schema = Batch.model_json_schema()
    for part in (schema, *schema["$defs"].values()):
        assert part["additionalProperties"] is False and set(part["required"]) == set(part["properties"])


def test_pages_are_sent_word_for_word():
    content = messages_for(SERVICES[0], [SAVED[SHARK]])[1]["content"]
    assert SAVED[SHARK].text in content
