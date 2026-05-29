from __future__ import annotations

from pathlib import Path

from gst_ai.models import Invoice
from gst_ai.plugins.base import ExtractorPlugin
from gst_ai.plugins.registry import register_plugin


class PDFExtractorPlugin(ExtractorPlugin):
    """PDF extractor stub.

    Production version lazy-imports `pdfplumber`, extracts a page's text +
    tables, and matches it against known invoice templates with regex or a
    small LLM call. The stub here exists so the registry is complete."""

    name = "pdf"

    def invoices(self, path: str | Path) -> list[Invoice]:
        try:
            import pdfplumber  # noqa: F401
        except ImportError:
            return []
        return []


register_plugin("extractor", "pdf", PDFExtractorPlugin)
