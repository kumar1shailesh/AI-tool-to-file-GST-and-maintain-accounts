"""Ingest the bundled invoices and print a trial balance."""
from __future__ import annotations

from gst_ai.agents import Orchestrator


def main() -> None:
    orch = Orchestrator()
    invs = orch.ingest_invoices("./data/sample_invoices.csv")
    print(f"posted {len(invs)} invoices\n")
    d, c = orch.bookkeeper.ledger.total_check()
    print(f"Total debits:  {d:,.2f}")
    print(f"Total credits: {c:,.2f}\n")
    for row in orch.bookkeeper.ledger.trial_balance():
        print(f"  {row['code']:4s}  {row['name']:35s}  Dr {row['debit']:>12.2f}  Cr {row['credit']:>12.2f}")


if __name__ == "__main__":
    main()
