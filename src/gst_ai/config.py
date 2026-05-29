from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    gst_api_key: str | None = None
    gst_config_path: str = str(REPO_ROOT / "configs" / "default.yaml")

    host: str = "127.0.0.1"
    port: int = 8400
    disable_auth: bool = False

    ollama_base_url: str = "http://localhost:11434"
    openai_api_key: str | None = None
    anthropic_api_key: str | None = None

    submit_to_gstn: bool = False
    firm_name: str | None = None
    firm_gstin: str | None = None


settings = Settings()


@lru_cache(maxsize=1)
def load_main_config() -> dict[str, Any]:
    path = Path(settings.gst_config_path)
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh) or {}
    return data if isinstance(data, dict) else {}


def _load(name: str) -> dict[str, Any]:
    path = REPO_ROOT / "configs" / name
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh) or {}
    return data if isinstance(data, dict) else {}


@lru_cache(maxsize=1)
def load_chart_of_accounts() -> dict[str, Any]:
    return _load("chart_of_accounts.yaml")


@lru_cache(maxsize=1)
def load_tax_rates() -> dict[str, Any]:
    return _load("tax_rates.yaml")


@lru_cache(maxsize=1)
def load_reconciliation_rules() -> dict[str, Any]:
    return _load("reconciliation_rules.yaml")


@lru_cache(maxsize=1)
def load_citation_sources() -> dict[str, Any]:
    return _load("citation_sources.yaml")


def selected_plugin(category: str) -> str:
    return ((load_main_config().get("plugins") or {}).get(category)) or ""


def llm_settings(provider: str) -> dict[str, Any]:
    return (load_main_config().get("llm") or {}).get(provider) or {}


def qa_config() -> dict[str, Any]:
    return load_main_config().get("qa") or {}


def firm_info() -> dict[str, Any]:
    return load_main_config().get("firm") or {}


def can_submit_to_gstn() -> bool:
    """Always False unless BOTH env + YAML opt in."""
    return bool(settings.submit_to_gstn) and bool(load_main_config().get("submit_to_gstn", False))
