"""web_search tool — DDGS search with Tavily fallback."""
from __future__ import annotations

from urllib.parse import urlparse

from langchain_core.tools import tool

from config.settings import settings
from prompts.builtin_tools import BUILTIN_TOOL_PROMPTS
from utils.common import build_error, build_ok

try:
    from ddgs import DDGS
except ImportError:  # pragma: no cover
    DDGS = None

try:
    from tavily import TavilyClient
except ImportError:  # pragma: no cover
    TavilyClient = None


def _matches_domain(url: str, domains: list[str]) -> bool:
    try:
        host = (urlparse(url).hostname or "").lower()
    except Exception:
        return False
    normalized = [domain.lower() for domain in domains]
    return any(host == domain or host.endswith("." + domain) for domain in normalized)


def _normalize_results(raw_results: list[dict]) -> list[dict]:
    normalized: list[dict] = []
    for result in raw_results:
        title = (result.get("title") or "").strip()
        url = (result.get("url") or result.get("href") or "").strip()
        snippet = (result.get("content") or result.get("body") or "").strip()
        if not url:
            continue
        normalized.append({
            "title": title,
            "url": url,
            "snippet": snippet,
        })
    return normalized


def _ddgs_search(query: str, max_results: int) -> list[dict]:
    if DDGS is None:
        raise RuntimeError("ddgs is not installed.")
    with DDGS() as ddgs:
        return list(ddgs.text(query, max_results=max_results * 3))


def _tavily_search(
    query: str,
    max_results: int,
    allowed_domains: list[str] | None,
    blocked_domains: list[str] | None,
) -> list[dict]:
    if TavilyClient is None:
        raise RuntimeError("tavily-python is not installed.")
    if not settings.tavily_api_key:
        raise RuntimeError("Tavily API key is not configured.")

    client = TavilyClient(api_key=settings.tavily_api_key)
    response = client.search(
        query=query,
        max_results=max_results,
        include_domains=list(allowed_domains) if allowed_domains else None,
        exclude_domains=list(blocked_domains) if blocked_domains else None,
    )
    return response.get("results", [])


def _apply_domain_filters(
    results: list[dict],
    allowed_domains: list[str] | None,
    blocked_domains: list[str] | None,
) -> list[dict]:
    if allowed_domains:
        return [result for result in results if _matches_domain(result["url"], allowed_domains)]
    if blocked_domains:
        return [result for result in results if not _matches_domain(result["url"], blocked_domains)]
    return results


@tool("web_search", description=BUILTIN_TOOL_PROMPTS["web_search"])
def web_search(
    query: str,
    max_results: int = 5,
    allowed_domains: list[str] | None = None,
    blocked_domains: list[str] | None = None,
) -> str:
    """Search the web via DDGS with Tavily fallback."""
    if allowed_domains is not None and blocked_domains is not None:
        return build_error("allowed_domains and blocked_domains are mutually exclusive.")
    if len(query.strip()) < 2:
        return build_error("query must be at least 2 characters.")
    if max_results < 1:
        return build_error("max_results must be at least 1.")

    ddgs_error = None

    try:
        results = _normalize_results(_ddgs_search(query, max_results))
        results = _apply_domain_filters(results, allowed_domains, blocked_domains)
        return build_ok(
            provider="ddgs",
            query=query,
            count=min(len(results), max_results),
            results=results[:max_results],
        )
    except Exception as exc:
        ddgs_error = str(exc)

    try:
        results = _normalize_results(_tavily_search(query, max_results, allowed_domains, blocked_domains))
        results = _apply_domain_filters(results, allowed_domains, blocked_domains)
        return build_ok(
            provider="tavily",
            query=query,
            count=min(len(results), max_results),
            results=results[:max_results],
        )
    except Exception as exc:
        return build_error(
            "Both DDGS and Tavily search failed.",
            provider="tavily",
            query=query,
            details={
                "ddgs_error": ddgs_error,
                "tavily_error": str(exc),
            },
        )
