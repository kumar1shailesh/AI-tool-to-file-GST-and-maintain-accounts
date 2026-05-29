from __future__ import annotations

from pathlib import Path

from gst_ai.models import Invoice
from gst_ai.plugins.base import ExtractorPlugin
from gst_ai.plugins.registry import register_plugin


class ExcelExtractorPlugin(ExtractorPlugin):
    """XLSX extractor stub.

    Real implementation lazy-imports `openpyxl` and reads the first sheet
    using the same column names as the CSV plugin. Kept as a stub here so
    the plugin discovery path covers it without adding the heavy dependency
    to `requirements.txt`."""

    name = "excel"

    def invoices(self, path: str | Path) -> list[Invoice]:
        try:
            import openpyxl  # noqa: F401  (lazy)
        except ImportError:
            return []
        # Real parsing left as a 30-line exercise — see docs/data_formats.md.
        return []


register_plugin("extractor", "excel", ExcelExtractorPlugin)
