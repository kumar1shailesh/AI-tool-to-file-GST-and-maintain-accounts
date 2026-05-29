from __future__ import annotations

from gst_ai.agents import Orchestrator


def test_bulk_reconciliation_against_sample():
    orch = Orchestrator()
    ledger = orch.extractor.invoices("./data/sample_invoices.csv")
    gstr2b = orch.extractor.gstr2b("./data/sample_gstr2b.csv")
    result = orch.reconciler.reconcile(ledger, gstr2b, period="052026")

    # Two expected MISSING-IN-LEDGER (extra supplier) and MISSING-IN-2B (logistics).
    statuses = {r.status for r in result.rows}
    assert "VALUE_MISMATCH" in statuses or "MATCH_WITH_DIFF" in statuses
    assert "MISSING_IN_LEDGER" in statuses
    assert "MISSING_IN_2B" in statuses


def test_value_mismatch_detection():
    # Hand-craft a single mismatch.
    from datetime import date
    from gst_ai.engine import ReconciliationEngine
    from gst_ai.models import GSTR2BRow, Invoice

    ledger = [Invoice(
        invoice_id="P", invoice_number="ABC-1", invoice_date=date(2026, 4, 1),
        party_name="S", party_gstin="29X", direction="purchase",
        taxable_value=10000, igst=1800,
    )]
    rows = [GSTR2BRow(
        supplier_gstin="29X", invoice_number="ABC-1",
        invoice_date=date(2026, 4, 1), taxable_value=10500, igst=1890,
        return_period="052026",
    )]
    result = ReconciliationEngine().reconcile(ledger, rows, period="052026")
    assert result.rows[0].status == "VALUE_MISMATCH"
