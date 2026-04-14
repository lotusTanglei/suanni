from __future__ import annotations

from typing import Any

from langchain_openai import ChatOpenAI


class LLMConfigError(RuntimeError):
    pass


def create_chat_model(*, model: str, temperature: float, api_key: str | None, base_url: str | None) -> Any:
    if not api_key:
        raise LLMConfigError("缺少 api_key（BYOK 模式要求必须提供）")
    kwargs: dict[str, Any] = {"model": model, "temperature": temperature, "api_key": api_key}
    if base_url:
        kwargs["base_url"] = base_url
    return ChatOpenAI(**kwargs)
