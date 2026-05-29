# Architecture

```
                 ┌──────── configs/ ────────┐
                 │ default.yaml             │
                 │ chart_of_accounts.yaml   │
                 │ tax_rates.yaml           │
                 │ reconciliation_rules.yaml│
                 │ citation_sources.yaml    │
                 └────────────┬─────────────┘
                              │
                      ┌───────▼────────┐
                      │  Orchestrator  │
                      └───────┬────────┘
       ┌───────────┬──────────┴────────┬───────────────┬─────────────┐
       ▼           ▼                   ▼               ▼             ▼
   Bookkeeper  GSTFiler         Reconciliation     TaxAdvisor    ComplianceQA
       │           │                   │               │             │
   LedgerEng   GSTEngine         ReconciliationEng  TaxEngine     QAEngine
                                                                       │
                                                              Citation plugin
                                                                + LLM plugin
       │           │                   │
       └───────────┴── plugins ────────┘
       llm | extractor | citation | notification
```

## Pipeline 1 — Bookkeeping

1. `Orchestrator.ingest_invoices(path)` calls the configured extractor.
2. Each invoice is translated by `LedgerEngine.post_invoice` into a
   compliant double-entry journal:

   | Direction | Debit | Credit |
   | --- | --- | --- |
   | Sales | Debtors (1100) | Sales (4000/4010) + Output GST (2100/2110/2120) |
   | Purchase | Purchases (5000/5010) + Input GST (1300/1310/1320) | Creditors (2000) |

3. The trial balance is computed in-memory from the journal entries.

## Pipeline 2 — GST returns

`GSTEngine.gstr1(invoices, period)` groups sales by B2B (with GSTIN) vs
B2C (without), and by HSN/SAC. `GSTEngine.gstr3b(invoices, period)`
computes outward tax + ITC and shows the net payable per head.

The engine never submits to GSTN — see "Safety model" in the README.

## Pipeline 3 — Bulk reconciliation

`ReconciliationEngine.reconcile(ledger, gstr2b_rows, period)`:

1. Normalises invoice numbers per `configs/reconciliation_rules.yaml`
   (case-insensitive, strip whitespace, drop punctuation).
2. Indexes ledger and GSTR-2B by `(supplier_gstin, normalised_invoice_no)`.
3. For each key:
   - If present in both: compare taxable/CGST/SGST/IGST against tolerance
     bands and emit `MATCH`, `MATCH_WITH_DIFF`, or `VALUE_MISMATCH`.
   - If only in ledger: `MISSING_IN_2B`.
   - If only in 2B: `MISSING_IN_LEDGER`.
   - Same key in ledger twice: `DUPLICATE_IN_LEDGER`.

The output is deterministic, sorted by status severity then invoice
number.

## Pipeline 4 — Citation-enforced QA

See README "How the anti-hallucination QA works". Sequence:

```
question
   │
   ▼
[citation plugin].search(question, top_k=5)
   │
   ▼
no hits? ──── refuse "no_citations"
   │ yes
   ▼
build prompt with cited text only
   │
   ▼
[llm plugin].generate(prompt, system=anti-hallucination)
   │
   ▼
contains "I cannot answer..." ── refuse "llm_refused"
   │ no
   ▼
overlap gate ─────────────── refuse "low_overlap"
   │ pass
   ▼
return answer + citations
```

## Audit

Every agent decision writes a JSON line to `audit_log.jsonl`. Keep this on
a write-only mount in production so an operator cannot post-edit it.
