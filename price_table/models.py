"""The form every model fills in, the services we can ask, and when to move to the next one."""
import json
import os
import re
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Literal

import httpx
from pydantic import BaseModel, ConfigDict, ValidationError, field_validator
from tenacity import Retrying, retry_if_exception

from page_store.fetcher import RETRY_WAITS_SECONDS

from .pages import Page

INSTRUCTIONS = Path(__file__).parent.parent / "prompts" / "read_page.md"
LONGEST_ANSWER_SECONDS = 90  # for one answer; a service that takes longer is left behind
LONGEST_ASKED_WAIT_SECONDS = 60  # a service that asks for longer is treated as used up


class PageFacts(BaseModel):
    """One page. Every box must be there; a fact the page doesn't state is null."""
    model_config = ConfigDict(extra="forbid")

    file_name: str
    price: float | None
    price_quote: str | None
    in_stock: Literal["yes", "no"] | None
    in_stock_quote: str | None
    pack_size: int | None
    pack_size_quote: str | None
    members_only: Literal["yes", "no"] | None
    members_only_quote: str | None

    @field_validator("*", mode="before")
    @classmethod
    def _blank_is_null(cls, value):
        return None if isinstance(value, str) and not value.strip() else value


class Batch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    pages: list[PageFacts]


@dataclass(frozen=True)
class Service:
    name: str
    url: str
    model: str
    key_names: tuple[str, ...]  # a later key is used only if the one before it is rejected
    enforces_form: bool = True
    options: dict = field(default_factory=dict)


# The order to use them in. Change a model here and nowhere else.
SERVICES = (
    Service("openrouter", "https://openrouter.ai/api/v1/chat/completions", "z-ai/glm-5.3:free",
            ("OPENROUTER_KEY", "OPENROUTER_SECOND_KEY"),
            options={"reasoning": {"effort": "low"}, "max_tokens": 16000,
                     "provider": {"require_parameters": True}}),
    # The two slow services are told not to think at length first. The checks are the same for all.
    # Groq counts the answer allowance towards its 8,000 tokens a minute, so keep it small.
    Service("groq", "https://api.groq.com/openai/v1/chat/completions", "openai/gpt-oss-120b",
            ("GROQ_KEY",), options={"reasoning_effort": "low", "max_completion_tokens": 4000}),
    Service("nvidia", "https://integrate.api.nvidia.com/v1/chat/completions",
            "nvidia/nemotron-3.5-super-vl-120b-a12b", ("NVIDIA_KEY",),
            options={"reasoning_effort": "none", "max_tokens": 4000}),
    Service("zai", "https://api.z.ai/api/paas/v4/chat/completions", "glm-4.7-flash",
            ("ZAI_KEY",), enforces_form=False,
            options={"thinking": {"type": "disabled"}, "max_tokens": 4000}),
)


class ServiceProblem(Exception):
    """The service can't go on. The message is safe to print and save: it never quotes the reply."""
    tries_again = 0


class KeyRejected(ServiceProblem):
    pass


class Unavailable(ServiceProblem):
    pass


class UsedUp(ServiceProblem):
    pass


class TooSlow(ServiceProblem):
    """Not tried again: a second wait as long would only hold up the run."""


class Down(ServiceProblem):
    tries_again = 1


class BadForm(ServiceProblem):
    tries_again = 1


class RateLimited(ServiceProblem):
    tries_again = len(RETRY_WAITS_SECONDS)

    def __init__(self, message: str, wait: float | None = None):
        super().__init__(message)
        self.wait = wait


class AllStopped(Exception):
    """No service is left."""


def messages_for(service: Service, pages: list[Page]) -> list[dict]:
    instructions = INSTRUCTIONS.read_text(encoding="utf-8").split("\n---\n", 1)[1].strip()
    if not service.enforces_form:
        instructions += ("\n\nAnswer with JSON only, in exactly this form. Use null for an empty box.\n"
                         + json.dumps(Batch.model_json_schema()))
    sent = "\n\n".join(f'<page file_name="{p.file_name}">\n{p.text}\n</page>' for p in pages)
    return [{"role": "system", "content": instructions}, {"role": "user", "content": sent}]


def _problem(status: int, body: str, retry_after: str | None) -> ServiceProblem:
    if status in (401, 403):
        return KeyRejected(f"key rejected (HTTP {status})")
    if "json_validate_failed" in body:  # Groq's way of saying the model didn't fill in the form
        return BadForm("the answer didn't fit the form")
    if status == 429:
        wait = float(retry_after) if re.fullmatch(r"\d+(\.\d+)?", retry_after or "") else None
        daily = re.search(r"per[\s-]day|daily|\b[RT]PD\b|insufficient balance|exceeded your current quota", body, re.I)
        if daily or (wait or 0) > LONGEST_ASKED_WAIT_SECONDS:
            return UsedUp("free limit used up (HTTP 429)")
        return RateLimited("rate limited (HTTP 429)", wait)
    if status >= 500 or status == 408:
        return Down(f"service is down (HTTP {status})")
    if status == 402:
        return UsedUp("no credit left (HTTP 402)")
    return Unavailable(f"request refused, the model may be gone (HTTP {status})")


