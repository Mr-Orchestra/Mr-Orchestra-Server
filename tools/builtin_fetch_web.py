"""fetch_web tool — crawl4ai fetch with Tavily fallback."""
from __future__ import annotations

from langchain_core.messages import HumanMessage
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI

from config.settings import settings
from prompts.builtin_tools import BUILTIN_TOOL_PROMPTS, WEB_FETCH_SUMMARIZE_TEMPLATE
from utils.common import build_error, build_ok

FETCH_WEB_SUMMARY_THRESHOLD = 4000
FETCH_WEB_MAX_CONTENT_CHARS = 100_000

try:
    from crawl4ai import AsyncWebCrawler, CacheMode, CrawlerRunConfig
    from crawl4ai.content_filter_strategy import PruningContentFilter
    from crawl4ai.markdown_generation_strategy import DefaultMarkdownGenerator
except ImportError:  # pragma: no cover
    AsyncWebCrawler = None
    CacheMode = None
    CrawlerRunConfig = None
    PruningContentFilter = None
    DefaultMarkdownGenerator = None

try:
    from tavily import TavilyClient
except ImportError:  # pragma: no cover
    TavilyClient = None


async def _fetch_with_crawl4ai(url: str) -> str:
    if AsyncWebCrawler is None:
        raise RuntimeError("crawl4ai is not installed.")

    crawler = AsyncWebCrawler()
    await crawler.start()
    try:
        markdown_generator = DefaultMarkdownGenerator(
            content_filter=PruningContentFilter(threshold=0.4, threshold_type="fixed")
        )
        config = CrawlerRunConfig(
            markdown_generator=markdown_generator,
            cache_mode=CacheMode.ENABLED,
        )
        result = await crawler.arun(url=url, config=config)
        return (result.markdown.fit_markdown or result.markdown.raw_markdown or "").strip()
    finally:
        await crawler.close()


def _fetch_with_tavily(url: str) -> str:
    if TavilyClient is None:
        raise RuntimeError("tavily-python is not installed.")
    if not settings.tavily_api_key:
        raise RuntimeError("Tavily API key is not configured.")

    client = TavilyClient(api_key=settings.tavily_api_key)
    response = client.extract(urls=[url])
    results = response.get("results", [])
    if not results:
        raise RuntimeError("Tavily extract returned no results.")
    content = (results[0].get("raw_content") or "").strip()
    if not content:
        raise RuntimeError("Tavily extract returned empty raw_content.")
    return content


async def _summarize_content(content: str, prompt: str) -> str:
    trimmed = content[:FETCH_WEB_MAX_CONTENT_CHARS]
    api_key = settings.web_fetch_summarize_model_api_key or settings.deepseek_api_key
    base_url = settings.web_fetch_summarize_model_base_url or settings.deepseek_base_url
    model_name = settings.web_fetch_summarize_model or settings.default_model

    summarizer = ChatOpenAI(
        api_key=api_key,
        base_url=base_url,
        model=model_name,
        streaming=False,
        temperature=0.0,
        max_tokens=5000,
    )
    summary_prompt = WEB_FETCH_SUMMARIZE_TEMPLATE.format(prompt=prompt, content=trimmed)
    response = await summarizer.ainvoke([HumanMessage(content=summary_prompt)])
    return response.content.strip()


@tool("fetch_web", description=BUILTIN_TOOL_PROMPTS["fetch_web"])
async def fetch_web(
    url: str,
    prompt: str,
) -> str:
    """Fetch and clean webpage content, summarizing long pages by prompt."""
    if not url or not url.startswith(("http://", "https://")):
        return build_error("url must start with http:// or https://.")
    if not prompt or not prompt.strip():
        return build_error("prompt is required.")

    normalized_url = url.replace("http://", "https://", 1) if url.startswith("http://") else url

    try:
        content = await _fetch_with_crawl4ai(normalized_url)
        source = "crawl4ai"
    except Exception as crawl_exc:
        try:
            content = _fetch_with_tavily(normalized_url)
            source = "tavily"
        except Exception as tavily_exc:
            return build_error(
                "Both crawl4ai and Tavily extract failed.",
                url=normalized_url,
                details={
                    "crawl4ai_error": str(crawl_exc),
                    "tavily_error": str(tavily_exc),
                },
            )

    was_summarized = False
    if len(content) > FETCH_WEB_SUMMARY_THRESHOLD:
        try:
            content = await _summarize_content(content, prompt)
            was_summarized = True
        except Exception:
            was_summarized = False

    return build_ok(
        url=normalized_url,
        source=source,
        was_summarized=was_summarized,
        content=content,
    )
