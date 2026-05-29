from __future__ import annotations

from datetime import date

from gst_ai.models import Invoice, JournalEntry, Posting


def test_inter_state_invoice_flag():
    i = Invoice(
        invoice_id="X", invoice_number="N", invoice_date=date(2026, 4, 1),
        party_name="P", direction="sales", taxable_value=1000, igst=180,
    )
    assert i.is_inter_state is True


def test_intra_state_invoice_not_flagged():
    i = Invoice(
        invoice_id="X", invoice_number="N", invoice_date=date(2026, 4, 1),
        party_name="P", direction="sales", taxable_value=1000, cgst=90, sgst=90,
    )
    assert i.is_inter_state is False


def test_journal_entry_balance():
    je = JournalEntry(
        entry_id="J1", date=date(2026, 4, 1), narration="t",
        postings=[
            Posting(account_code="1000", debit=100),
            Posting(account_code="4000", credit=100),
        ],
    )
    assert je.is_balanced()
