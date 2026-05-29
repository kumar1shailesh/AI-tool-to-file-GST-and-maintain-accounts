from __future__ import annotations

from pathlib import Path

from gst_ai.models import Invoice
from gst_ai.plugins.base import ExtractorPlugin
from gst_ai.plugins.registry import register_plugin


class TallyExtractorPlugin(ExtractorPlugin):
    """Tally XML export stub.

    Tally exports invoices and ledgers as XML (`<TALLYMESSAGE>` blocks).
    Production version parses with `xml.etree.ElementTree` and maps voucher
    types to the `Invoice` model."""

    name = "tally"

    def invoices(self, path: str | Path) -> list[Invoice]:
        p = Path(path)
        if not p.exists():
            return []
        # Real implementation: walk TALLYMESSAGE → VOUCHER → LEDGERENTRIES.LIST
        return []


register_plugin("extractor", "tally", TallyExtractorPlugin)
