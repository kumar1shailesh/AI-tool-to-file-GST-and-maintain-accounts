from __future__ import annotations

import uuid
from collections import defaultdict
from datetime import date

from gst_ai.config import load_chart_of_accounts
from gst_ai.models import Account, Invoice, JournalEntry, NormalBalance, Posting


class LedgerEngine:
    """Minimal double-entry ledger.

    Posts journal entries to in-memory accounts and computes a trial
    balance. Persistence (SQLite, Postgres) is a one-line swap — this is
    the bookkeeping core, not a database layer."""

    def __init__(self) -> None:
        self._accounts: dict[str, Account] = self._load_chart()
        self._entries: list[JournalEntry] = []

    @staticmethod
    def _load_chart() -> dict[str, Account]:
        out: dict[str, Account] = {}
        for row in (load_chart_of_accounts().get("accounts") or []):
            try:
                a = Account(
                    code=str(row["code"]),
                    name=str(row["name"]),
                    normal=NormalBalance(str(row.get("normal", "debit"))),
                    group=str(row.get("group") or "other"),
                )
                out[a.code] = a
            except Exception:
                continue
        return out

    # ─────────────────────────── public api ────────────────────────────────
    @property
    def accounts(self) -> dict[str, Account]:
        return dict(self._accounts)

    def post(self, entry: JournalEntry) -> JournalEntry:
        if not entry.is_balanced():
            raise ValueError(f"unbalanced entry {entry.entry_id}")
        for p in entry.postings:
            if p.account_code not in self._accounts:
                raise KeyError(f"unknown account: {p.account_code}")
        self._entries.append(entry)
        return entry

    def post_invoice(self, inv: Invoice) -> JournalEntry:
        """Translate an Invoice into the right journal entry per Indian GST."""
        postings: list[Posting] = []
        narration = f"{inv.direction.title()} invoice {inv.invoice_number} — {inv.party_name}"

        if inv.direction == "sales":
            # Dr Debtors  (1100)
            # Cr Sales    (4000 / 4010 — default 4000)
            # Cr Output GST (2100 IGST / 2110 CGST / 2120 SGST)
            postings.append(Posting(account_code="1100", debit=inv.total, note="receivable"))
            sales_acct = "4010" if (inv.hsn_sac or "").startswith("99") else "4000"
            postings.append(Posting(account_code=sales_acct, credit=inv.taxable_value, note="sales"))
            if inv.igst > 0:
                postings.append(Posting(account_code="2100", credit=inv.igst, note="output IGST"))
            if inv.cgst > 0:
                postings.append(Posting(account_code="2110", credit=inv.cgst, note="output CGST"))
            if inv.sgst > 0:
                postings.append(Posting(account_code="2120", credit=inv.sgst, note="output SGST"))
        else:
            # Dr Purchases (5000 / 5010)
            # Dr Input GST (1300 IGST / 1310 CGST / 1320 SGST)
            # Cr Creditors (2000)
            purchase_acct = "5010" if (inv.hsn_sac or "").startswith("99") else "5000"
            postings.append(Posting(account_code=purchase_acct, debit=inv.taxable_value, note="purchase"))
            if inv.igst > 0:
                postings.append(Posting(account_code="1300", debit=inv.igst, note="input IGST"))
            if inv.cgst > 0:
                postings.append(Posting(account_code="1310", debit=inv.cgst, note="input CGST"))
            if inv.sgst > 0:
                postings.append(Posting(account_code="1320", debit=inv.sgst, note="input SGST"))
            postings.append(Posting(account_code="2000", credit=inv.total, note="payable"))

        entry = JournalEntry(
            entry_id=f"JE-{uuid.uuid4().hex[:8].upper()}",
            date=inv.invoice_date,
            narration=narration,
            postings=postings,
            source_doc=inv.invoice_id,
        )
        return self.post(entry)

    def trial_balance(self, as_of: date | None = None) -> list[dict]:
        totals: dict[str, dict[str, float]] = defaultdict(lambda: {"debit": 0.0, "credit": 0.0})
        for e in self._entries:
            if as_of and e.date > as_of:
                continue
            for p in e.postings:
                totals[p.account_code]["debit"] += p.debit
                totals[p.account_code]["credit"] += p.credit

        out: list[dict] = []
        for code, acct in self._accounts.items():
            d = round(totals[code]["debit"], 2)
            c = round(totals[code]["credit"], 2)
            if d == 0 and c == 0:
                continue
            balance = round(d - c, 2)
            out.append({
                "code": code,
                "name": acct.name,
                "group": acct.group,
                "debit": d,
                "credit": c,
                "balance": balance,
                "balance_side": "debit" if balance >= 0 else "credit",
            })
        out.sort(key=lambda r: r["code"])
        return out

    def total_check(self) -> tuple[float, float]:
        d = sum(p.debit for e in self._entries for p in e.postings)
        c = sum(p.credit for e in self._entries for p in e.postings)
        return round(d, 2), round(c, 2)
