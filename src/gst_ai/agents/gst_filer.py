from __future__ import annotations

from gst_ai.agents.base import BaseAgent
from gst_ai.config import can_submit_to_gstn
from gst_ai.engine import GSTEngine
from gst_ai.models import GSTR1Summary, GSTR3BSummary, Invoice


class GSTFilerAgent(BaseAgent):
    """Prepares GSTR-1 and GSTR-3B summaries. Submission to the live GSTN
    portal is intentionally blocked behind a double opt-in."""

    name = "gst_filer"

    def __init__(self) -> None:
        super().__init__()
        self.engine = GSTEngine()

    def prepare_gstr1(self, invoices: list[Invoice], period: str) -> GSTR1Summary:
        out = self.engine.gstr1(invoices, period=period)
        self.audit("gstr1_prepared", {
            "period": period,
            "b2b": out.b2b_count, "b2c": out.b2c_count,
            "total_tax": round(out.total_cgst + out.total_sgst + out.total_igst, 2),
        })
        return out

    def prepare_gstr3b(self, invoices: list[Invoice], period: str) -> GSTR3BSummary:
        out = self.engine.gstr3b(invoices, period=period)
        self.audit("gstr3b_prepared", {
            "period": period,
            "net_payable_igst": out.net_payable_igst,
            "net_payable_cgst": out.net_payable_cgst,
            "net_payable_sgst": out.net_payable_sgst,
        })
        return out

    def submit(self, period: str) -> dict:
        """Hard-stop helper. Submission to the GSTN portal is out of scope
        for this tool — it only prepares the figures."""
        if not can_submit_to_gstn():
            return {
                "submitted": False,
                "reason": (
                    "Submission to the GSTN portal is disabled. This tool "
                    "prepares the filing only; the actual upload requires "
                    "the firm's DSC / EVC on the official GST portal."
                ),
            }
        return {"submitted": False, "reason": "live submission adapter not implemented"}
