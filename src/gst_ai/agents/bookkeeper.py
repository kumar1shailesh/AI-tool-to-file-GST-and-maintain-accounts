from __future__ import annotations

from gst_ai.agents.base import BaseAgent
from gst_ai.engine import LedgerEngine
from gst_ai.models import Invoice


class BookkeeperAgent(BaseAgent):
    name = "bookkeeper"

    def __init__(self) -> None:
        super().__init__()
        self.ledger = LedgerEngine()

    def post_invoices(self, invoices: list[Invoice]) -> dict:
        posted: list[str] = []
        for inv in invoices:
            try:
                je = self.ledger.post_invoice(inv)
                posted.append(je.entry_id)
            except Exception as exc:
                self.audit("post_failed", {
                    "invoice_id": inv.invoice_id,
                    "invoice_number": inv.invoice_number,
                    "error": str(exc),
                })
        self.audit("posted_batch", {"count": len(posted)})
        return {"posted_entry_ids": posted, "trial_balance": self.ledger.trial_balance()}
