from __future__ import annotations

from collections import defaultdict
from datetime import timedelta

from gst_ai.config import load_reconciliation_rules
from gst_ai.models import GSTR2BRow, Invoice, ReconResult, ReconRow


def _norm_invoice_number(s: str, drop_chars: str, case_insensitive: bool, strip_ws: bool) -> str:
    if strip_ws:
        s = "".join(s.split())
    for ch in drop_chars or "":
        s = s.replace(ch, "")
    if case_insensitive:
        s = s.lower()
    return s


class ReconciliationEngine:
    """Reconciles purchase ledger invoices against a GSTR-2B feed.

    Output is a deterministic list of `ReconRow`s with a status code.
    Tolerances and normalisation come entirely from
    `configs/reconciliation_rules.yaml` — change policy without code."""

    def __init__(self) -> None:
        cfg = load_reconciliation_rules()
        self._tol = cfg.get("tolerances") or {}
        match_cfg = cfg.get("invoice_match") or {}
        self._case_insens = bool(match_cfg.get("case_insensitive", True))
        self._strip_ws = bool(match_cfg.get("strip_whitespace", True))
        self._drop_chars = str(match_cfg.get("drop_chars") or "")

    def _key(self, gstin: str | None, invoice_number: str) -> str:
        return f"{(gstin or '').upper()}::{_norm_invoice_number(invoice_number, self._drop_chars, self._case_insens, self._strip_ws)}"

    def reconcile(
        self,
        ledger_invoices: list[Invoice],
        gstr2b_rows: list[GSTR2BRow],
        period: str,
    ) -> ReconResult:
        # Index ledger by (supplier_gstin, invoice_number).
        ledger_index: dict[str, list[Invoice]] = defaultdict(list)
        for inv in ledger_invoices:
            if inv.direction != "purchase":
                continue
            ledger_index[self._key(inv.party_gstin, inv.invoice_number)].append(inv)

        gstr2b_index: dict[str, list[GSTR2BRow]] = defaultdict(list)
        for row in gstr2b_rows:
            gstr2b_index[self._key(row.supplier_gstin, row.invoice_number)].append(row)

        rows: list[ReconRow] = []
        seen_keys: set[str] = set()

        for key, invs in ledger_index.items():
            seen_keys.add(key)
            if len(invs) > 1:
                rows.append(ReconRow(
                    status="DUPLICATE_IN_LEDGER",
                    invoice_number=invs[0].invoice_number,
                    party_gstin=invs[0].party_gstin,
                    ledger=invs[0],
                    notes=[f"{len(invs)} bookings for the same invoice"],
                ))
                continue
            inv = invs[0]
            matches = gstr2b_index.get(key) or []
            if not matches:
                rows.append(ReconRow(
                    status="MISSING_IN_2B",
                    invoice_number=inv.invoice_number,
                    party_gstin=inv.party_gstin,
                    ledger=inv,
                ))
                continue
            row = self._compare(inv, matches[0])
            rows.append(row)

        for key, rows_2b in gstr2b_index.items():
            if key in seen_keys:
                continue
            r2b = rows_2b[0]
            rows.append(ReconRow(
                status="MISSING_IN_LEDGER",
                invoice_number=r2b.invoice_number,
                party_gstin=r2b.supplier_gstin,
                gstr2b=r2b,
            ))

        # Stable ordering by status severity then invoice number.
        priority = {
            "VALUE_MISMATCH": 0, "MISSING_IN_2B": 1, "MISSING_IN_LEDGER": 2,
            "DUPLICATE_IN_LEDGER": 3, "MATCH_WITH_DIFF": 4, "MATCH": 5,
        }
        rows.sort(key=lambda r: (priority.get(r.status, 9), r.invoice_number))

        summary: dict[str, int] = defaultdict(int)
        for r in rows:
            summary[r.status] += 1
        return ReconResult(period=period, summary=dict(summary), rows=rows)

    def _compare(self, ledger: Invoice, r2b: GSTR2BRow) -> ReconRow:
        tol_t = float(self._tol.get("taxable_value", 1.0))
        tol_i = float(self._tol.get("igst", 1.0))
        tol_c = float(self._tol.get("cgst", 1.0))
        tol_s = float(self._tol.get("sgst", 1.0))
        tol_d = int(self._tol.get("date_days", 7))

        diffs: list[str] = []
        if abs(ledger.taxable_value - r2b.taxable_value) > tol_t:
            diffs.append(f"taxable Δ {ledger.taxable_value - r2b.taxable_value:+.2f}")
        if abs(ledger.igst - r2b.igst) > tol_i:
            diffs.append(f"igst Δ {ledger.igst - r2b.igst:+.2f}")
        if abs(ledger.cgst - r2b.cgst) > tol_c:
            diffs.append(f"cgst Δ {ledger.cgst - r2b.cgst:+.2f}")
        if abs(ledger.sgst - r2b.sgst) > tol_s:
            diffs.append(f"sgst Δ {ledger.sgst - r2b.sgst:+.2f}")
        if abs((ledger.invoice_date - r2b.invoice_date)) > timedelta(days=tol_d):
            diffs.append(f"date Δ {(ledger.invoice_date - r2b.invoice_date).days}d")

        if not diffs:
            status = "MATCH"
        else:
            material = [d for d in diffs if "Δ" in d and not d.startswith("date")]
            status = "MATCH_WITH_DIFF" if not material else "VALUE_MISMATCH"

        return ReconRow(
            status=status,                                   # type: ignore[arg-type]
            invoice_number=ledger.invoice_number,
            party_gstin=ledger.party_gstin,
            ledger=ledger,
            gstr2b=r2b,
            notes=diffs,
        )
