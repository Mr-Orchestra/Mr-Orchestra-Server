"""
Model configuration — create ChatOpenAI instances by provider detection.
"""
from langchain_openai import ChatOpenAI

from config.settings import settings


def init_model(
    model: str = "",
    temperature: float = 0.2,
    max_tokens: int = 4096,
    streaming: bool = True,
) -> ChatOpenAI:
    """
    Create a ChatOpenAI instance. Infers provider from model ID string.
    Falls back to settings.default_model when model is empty.
    """
    model = model or settings.default_model
    m = model.lower()

    if "deepseek" in m:
        return ChatOpenAI(
            api_key=settings.deepseek_api_key,
            base_url=settings.deepseek_base_url,
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,
            streaming=streaming,
        )
    elif "kimi" in m or "moonshot" in m:
        return ChatOpenAI(
            api_key=settings.moonshot_api_key,
            base_url=settings.moonshot_base_url,
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,
            streaming=streaming,
        )
    elif "glm" in m or "zhipu" in m:
        return ChatOpenAI(
            api_key=settings.zhipuai_api_key,
            base_url=settings.zhipuai_base_url,
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,
            streaming=streaming,
        )
    elif "qwen" in m or "dashscope" in m:
        return ChatOpenAI(
            api_key=settings.dashscope_api_key,
            base_url=settings.dashscope_base_url,
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,
            streaming=streaming,
        )
    elif "gemini" in m:
        return ChatOpenAI(
            api_key=settings.gemini_api_key,
            base_url=settings.gemini_base_url,
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,
            streaming=streaming,
        )
    else:
        raise ValueError(f"Unknown model: {model}")
