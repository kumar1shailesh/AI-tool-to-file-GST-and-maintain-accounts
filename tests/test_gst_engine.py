from __future__ import annotations

from datetime import date

from gst_ai.engine import GSTEngine
from gst_ai.models import Invoice


def _inv(direction: str, taxable: float, cgst: float = 0, sgst: float = 0, igst: float = 0, gstin: str | None = None, hsn: str | None = None) -> Invoice:
    return Invoice(
        invoice_id=f"{direction}-{int(taxable)}",
        invoice_number=f"{direction.upper()}-{int(taxable)}",
        invoice_date=date(2026, 4, 1),
        party_name="X",
        party_gstin=gstin,
        direction=direction,     # type: ignore[arg-type]
        taxable_value=taxable,
        cgst=cgst, sgst=sgst, igst=igst,
        hsn_sac=hsn,
    )


def test_gstr1_b2b_b2c_split():
    invs = [
        _inv("sales", 1000, cgst=90, sgst=90, gstin="29AAAAA0000A1Z5"),
        _inv("sales", 500, cgst=45, sgst=45),
    ]
    out = GSTEngine.gstr1(invs, period="052026")
    assert out.b2b_count == 1
    assert out.b2c_count == 1
    assert out.total_cgst == 135.0
    assert out.total_sgst == 135.0


def test_gstr3b_net_payable():
    invs = [
        _inv("sales", 10000, igst=1800),
        _inv("purchase", 4000, igst=720),
    ]
    out = GSTEngine.gstr3b(invs, period="052026")
    assert out.outward_igst == 1800
    assert out.itc_igst == 720
    assert out.net_payable_igst == 1080


def test_gstr1_hsn_summary_groups():
    invs = [
        _inv("sales", 1000, cgst=90, sgst=90, hsn="9983"),
        _inv("sales", 2000, cgst=180, sgst=180, hsn="9983"),
        _inv("sales", 500, igst=90, hsn="8528"),
    ]
    out = GSTEngine.gstr1(invs, period="052026")
    by_hsn = {h["hsn_sac"]: h for h in out.hsn_summary}
    assert by_hsn["9983"]["taxable"] == 3000
    assert by_hsn["9983"]["count"] == 2
    assert by_hsn["8528"]["count"] == 1
