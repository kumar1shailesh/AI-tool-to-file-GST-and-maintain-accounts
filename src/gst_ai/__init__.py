"""AI accountant for CAs — bookkeeping, GST filing prep, reconciliation,
income-tax computation, and citation-enforced QA over GST/IT/Companies Act."""

from gst_ai.models import Account, Citation, Invoice, JournalEntry

__all__ = ["Account", "Citation", "Invoice", "JournalEntry"]
__version__ = "0.1.0"
__disclaimer__ = (
    "For internal CA-firm workflow assistance only. Not a substitute for "
    "professional judgment, statutory audit, or filings made directly with "
    "GSTN / Income Tax portals. Output must be reviewed by a qualified "
    "Chartered Accountant before any submission."
)
