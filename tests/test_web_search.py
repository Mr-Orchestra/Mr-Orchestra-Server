import json

import tools.builtin_web_search as builtin_web_search


def _parse(result: str) -> dict:
    return json.loads(result)


def test_web_search_uses_ddgs(monkeypatch):
    monkeypatch.setattr(
        builtin_web_search,
        "_ddgs_search",
        lambda query, max_results: [{"title": "A", "href": "https://example.com", "body": "snippet"}],
    )

    result = _parse(builtin_web_search.web_search.invoke({"query": "langgraph"}))

    assert result["status"] == "ok"
    assert result["provider"] == "ddgs"
    assert result["results"][0]["title"] == "A"


def test_web_search_falls_back_to_tavily(monkeypatch):
    monkeypatch.setattr(
        builtin_web_search,
        "_ddgs_search",
        lambda query, max_results: (_ for _ in ()).throw(RuntimeError("ddgs failed")),
    )
    monkeypatch.setattr(
        builtin_web_search,
        "_tavily_search",
        lambda query, max_results, allowed_domains, blocked_domains: [
            {"title": "B", "url": "https://tavily.com", "content": "snippet"}
        ],
    )

    result = _parse(builtin_web_search.web_search.invoke({"query": "langgraph"}))

    assert result["status"] == "ok"
    assert result["provider"] == "tavily"


def test_web_search_filters_domains(monkeypatch):
    monkeypatch.setattr(
        builtin_web_search,
        "_ddgs_search",
        lambda query, max_results: [
            {"title": "A", "href": "https://docs.python.org/3/", "body": "good"},
            {"title": "B", "href": "https://example.com", "body": "bad"},
        ],
    )

    result = _parse(
        builtin_web_search.web_search.invoke(
            {"query": "python", "allowed_domains": ["docs.python.org"]}
        )
    )

    assert result["status"] == "ok"
    assert result["count"] == 1
    assert result["results"][0]["url"] == "https://docs.python.org/3/"


def test_web_search_rejects_conflicting_filters():
    result = _parse(
        builtin_web_search.web_search.invoke(
            {"query": "python", "allowed_domains": ["a.com"], "blocked_domains": ["b.com"]}
        )
    )

    assert result["status"] == "error"