def _say_why(service: Service, key: str, reply: httpx.Response) -> None:
    """Show the service's own words on screen, without the key. They are never saved in the table."""
    try:
        error = reply.json()["error"]
        words = error["message"] if isinstance(error, dict) else error
    except (ValueError, KeyError, TypeError):
        words = reply.text
    print(f"      {service.name} says: {' '.join(str(words).split()).replace(key, '[key]')[:200]}", flush=True)


def post_once(client: httpx.Client, service: Service, key: str, pages: list[Page]) -> Batch:
    """One request. Returns a filled-in form or raises a ServiceProblem."""
    answer_form = {"type": "json_object"}
    if service.enforces_form:
        answer_form = {"type": "json_schema", "json_schema": {
            "name": "price_facts", "strict": True, "schema": Batch.model_json_schema()}}
    too_slow = TooSlow(f"no full answer within {LONGEST_ANSWER_SECONDS}s")
    started, body = time.monotonic(), b""
    try:
        with client.stream("POST", service.url, headers={"Authorization": f"Bearer {key}"}, json={
                "model": service.model, "messages": messages_for(service, pages),
                "temperature": 0, "response_format": answer_form, **service.options}) as head:
            # The client's own timeout only notices silence. A service can also send blanks to keep
            # the line open, so the total is limited here too.
            for chunk in head.iter_bytes():
                body += chunk
                if time.monotonic() - started > LONGEST_ANSWER_SECONDS:
                    raise too_slow
        reply = httpx.Response(head.status_code, content=body)
    except httpx.ReadTimeout:
        raise too_slow from None
    except httpx.HTTPError as error:
        raise Down(f"could not reach the service ({type(error).__name__})") from None
    if reply.status_code != 200:
        _say_why(service, key, reply)
        raise _problem(reply.status_code, reply.text, head.headers.get("retry-after"))
    try:
        data = reply.json()
        # OpenRouter can answer 200 and put the real error inside.
        error = data.get("error") or (data.get("choices") or [{}])[0].get("error")
        if error:
            code = error.get("code")
            raise _problem(code if isinstance(code, int) else 500, json.dumps(error), None)
        content = data["choices"][0]["message"]["content"]
        content = re.sub(r"^\s*```(?:json)?\s*|\s*```\s*$", "", content)
        return Batch.model_validate_json(content)
    except (ValidationError, ValueError, KeyError, IndexError, TypeError, AttributeError):
        raise BadForm("the answer didn't fit the form") from None


def ask(client, service: Service, key: str, pages: list[Page], sleep: Callable) -> Batch:
    """Ask once, and again only for problems that can clear: see `tries_again`."""
    tries: dict[type, int] = {}

    def again(error: BaseException) -> bool:
        if not isinstance(error, ServiceProblem):
            return False
        tries[type(error)] = tries.get(type(error), 0) + 1
        return tries[type(error)] <= error.tries_again

    def wait(state) -> float:
        error = state.outcome.exception()
        if not isinstance(error, RateLimited):
            return RETRY_WAITS_SECONDS[0]
        return max(RETRY_WAITS_SECONDS[tries[RateLimited] - 1], error.wait or 0)

    def say(state) -> None:
        print(f"      {service.name}: {state.outcome.exception()}, trying again in "
              f"{state.next_action.sleep:.0f}s", flush=True)

    return Retrying(retry=retry_if_exception(again), wait=wait, before_sleep=say, sleep=sleep,
                    reraise=True)(post_once, client, service, key, pages)


class Reader:
    """Reads batches with the first service that can, and never goes back to one that stopped."""

    def __init__(self, client, services, sleep: Callable, keys=os.environ):
        self.client, self.sleep = client, sleep
        self.left, self.stopped = [], []
        for service in services:
            found = [(name, keys[name].strip()) for name in service.key_names if (keys.get(name) or "").strip()]
            if found:
                self.left.append((service, found))
            else:
                print(f"{service.name}: skipped, {service.key_names[0]} is not set")
                self.stopped.append(f"{service.name}: no key")

    def read(self, pages: list[Page]) -> tuple[Batch, Service]:
        while self.left:
            service, keys = self.left[0]
            try:
                return ask(self.client, service, keys[0][1], pages, self.sleep), service
            except ServiceProblem as problem:
                if isinstance(problem, KeyRejected) and len(keys) > 1:
                    print(f"      {service.name}: {keys[0][0]} rejected, using {keys[1][0]}", flush=True)
                    del keys[0]
                    continue
                self.left.pop(0)
                self.stopped.append(f"{service.name}: {problem}")
                after = f"switching to {self.left[0][0].name} ({self.left[0][0].model})" if self.left else "no service left"
                print(f"      {service.name} stopped: {problem}. {after}", flush=True)
        raise AllStopped("; ".join(self.stopped))
