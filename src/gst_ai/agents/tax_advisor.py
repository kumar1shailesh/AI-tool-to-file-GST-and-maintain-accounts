from __future__ import annotations

from gst_ai.agents.base import BaseAgent
from gst_ai.engine import TaxEngine
from gst_ai.models import TaxComputation


class TaxAdvisorAgent(BaseAgent):
    name = "tax_advisor"

    def __init__(self) -> None:
        super().__init__()
        self.engine = TaxEngine()

    def compute(
        self,
        *,
        gross_income: float,
        regime: str = "new",
        other_deductions: float = 0.0,
    ) -> TaxComputation:
        out = self.engine.compute_income_tax(
            gross_income=gross_income, regime=regime, other_deductions=other_deductions,
        )
        self.audit("tax_computed", {
            "regime": regime, "gross_income": gross_income,
            "total_tax": out.total_tax,
        })
        return out

    def compare_regimes(self, *, gross_income: float, other_deductions_old: float = 0.0) -> dict:
        new_r = self.engine.compute_income_tax(
            gross_income=gross_income, regime="new", other_deductions=0.0,
        )
        old_r = self.engine.compute_income_tax(
            gross_income=gross_income, regime="old", other_deductions=other_deductions_old,
        )
        return {
            "new": new_r.model_dump(),
            "old": old_r.model_dump(),
            "save_in_new": round(old_r.total_tax - new_r.total_tax, 2),
            "recommended": "new" if new_r.total_tax <= old_r.total_tax else "old",
        }
