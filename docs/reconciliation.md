# GSTR-2B reconciliation — status taxonomy and tuning

The reconciliation engine matches purchase invoices booked in your ledger
against the auto-drafted GSTR-2B you download from the GSTN portal.

## Statuses

| Status | What it means | Typical next step |
| --- | --- | --- |
| `MATCH` | Present in both, all values within tolerance. | None. |
| `MATCH_WITH_DIFF` | Present in both, small non-tax differences (e.g. date drift). | Note for audit; usually safe to claim ITC. |
| `VALUE_MISMATCH` | Tax/taxable differs beyond tolerance. | Investigate — wrong rate, missed cess, invoice corrected after upload. |
| `MISSING_IN_2B` | Booked but supplier hasn't filed yet. | Follow up with supplier; defer ITC if not in 2B by due date. |
| `MISSING_IN_LEDGER` | In 2B but no entry in books. | Likely a missed booking — add it. |
| `DUPLICATE_IN_LEDGER` | Same invoice booked twice. | Reverse one. |

## Tuning (`configs/reconciliation_rules.yaml`)

```yaml
invoice_match:
  case_insensitive: true
  strip_whitespace: true
  drop_chars: " /-_."

tolerances:
  taxable_value: 1.0       # INR
  igst: 1.0
  cgst: 1.0
  sgst: 1.0
  date_days: 7
```

Drop your firm's preferred normalisation rules in `drop_chars` (e.g.
`/`, `-`, `_`). Tighten tolerances if your supplier base is mostly
electronic invoices that should match to the rupee.

## CSV column layout

**Purchase ledger CSV** (also accepted for sales — use the `direction`
column to distinguish):

```
invoice_id,invoice_number,invoice_date,party_name,party_gstin,
place_of_supply_state_code,direction,item_description,hsn_sac,
taxable_value,cgst,sgst,igst,cess
```

**GSTR-2B CSV** (matches the layout exported from the GSTN download):

```
supplier_gstin,supplier_name,invoice_number,invoice_date,
taxable_value,cgst,sgst,igst,cess,return_period
```

See [data/sample_invoices.csv](../data/sample_invoices.csv) and
[data/sample_gstr2b.csv](../data/sample_gstr2b.csv) for working examples
that exercise every status code.

## Bulk usage

```powershell
gstai reconcile --ledger purchases.csv --gstr2b gstr2b.csv \
                --period 052026 --output markdown --out-file recon.md
```

Or via the API:

```bash
curl -X POST http://localhost:8400/reconcile.md \
  -H "X-Api-Key: $GST_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"ledger_path":"./purchases.csv","gstr2b_path":"./gstr2b.csv","period":"052026"}'
```
