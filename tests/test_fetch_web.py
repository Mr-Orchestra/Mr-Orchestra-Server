import json
import os

import pytest

import tools.builtin_fetch_web as builtin_fetch_web


def _parse(result: str) -> dict:
    return json.loads(result)


@pytest.mark.asyncio
async def test_fetch_web_returns_short_content(monkeypatch):
    monkeypatch.setattr(builtin_fetch_web, "_fetch_with_crawl4ai", lambda url: _async_value("short"))

    result = _parse(
        await builtin_fetch_web.fetch_web.ainvoke({"url": "https://example.com", "prompt": "summarize"})
    )

    assert result["status"] == "ok"
    assert result["source"] == "crawl4ai"
    assert result["was_summarized"] is False
    assert result["content"] == "short"


@pytest.mark.asyncio
async def test_fetch_web_summarizes_long_content(monkeypatch):
    monkeypatch.setattr(
        builtin_fetch_web,
        "_fetch_with_crawl4ai",
        lambda url: _async_value("x" * 5000),
    )
    monkeypatch.setattr(
        builtin_fetch_web,
        "_summarize_content",
        lambda content, prompt: _async_value("summary"),
    )

    result = _parse(
        await builtin_fetch_web.fetch_web.ainvoke({"url": "https://example.com", "prompt": "summarize"})
    )

    assert result["status"] == "ok"
    assert result["was_summarized"] is True
    assert result["content"] == "summary"


@pytest.mark.asyncio
async def test_fetch_web_falls_back_to_tavily(monkeypatch):
    async def raise_crawl(url: str) -> str:
        raise RuntimeError("crawl failed")

    monkeypatch.setattr(builtin_fetch_web, "_fetch_with_crawl4ai", raise_crawl)
    monkeypatch.setattr(builtin_fetch_web, "_fetch_with_tavily", lambda url: "fallback content")

    result = _parse(
        await builtin_fetch_web.fetch_web.ainvoke({"url": "https://example.com", "prompt": "summarize"})
    )

    assert result["status"] == "ok"
    assert result["source"] == "tavily"


@pytest.mark.asyncio
async def test_fetch_web_errors_when_all_fetchers_fail(monkeypatch):
    async def raise_crawl(url: str) -> str:
        raise RuntimeError("crawl failed")

    monkeypatch.setattr(builtin_fetch_web, "_fetch_with_crawl4ai", raise_crawl)
    monkeypatch.setattr(
        builtin_fetch_web,
        "_fetch_with_tavily",
        lambda url: (_ for _ in ()).throw(RuntimeError("tavily failed")),
    )

    result = _parse(
        await builtin_fetch_web.fetch_web.ainvoke({"url": "https://example.com", "prompt": "summarize"})
    )

    assert result["status"] == "error"
    assert "Both crawl4ai and Tavily extract failed" in result["message"]


@pytest.mark.asyncio
async def test_fetch_web_rejects_invalid_url():
    result = _parse(await builtin_fetch_web.fetch_web.ainvoke({"url": "ftp://bad", "prompt": "x"}))

    assert result["status"] == "error"


@pytest.mark.asyncio
async def test_fetch_web_integration_optional():
    if os.getenv("RUN_WEB_INTEGRATION") != "1":
        pytest.skip("integration disabled")

    result = _parse(
        await builtin_fetch_web.fetch_web.ainvoke(
            {"url": "https://docs.python.org/3/library/asyncio.html", "prompt": "What is asyncio.run?"}
        )
    )

    assert result["status"] == "ok"


async def _async_value(value: str) -> str:
    return value
