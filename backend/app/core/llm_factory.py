from __future__ import annotations

import random
from typing import Any

from langchain_openai import ChatOpenAI

from app.core.config import AppConfig, ModelSpec, load_config, resolve_api_key, resolve_base_url


class LLMConfigError(RuntimeError):
    pass


_CONFIG: AppConfig | None = None


def get_config() -> AppConfig:
    global _CONFIG
    if _CONFIG is None:
        _CONFIG = load_config()
    return _CONFIG


def pick_model_key(role: str) -> str:
    cfg = get_config()
    role_spec = cfg.roles.get(role)
    if not role_spec or not role_spec.pool:
        raise LLMConfigError(f"未配置 role={role} 的模型池")
    return random.choice(role_spec.pool)


def create_chat_model(*, model_key: str, temperature: float) -> Any:
    cfg = get_config()
    spec = cfg.models.get(model_key)
    if spec is None:
        raise LLMConfigError(f"未知模型: {model_key}")
    return _create_from_spec(spec, temperature=temperature)


def get_chat_model(*, role: str, temperature: float, model_key: str | None = None) -> Any:
    return create_chat_model(model_key=model_key or pick_model_key(role), temperature=temperature)


def _create_from_spec(spec: ModelSpec, *, temperature: float) -> Any:
    api_key = resolve_api_key(spec)
    base_url = resolve_base_url(spec)

    if spec.api_key_env and not api_key:
        raise LLMConfigError(f"缺少环境变量 {spec.api_key_env}（provider={spec.provider}, model={spec.model}）")

    provider = spec.provider.lower()
    if provider in {"openai", "openai_compatible"}:
        kwargs: dict[str, Any] = {"model": spec.model, "temperature": temperature}
        if api_key:
            kwargs["api_key"] = api_key
        if base_url:
            kwargs["base_url"] = base_url
        if spec.default_headers:
            kwargs["default_headers"] = dict(spec.default_headers)
        return ChatOpenAI(**kwargs)

    raise LLMConfigError(f"当前未实现 provider={spec.provider}。请改为 openai/openai_compatible 或补充对应适配器。")
