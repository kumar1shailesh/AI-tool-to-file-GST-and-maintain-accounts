from __future__ import annotations

from gst_ai.engine import TaxEngine


def test_zero_tax_for_low_income_new_regime():
    out = TaxEngine().compute_income_tax(gross_income=600000, regime="new")
    assert out.taxable_income == 525000     # after 75k std dedn
    # New regime rebate u/s 87A applies up to ₹12L taxable income — total tax 0.
    assert out.total_tax == 0.0


def test_basic_new_regime_above_rebate():
    out = TaxEngine().compute_income_tax(gross_income=1500000, regime="new")
    assert out.taxable_income == 1425000
    assert out.total_tax > 0


def test_old_regime_with_deductions():
    out = TaxEngine().compute_income_tax(
        gross_income=1500000, regime="old", other_deductions=200000,
    )
    # 50k std dedn + 200k other → 1.25L taxable. Tax should be > 0.
    assert out.standard_deduction == 50000
    assert out.taxable_income == 1250000
    assert out.total_tax > 0
