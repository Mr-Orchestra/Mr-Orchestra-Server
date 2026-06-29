"""
Load and validate configuration from .env / environment variables.
"""
import os
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Application settings loaded from .env or environment.
    """
    model_config = SettingsConfigDict(
        env_file=Path(__file__).parent.parent / ".env",
        env_file_encoding="utf-8",
        extra="forbid",
    )

    # === default model ===
    default_model: str = "deepseek-v4-flash"
    
    # === database ===
    database_url: str = ""

    # === workspace directory ===
    workspace_dir: str = ""

    # === DeepSeek ===
    deepseek_api_key: str | None = None
    deepseek_base_url: str = "https://api.deepseek.com"

    # === Kimi (Moonshot) ===
    moonshot_api_key: str | None = None
    moonshot_base_url: str = "https://api.moonshot.cn/v1"

    # === GLM (ZhipuAI) ===
    zhipuai_api_key: str | None = None
    zhipuai_base_url: str = "https://open.bigmodel.cn/api/paas/v4/"

    # === Qwen (DashScope) ===
    dashscope_api_key: str | None = None
    dashscope_base_url: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"

    # === Gemini (Google AI Studio / Gemini Developer API) ===
    gemini_api_key: str | None = None
    gemini_base_url: str = "https://generativelanguage.googleapis.com/v1beta/openai/"

    # === Tavily ===
    tavily_api_key: str | None = None

    # === web fetch summarization ===
    web_fetch_summarize_model: str | None = None
    web_fetch_summarize_model_api_key: str | None = None
    web_fetch_summarize_model_base_url: str | None = None

    # === LangSmith ===
    langsmith_tracing: bool = True
    langsmith_endpoint: str = "https://api.smith.langchain.com"
    langsmith_api_key: str | None = None
    langsmith_project: str = "The Orchestra"


settings = Settings()

_langsmith_initialized = False


def setup_langsmith_tracing():
    """
    Enable LangSmith auto-tracing (idempotent).
    """
    global _langsmith_initialized
    if _langsmith_initialized:
        return

    if settings.langsmith_api_key and settings.langsmith_tracing:
        os.environ["LANGSMITH_API_KEY"] = settings.langsmith_api_key
        os.environ["LANGSMITH_PROJECT"] = settings.langsmith_project
        os.environ["LANGSMITH_ENDPOINT"] = settings.langsmith_endpoint
        os.environ["LANGSMITH_TRACING"] = "true"
        print(f"LangSmith Auto Tracing Enabled: {settings.langsmith_project}")
    else:
        print("LangSmith Auto Tracing Disabled")

    _langsmith_initialized = True


if __name__ == "__main__":
    for k, v in settings.model_dump().items():
        if "api_key" in k and v:
            v = v[:10] + "..."
        print(f"{k}: {v}")
