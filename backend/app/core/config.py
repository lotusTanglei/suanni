from __future__ import annotations

import os
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping


@dataclass(frozen=True)
class ModelSpec:
    provider: str
    model: str
    api_key_env: str | None = None
    base_url_env: str | None = None
    base_url: str | None = None
    default_headers: Mapping[str, str] | None = None


@dataclass(frozen=True)
class RoleSpec:
    pool: list[str]


@dataclass(frozen=True)
class AppConfig:
    models: dict[str, ModelSpec]
    roles: dict[str, RoleSpec]


def _project_root() -> Path:
    return Path(__file__).resolve().parents[2]


def load_config() -> AppConfig:
    config_path = Path(os.getenv("ROUND_TABLE_CONFIG_PATH") or (_project_root() / "config" / "models.toml"))
    data = tomllib.loads(config_path.read_text(encoding="utf-8"))

    models_raw: dict[str, Any] = data.get("models", {})
    roles_raw: dict[str, Any] = data.get("roles", {})

    models: dict[str, ModelSpec] = {}
    for key, spec in models_raw.items():
        models[key] = ModelSpec(
            provider=str(spec.get("provider", "")).strip(),
            model=str(spec.get("model", "")).strip(),
            api_key_env=spec.get("api_key_env"),
            base_url_env=spec.get("base_url_env"),
            base_url=spec.get("base_url"),
            default_headers=spec.get("default_headers"),
        )

    roles: dict[str, RoleSpec] = {}
    for role, spec in roles_raw.items():
        pool = spec.get("pool") or []
        roles[role] = RoleSpec(pool=list(pool))

    cfg = AppConfig(models=models, roles=roles)
    validate_config(cfg)
    return cfg


def validate_config(cfg: AppConfig) -> None:
    missing: list[str] = []

    for role_name, role in cfg.roles.items():
        if not role.pool:
            missing.append(f"roles.{role_name}.pool 为空")
        for model_key in role.pool:
            if model_key not in cfg.models:
                missing.append(f"roles.{role_name}.pool 引用未知模型: {model_key}")

    for model_key, model in cfg.models.items():
        if not model.provider:
            missing.append(f"models.{model_key}.provider 为空")
        if not model.model:
            missing.append(f"models.{model_key}.model 为空")

    if missing:
        raise ValueError("配置文件不合法: " + "; ".join(missing))


def resolve_api_key(model: ModelSpec) -> str | None:
    if not model.api_key_env:
        return None
    return os.getenv(model.api_key_env)


def resolve_base_url(model: ModelSpec) -> str | None:
    if model.base_url:
        return model.base_url
    if model.base_url_env:
        return os.getenv(model.base_url_env)
    return None
