from __future__ import annotations

from gst_ai.models import (
    GSTR1Summary,
    GSTR3BSummary,
    QAResponse,
    ReconResult,
    TaxComputation,
)


_DISCLAIMER = (
    "_Output prepared by software. Review and certify by a qualified "
    "Chartered Accountant before any statutory submission._"
)


def to_markdown(payload) -> str:
    if isinstance(payload, ReconResult):
        return _recon_md(payload)
    if isinstance(payload, GSTR1Summary):
        return _gstr1_md(payload)
    if isinstance(payload, GSTR3BSummary):
        return _gstr3b_md(payload)
    if isinstance(payload, TaxComputation):
        return _tax_md(payload)
    if isinstance(payload, QAResponse):
        return _qa_md(payload)
    return "_no renderable payload_"


def _recon_md(r: ReconResult) -> str:
    lines = [f"# GSTR-2B reconciliation — period {r.period}", ""]
    lines.append("**Summary:** " + ", ".join(f"{k}={v}" for k, v in sorted(r.summary.items())))
    lines.append("")
    lines.append("| Status | Invoice | GSTIN | Notes |")
    lines.append("|--------|---------|-------|-------|")
    for row in r.rows:
        lines.append(
            f"| {row.status} | `{row.invoice_number}` | "
            f"{row.party_gstin or '—'} | {'; '.join(row.notes) or '—'} |"
        )
    lines.append("")
    lines.append(_DISCLAIMER)
    return "\n".join(lines)


def _gstr1_md(g: GSTR1Summary) -> str:
    lines = [f"# GSTR-1 summary — period {g.period}", "",
             f"- B2B invoices: **{g.b2b_count}** (₹{g.b2b_taxable:,.2f} taxable)",
             f"- B2C invoices: **{g.b2c_count}** (₹{g.b2c_taxable:,.2f} taxable)",
             f"- Output CGST: ₹{g.total_cgst:,.2f}",
             f"- Output SGST: ₹{g.total_sgst:,.2f}",
             f"- Output IGST: ₹{g.total_igst:,.2f}",
             "",
             "## HSN/SAC summary",
             "| HSN/SAC | Invoices | Taxable | CGST | SGST | IGST |",
             "|---------|---------:|--------:|-----:|-----:|-----:|"]
    for h in g.hsn_summary:
        lines.append(
            f"| {h['hsn_sac']} | {h['count']} | ₹{h['taxable']:,.2f} | "
            f"₹{h['cgst']:,.2f} | ₹{h['sgst']:,.2f} | ₹{h['igst']:,.2f} |"
        )
    lines.append("")
    lines.append(_DISCLAIMER)
    return "\n".join(lines)


def _gstr3b_md(g: GSTR3BSummary) -> str:
    lines = [f"# GSTR-3B summary — period {g.period}", "",
             f"- Outward taxable value: ₹{g.outward_taxable_value:,.2f}",
             f"- Outward tax: CGST ₹{g.outward_cgst:,.2f} | SGST ₹{g.outward_sgst:,.2f} | IGST ₹{g.outward_igst:,.2f}",
             f"- ITC available: CGST ₹{g.itc_cgst:,.2f} | SGST ₹{g.itc_sgst:,.2f} | IGST ₹{g.itc_igst:,.2f}",
             f"- **Net payable**: CGST ₹{g.net_payable_cgst:,.2f} | SGST ₹{g.net_payable_sgst:,.2f} | IGST ₹{g.net_payable_igst:,.2f}",
             "",
             _DISCLAIMER]
    return "\n".join(lines)


def _tax_md(t: TaxComputation) -> str:
    lines = [f"# Income tax computation — {t.fy_label} ({t.regime} regime)", "",
             f"- Gross income: ₹{t.gross_income:,.2f}",
             f"- Standard deduction: ₹{t.standard_deduction:,.2f}",
             f"- Other deductions: ₹{t.other_deductions:,.2f}",
             f"- Taxable income: ₹{t.taxable_income:,.2f}",
             f"- Tax (pre-rebate): ₹{t.tax_before_rebate:,.2f}",
             f"- Rebate u/s 87A: ₹{t.rebate_87a:,.2f}",
             f"- Surcharge: ₹{t.surcharge:,.2f}",
             f"- Health & education cess: ₹{t.cess:,.2f}",
             f"- **Total tax payable: ₹{t.total_tax:,.2f}**",
             "",
             _DISCLAIMER]
    return "\n".join(lines)


def _qa_md(q: QAResponse) -> str:
    lines = [f"# Q: {q.question}", "", q.answer, ""]
    if q.citations:
        lines.append("## Citations")
        for c in q.citations:
            tag = f"`{c.source_id} § {c.section_id}`"
            title = f" — {c.section_title}" if c.section_title else ""
            snippet = (c.text or "")[:200]
            lines.append(f"- {tag}{title}: {snippet}…")
    if q.refused:
        lines.append("")
        lines.append(f"_Refusal reason: {q.reason}_")
    lines.append("")
    lines.append(_DISCLAIMER)
    return "\n".join(lines)
