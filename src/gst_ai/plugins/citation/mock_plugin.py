from __future__ import annotations

from gst_ai.models import Citation
from gst_ai.plugins.base import CitationPlugin
from gst_ai.plugins.registry import register_plugin


class MockCitationPlugin(CitationPlugin):
    """Returns no citations — useful to test the QA engine's refusal path."""

    name = "mock"

    def search(self, question: str, top_k: int = 5) -> list[Citation]:
        return []


register_plugin("citation", "mock", MockCitationPlugin)
