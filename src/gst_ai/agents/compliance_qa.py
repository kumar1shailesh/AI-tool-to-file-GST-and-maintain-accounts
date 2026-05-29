from __future__ import annotations

from gst_ai.agents.base import BaseAgent
from gst_ai.config import selected_plugin
from gst_ai.engine import QAEngine
from gst_ai.models import QAResponse
from gst_ai.plugins import get_plugin


class ComplianceQAAgent(BaseAgent):
    """Citation-enforced QA over GST / Income-tax / Companies Act."""

    name = "compliance_qa"

    def __init__(self) -> None:
        super().__init__()
        llm_name = selected_plugin("llm") or "mock"
        citation_name = selected_plugin("citation") or "local_corpus"
        self.llm = get_plugin("llm", llm_name)
        self.citation = get_plugin("citation", citation_name)
        self.engine = QAEngine(citation_plugin=self.citation, llm_plugin=self.llm)

    def ask(self, question: str) -> QAResponse:
        resp = self.engine.ask(question)
        self.audit("qa", {
            "question": question[:200],
            "refused": resp.refused,
            "reason": resp.reason,
            "citation_count": len(resp.citations),
        })
        return resp
