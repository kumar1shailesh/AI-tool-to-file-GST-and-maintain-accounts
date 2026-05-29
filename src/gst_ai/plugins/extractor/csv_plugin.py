from __future__ import annotations

import csv
from datetime import date
from pathlib import Path

from gst_ai.models import GSTR2BRow, Invoice
from gst_ai.plugins.base import ExtractorPlugin
from gst_ai.plugins.registry import register_plugin


def _parse_date(s: str | None) -> date:
    if not s:
        return date(2026, 4, 1)
    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%d-%b-%Y"):
        try:
            from datetime import datetime as _dt
            return _dt.strptime(s.strip(), fmt).date()
        except ValueError:
            continue
    return date(2026, 4, 1)


def _f(row: dict, key: str, default: float = 0.0) -> float:
    v = row.get(key)
    if v in (None, ""):
        return default
    try:
        return float(v)
    except ValueError:
        return default


class CSVExtractorPlugin(ExtractorPlugin):
    """Reads invoices and GSTR-2B rows from CSV — the default and the format
    used by `gstai`'s `--import` commands. CSV column order is documented in
    docs/data_formats.md."""

    name = "csv"

    def invoices(self, path: str | Path) -> list[Invoice]:
        p = Path(path)
        if not p.exists():
            return []
        out: list[Invoice] = []
        with p.open(newline="", encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                out.append(Invoice(
                    invoice_id=row["invoice_id"],
                    invoice_number=row["invoice_number"],
                    invoice_date=_parse_date(row.get("invoice_date")),
                    party_name=row.get("party_name") or "",
                    party_gstin=row.get("party_gstin") or None,
                    place_of_supply_state_code=row.get("place_of_supply_state_code") or None,
                    direction=row["direction"],          # type: ignore[arg-type]
                    item_description=row.get("item_description") or "",
                    hsn_sac=row.get("hsn_sac") or None,
                    taxable_value=_f(row, "taxable_value"),
                    cgst=_f(row, "cgst"),
                    sgst=_f(row, "sgst"),
                    igst=_f(row, "igst"),
                    cess=_f(row, "cess"),
                ))
        return out

    def gstr2b(self, path: str | Path) -> list[GSTR2BRow]:
        p = Path(path)
        if not p.exists():
            return []
        out: list[GSTR2BRow] = []
        with p.open(newline="", encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                out.append(GSTR2BRow(
                    supplier_gstin=row["supplier_gstin"],
                    supplier_name=row.get("supplier_name") or None,
                    invoice_number=row["invoice_number"],
                    invoice_date=_parse_date(row.get("invoice_date")),
                    taxable_value=_f(row, "taxable_value"),
                    cgst=_f(row, "cgst"),
                    sgst=_f(row, "sgst"),
                    igst=_f(row, "igst"),
                    cess=_f(row, "cess"),
                    return_period=row.get("return_period") or "052026",
                ))
        return out


register_plugin("extractor", "csv", CSVExtractorPlugin)
