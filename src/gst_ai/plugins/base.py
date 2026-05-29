from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

from gst_ai.models import Citation, GSTR2BRow, Invoice


class LLMPlugin(ABC):
    name: str = "base_llm"

    @abstractmethod
    def generate(self, prompt: str, system: str | None = None) -> str: ...


class ExtractorPlugin(ABC):
    """Pluggable invoice / GSTR-2B parser. Each concrete plugin reads its
    own file format (CSV, XLSX, PDF, Tally XML) and yields normalised
    `Invoice` / `GSTR2BRow` objects."""

    name: str = "base_extractor"

    @abstractmethod
    def invoices(self, path: str | Path) -> list[Invoice]: ...

    def gstr2b(self, path: str | Path) -> list[GSTR2BRow]:
        # Optional — only the csv plugin implements it in this build.
        return []


class CitationPlugin(ABC):
    """Pluggable citation retriever. Returns the top-k most relevant
    sections for a free-text question. The QA engine refuses to answer if
    this returns an empty list."""

    name: str = "base_citation"

    @abstractmethod
    def search(self, question: str, top_k: int = 5) -> list[Citation]: ...


class NotificationPlugin(ABC):
    name: str = "base_notify"

    @abstractmethod
    def send(self, *, subject: str, body: str, **meta) -> bool: ...
