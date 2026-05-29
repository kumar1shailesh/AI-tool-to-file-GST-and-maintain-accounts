"""Bulk GSTR-2B reconciliation against the bundled purchase ledger."""
from __future__ import annotations

from gst_ai.agents import Orchestrator
from gst_ai.reporters import to_markdown


def main() -> None:
    orch = Orchestrator()
    ledger = orch.extractor.invoices("./data/sample_invoices.csv")
    gstr2b = orch.extractor.gstr2b("./data/sample_gstr2b.csv")
    result = orch.reconciler.reconcile(ledger, gstr2b, period="052026")
    print(to_markdown(result))


if __name__ == "__main__":
    main()
