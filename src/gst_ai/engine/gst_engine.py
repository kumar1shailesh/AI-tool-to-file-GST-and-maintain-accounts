from __future__ import annotations

from collections import defaultdict
from typing import Iterable

from gst_ai.models import GSTR1Summary, GSTR3BSummary, Invoice


def _round(x: float) -> float:
    return round(float(x), 2)


class GSTEngine:
    """Aggregates invoices into the figures needed for GSTR-1 and GSTR-3B.

    The engine NEVER submits anything to GSTN — it only prepares the
    summary. Actual filing requires a human, the GSTN portal, and (often)
    a digital signature."""

    @staticmethod
    def gstr1(invoices: Iterable[Invoice], period: str) -> GSTR1Summary:
        sales = [i for i in invoices if i.direction == "sales"]
        b2b = [i for i in sales if (i.party_gstin or "").strip()]
        b2c = [i for i in sales if not (i.party_gstin or "").strip()]
        hsn_groups: dict[str, dict] = defaultdict(
            lambda: {"taxable": 0.0, "cgst": 0.0, "sgst": 0.0, "igst": 0.0, "count": 0}
        )
        for i in sales:
            key = i.hsn_sac or "UNCLASSIFIED"
            g = hsn_groups[key]
            g["taxable"] += i.taxable_value
            g["cgst"] += i.cgst
            g["sgst"] += i.sgst
            g["igst"] += i.igst
            g["count"] += 1

        return GSTR1Summary(
            period=period,
            b2b_count=len(b2b),
            b2b_taxable=_round(sum(i.taxable_value for i in b2b)),
            b2c_count=len(b2c),
            b2c_taxable=_round(sum(i.taxable_value for i in b2c)),
            total_cgst=_round(sum(i.cgst for i in sales)),
            total_sgst=_round(sum(i.sgst for i in sales)),
            total_igst=_round(sum(i.igst for i in sales)),
            total_cess=_round(sum(i.cess for i in sales)),
            hsn_summary=[
                {"hsn_sac": k, **{kk: _round(vv) if kk != "count" else vv for kk, vv in v.items()}}
                for k, v in sorted(hsn_groups.items())
            ],
        )

    @staticmethod
    def gstr3b(invoices: Iterable[Invoice], period: str) -> GSTR3BSummary:
        sales = [i for i in invoices if i.direction == "sales"]
        purchases = [i for i in invoices if i.direction == "purchase"]

        out_taxable = sum(i.taxable_value for i in sales)
        out_cgst = sum(i.cgst for i in sales)
        out_sgst = sum(i.sgst for i in sales)
        out_igst = sum(i.igst for i in sales)

        itc_cgst = sum(i.cgst for i in purchases)
        itc_sgst = sum(i.sgst for i in purchases)
        itc_igst = sum(i.igst for i in purchases)

        return GSTR3BSummary(
            period=period,
            outward_taxable_value=_round(out_taxable),
            outward_cgst=_round(out_cgst),
            outward_sgst=_round(out_sgst),
            outward_igst=_round(out_igst),
            itc_cgst=_round(itc_cgst),
            itc_sgst=_round(itc_sgst),
            itc_igst=_round(itc_igst),
            net_payable_cgst=_round(max(out_cgst - itc_cgst, 0)),
            net_payable_sgst=_round(max(out_sgst - itc_sgst, 0)),
            net_payable_igst=_round(max(out_igst - itc_igst, 0)),
        )
