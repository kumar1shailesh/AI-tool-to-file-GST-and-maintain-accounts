# Disclaimer (long form)

This software is provided to help chartered accountants and finance teams
move faster on routine workflow — invoice ingestion, ledger posting,
GSTR-1 / GSTR-3B preparation, GSTR-2B reconciliation, income-tax
computation, and citation-grounded QA over a bundled statutory corpus.

## What the tool does NOT do

- It does not file returns with the GSTN portal. The
  `gst_filer.submit()` method hard-refuses unless an operator explicitly
  enables **both** the env var `SUBMIT_TO_GSTN=true` and
  `submit_to_gstn: true` in the YAML config. Even then, no live adapter
  is implemented — this is a guard against accidental misuse, not a
  feature.
- It does not certify your accounts. A qualified Chartered Accountant
  must review every output before any statutory submission.
- It does not give legal advice. QA output cites statutory language
  verbatim and the assistant refuses to answer outside the corpus, but
  interpretation of those sections is the CA's professional judgment.

## Data quality

- The bundled chart of accounts is an illustrative Schedule III
  alignment; your firm's chart will differ. Edit
  `configs/chart_of_accounts.yaml`.
- The bundled tax rates are illustrative FY 25-26 figures; verify
  against the current Finance Act notification before any computation
  used for filing.
- The bundled citation corpus is **partial**. Treat it as a starting
  point and extend with the sections your practice uses most. Always
  cross-check against the bare act before relying on any section.

## Liability

Use of this software is at your own risk. The authors disclaim all
liability for any direct, indirect, incidental, or consequential damages
arising from its use.

## Verify before you certify

Three quick checks before any output is signed off:

1. **Trial balance balances** — `gstai ingest` prints total debits ==
   total credits.
2. **Reconciliation matches** — every `VALUE_MISMATCH`,
   `MISSING_IN_LEDGER`, and `DUPLICATE_IN_LEDGER` row has a manual note
   from the CA.
3. **Every QA answer has a citation** — refuse to act on any QA output
   that returned `refused: true` without a senior CA's review.
