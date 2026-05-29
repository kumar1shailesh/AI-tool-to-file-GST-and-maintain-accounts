from __future__ import annotations

from gst_ai.config import load_tax_rates
from gst_ai.models import TaxComputation


class TaxEngine:
    """Income-tax computation for individuals (FY 25-26 illustrative slabs).

    Rates and slabs live entirely in `configs/tax_rates.yaml` — the engine
    is regime-agnostic and re-tunable without code changes. Verify the
    bundled rates against the current Finance Act before any actual filing.
    """

    def compute_income_tax(
        self,
        *,
        gross_income: float,
        regime: str = "new",
        other_deductions: float = 0.0,
        fy_label: str | None = None,
    ) -> TaxComputation:
        rates = load_tax_rates().get("income_tax") or {}
        regime_cfg = rates.get(f"{regime}_regime")
        if not regime_cfg:
            raise ValueError(f"unknown regime: {regime}")

        std_dedn = float(regime_cfg.get("standard_deduction", 0))
        slabs = regime_cfg.get("slabs") or []
        surcharge_bands = regime_cfg.get("surcharge") or []
        cess_pct = float(regime_cfg.get("health_education_cess", 4))
        rebate_upto = float(regime_cfg.get("rebate_87a_taxable_upto") or 0)

        taxable = max(gross_income - std_dedn - other_deductions, 0.0)
        tax = self._slab_tax(taxable, slabs)
        rebate_87a = tax if (rebate_upto and taxable <= rebate_upto) else 0.0
        tax_after_rebate = max(tax - rebate_87a, 0.0)

        surcharge = self._surcharge(taxable, surcharge_bands) * tax_after_rebate / 100.0
        cess = (tax_after_rebate + surcharge) * cess_pct / 100.0
        total_tax = round(tax_after_rebate + surcharge + cess, 2)

        return TaxComputation(
            regime=regime,                                   # type: ignore[arg-type]
            fy_label=fy_label or "FY2025-26",
            gross_income=round(gross_income, 2),
            standard_deduction=round(std_dedn, 2),
            other_deductions=round(other_deductions, 2),
            taxable_income=round(taxable, 2),
            tax_before_rebate=round(tax, 2),
            rebate_87a=round(rebate_87a, 2),
            surcharge=round(surcharge, 2),
            cess=round(cess, 2),
            total_tax=total_tax,
        )

    @staticmethod
    def _slab_tax(taxable: float, slabs: list[dict]) -> float:
        tax = 0.0
        prev = 0.0
        for slab in slabs:
            upto = slab.get("upto")
            rate = float(slab.get("rate", 0)) / 100.0
            if upto is None:
                tax += (taxable - prev) * rate if taxable > prev else 0.0
                return tax
            band_top = float(upto)
            if taxable <= band_top:
                tax += (taxable - prev) * rate if taxable > prev else 0.0
                return tax
            tax += (band_top - prev) * rate
            prev = band_top
        return tax

    @staticmethod
    def _surcharge(taxable: float, bands: list[dict]) -> float:
        for b in bands:
            upto = b.get("upto")
            if upto is None or taxable <= float(upto):
                return float(b.get("rate", 0))
        return 0.0
