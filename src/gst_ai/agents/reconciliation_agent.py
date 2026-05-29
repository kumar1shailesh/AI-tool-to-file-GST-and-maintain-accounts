from __future__ import annotations

from gst_ai.agents.base import BaseAgent
from gst_ai.engine import ReconciliationEngine
from gst_ai.models import GSTR2BRow, Invoice, ReconResult


class ReconciliationAgent(BaseAgent):
    name = "reconciliation"

    def __init__(self) -> None:
        super().__init__()
        self.engine = ReconciliationEngine()

    def reconcile(
        self,
        purchase_invoices: list[Invoice],
        gstr2b_rows: list[GSTR2BRow],
        period: str,
    ) -> ReconResult:
        result = self.engine.reconcile(purchase_invoices, gstr2b_rows, period=period)
        self.audit("reconciled", {
            "period": period,
            "rows": len(result.rows),
            "by_status": result.summary,
        })
        return result
