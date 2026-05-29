from __future__ import annotations

from gst_ai.agents.base import BaseAgent
from gst_ai.agents.bookkeeper import BookkeeperAgent
from gst_ai.agents.compliance_qa import ComplianceQAAgent
from gst_ai.agents.gst_filer import GSTFilerAgent
from gst_ai.agents.reconciliation_agent import ReconciliationAgent
from gst_ai.agents.tax_advisor import TaxAdvisorAgent
from gst_ai.config import selected_plugin
from gst_ai.models import Invoice, ReconResult
from gst_ai.plugins import get_plugin


class Orchestrator(BaseAgent):
    name = "orchestrator"

    def __init__(self) -> None:
        super().__init__()
        ext_name = selected_plugin("extractor") or "csv"
        self.extractor = get_plugin("extractor", ext_name)
        self.bookkeeper = BookkeeperAgent()
        self.gst_filer = GSTFilerAgent()
        self.reconciler = ReconciliationAgent()
        self.tax_advisor = TaxAdvisorAgent()
        self.qa = ComplianceQAAgent()

    # ─────────────────────────── high-level workflows ───────────────────────
    def ingest_invoices(self, path: str) -> list[Invoice]:
        invs = self.extractor.invoices(path)
        self.bookkeeper.post_invoices(invs)
        return invs

    def reconcile_period(
        self, ledger_invoices: list[Invoice], gstr2b_path: str, period: str,
    ) -> ReconResult:
        rows = self.extractor.gstr2b(gstr2b_path)
        return self.reconciler.reconcile(ledger_invoices, rows, period=period)

    def prepare_returns(self, invoices: list[Invoice], period: str) -> dict:
        gstr1 = self.gst_filer.prepare_gstr1(invoices, period)
        gstr3b = self.gst_filer.prepare_gstr3b(invoices, period)
        return {"gstr1": gstr1.model_dump(), "gstr3b": gstr3b.model_dump()}
