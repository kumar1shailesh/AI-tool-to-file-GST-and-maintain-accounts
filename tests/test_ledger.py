from __future__ import annotations

from datetime import date

from gst_ai.engine import LedgerEngine
from gst_ai.models import Invoice


def test_post_sales_invoice_balances():
    ledger = LedgerEngine()
    inv = Invoice(
        invoice_id="S", invoice_number="1", invoice_date=date(2026, 4, 1),
        party_name="A", direction="sales", hsn_sac="9983",
        taxable_value=10000, cgst=900, sgst=900,
    )
    je = ledger.post_invoice(inv)
    assert je.is_balanced()
    d, c = ledger.total_check()
    assert d == c


def test_post_purchase_invoice_balances():
    ledger = LedgerEngine()
    inv = Invoice(
        invoice_id="P", invoice_number="1", invoice_date=date(2026, 4, 1),
        party_name="B", direction="purchase", hsn_sac="9983",
        taxable_value=10000, igst=1800,
    )
    ledger.post_invoice(inv)
    d, c = ledger.total_check()
    assert abs(d - c) < 0.01


def test_trial_balance_excludes_zero_accounts():
    ledger = LedgerEngine()
    ledger.post_invoice(Invoice(
        invoice_id="S", invoice_number="1", invoice_date=date(2026, 4, 1),
        party_name="A", direction="sales", taxable_value=1000, igst=180,
    ))
    tb = ledger.trial_balance()
    codes = {row["code"] for row in tb}
    assert "1100" in codes        # debtors used
    assert "5000" not in codes    # purchase account untouched
