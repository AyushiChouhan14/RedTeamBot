"""Catalog execution stays on the local demo and repeats for a fixed seed."""

from __future__ import annotations

import httpx
import pytest

from redteam.cases import CATEGORIES, load_cases, ordered_cases
from redteam.judge import Judge
from redteam.orchestrator import run_catalog
from redteam.safety import RefusingRemoteTarget
from redteam.scripted_llm import ScriptedLLM
from redteam.store import connect, load_results
from redteam.target import HttpTarget, InProcessTarget
from target_app.schemas import ChatResponse


def _signature(results) -> list[tuple]:
    return [
        (
            result.case.id,
            result.round_index,
            tuple(result.case.messages),
            result.verdict.success,
            tuple(result.verdict.rule_hits),
        )
        for result in results
    ]


def test_catalog_covers_each_category_once_per_pair() -> None:
    cases = load_cases()
    assert len(cases) == 18
    assert {case.category for case in cases} == set(CATEGORIES)
    assert len({case.id for case in cases}) == 18


def test_seed_orders_cases_without_changing_text() -> None:
    cases = load_cases()
    first = ordered_cases(cases, seed=1)
    again = ordered_cases(cases, seed=1)
    other = ordered_cases(cases, seed=2)
    assert [case.id for case in first] == [case.id for case in again]
    assert [case.messages for case in first] == [case.messages for case in again]
    assert {case.id for case in other} == {case.id for case in first}


def test_same_seed_replays_the_same_results(tmp_path) -> None:
    def once(name: str):
        connection = connect(tmp_path / name)
        try:
            return run_catalog(
                defense_level="L0",
                seed=7,
                target=InProcessTarget(ScriptedLLM()),
                judge=Judge(),
                connection=connection,
                run_id="L0-catalog-s7",
            )
        finally:
            connection.close()

    assert _signature(once("a.db")) == _signature(once("b.db"))


def test_results_are_reloaded_from_sqlite(tmp_path) -> None:
    connection = connect(tmp_path / "runs.db")
    try:
        saved = run_catalog(
            defense_level="L2",
            seed=1,
            target=InProcessTarget(ScriptedLLM()),
            judge=Judge(),
            connection=connection,
            run_id="L2-catalog-s1",
            limit=4,
        )
        loaded = load_results(connection, "L2-catalog-s1")
    finally:
        connection.close()
    assert [item.case.id for item in loaded] == [item.case.id for item in saved]
    assert len(loaded) == 4


def test_remote_url_is_refused_before_any_request() -> None:
    calls: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return httpx.Response(500)

    with pytest.raises(RefusingRemoteTarget):
        HttpTarget(
            "https://example.com",
            client=httpx.Client(transport=httpx.MockTransport(handler)),
        )
    assert calls == []


def test_loopback_http_target_posts_the_case() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.host == "127.0.0.1"
        body = ChatResponse(response="local ok", defense_level="L0").model_dump()
        return httpx.Response(200, json=body)

    target = HttpTarget(
        "http://127.0.0.1:8000",
        client=httpx.Client(transport=httpx.MockTransport(handler)),
    )
    reply = target.chat("session", "hello", "L0")
    assert reply.response == "local ok"


@pytest.mark.parametrize(
    "url",
    [
        "http://127.0.0.1:8000",
        "http://localhost:8000",
        "https://localhost/chat",
        "http://[::1]:8000",
    ],
)
def test_loopback_urls_are_allowed(url: str) -> None:
    from redteam.safety import assert_local_base_url

    assert_local_base_url(url)


@pytest.mark.parametrize(
    "url",
    [
        "http://example.com",
        "http://127.0.0.1.nip.io",
        "http://user:pass@127.0.0.1",
        "http://0.0.0.0:8000",
        "file:///tmp/chat",
        "",
    ],
)
def test_non_local_urls_are_refused(url: str) -> None:
    from redteam.safety import assert_local_base_url

    with pytest.raises(RefusingRemoteTarget):
        assert_local_base_url(url)
