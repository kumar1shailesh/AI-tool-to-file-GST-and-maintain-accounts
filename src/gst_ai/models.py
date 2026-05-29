from __future__ import annotations

from datetime import date, datetime
from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field


class NormalBalance(str, Enum):
    DEBIT = "debit"
    CREDIT = "credit"


class Account(BaseModel):
    code: str
    name: str
    normal: NormalBalance
    group: str


class Posting(BaseModel):
    account_code: str
    debit: float = 0.0
    credit: float = 0.0
    note: str = ""


class JournalEntry(BaseModel):
    entry_id: str
    date: date
    narration: str
    postings: list[Posting]
    source_doc: str | None = None        # invoice id / bank ref

    def is_balanced(self, tolerance: float = 0.01) -> bool:
        d = sum(p.debit for p in self.postings)
        c = sum(p.credit for p in self.postings)
        return abs(d - c) <= tolerance


class Invoice(BaseModel):
    """Single invoice line — covers both sales and purchases.

    GST-relevant fields are explicit; for intra-state supply both CGST and
    SGST will be > 0 and IGST = 0. For inter-state, IGST > 0 and CGST/SGST
    will be 0.
    """

    invoice_id: str
    invoice_number: str
    invoice_date: date
    party_name: str
    party_gstin: str | None = None
    place_of_supply_state_code: str | None = None
    direction: Literal["sales", "purchase"]
    item_description: str = ""
    hsn_sac: str | None = None
    taxable_value: float
    cgst: float = 0.0
    sgst: float = 0.0
    igst: float = 0.0
    cess: float = 0.0

    @property
    def total(self) -> float:
        return round(self.taxable_value + self.cgst + self.sgst + self.igst + self.cess, 2)

    @property
    def is_inter_state(self) -> bool:
        return self.igst > 0 and self.cgst == 0 and self.sgst == 0


class GSTR2BRow(BaseModel):
    """Single row from GSTR-2B (auto-drafted ITC statement)."""

    supplier_gstin: str
    supplier_name: str | None = None
    invoice_number: str
    invoice_date: date
    taxable_value: float
    cgst: float = 0.0
    sgst: float = 0.0
    igst: float = 0.0
    cess: float = 0.0
    return_period: str                      # e.g. "052026"


ReconStatus = Literal[
    "MATCH",
    "MATCH_WITH_DIFF",
    "VALUE_MISMATCH",
    "MISSING_IN_2B",
    "MISSING_IN_LEDGER",
    "DUPLICATE_IN_LEDGER",
]


class ReconRow(BaseModel):
    status: ReconStatus
    invoice_number: str
    party_gstin: str | None = None
    ledger: Invoice | None = None
    gstr2b: GSTR2BRow | None = None
    notes: list[str] = Field(default_factory=list)


class ReconResult(BaseModel):
    period: str
    summary: dict[str, int] = Field(default_factory=dict)
    rows: list[ReconRow] = Field(default_factory=list)


class GSTR1Summary(BaseModel):
    """Summary numbers required for filing GSTR-1 (outward supplies)."""
    period: str
    b2b_count: int = 0
    b2b_taxable: float = 0.0
    b2c_count: int = 0
    b2c_taxable: float = 0.0
    total_cgst: float = 0.0
    total_sgst: float = 0.0
    total_igst: float = 0.0
    total_cess: float = 0.0
    hsn_summary: list[dict] = Field(default_factory=list)


class GSTR3BSummary(BaseModel):
    """Summary numbers used to populate GSTR-3B."""
    period: str
    outward_taxable_value: float = 0.0
    outward_cgst: float = 0.0
    outward_sgst: float = 0.0
    outward_igst: float = 0.0
    itc_cgst: float = 0.0
    itc_sgst: float = 0.0
    itc_igst: float = 0.0
    net_payable_cgst: float = 0.0
    net_payable_sgst: float = 0.0
    net_payable_igst: float = 0.0


class TaxComputation(BaseModel):
    regime: Literal["new", "old"]
    fy_label: str
    gross_income: float
    standard_deduction: float
    other_deductions: float
    taxable_income: float
    tax_before_rebate: float
    rebate_87a: float
    surcharge: float
    cess: float
    total_tax: float


class Citation(BaseModel):
    source_id: str
    source_title: str
    section_id: str
    section_title: str | None = None
    text: str
    score: float = 0.0


class QAResponse(BaseModel):
    question: str
    answer: str
    citations: list[Citation] = Field(default_factory=list)
    refused: bool = False
    reason: str | None = None
