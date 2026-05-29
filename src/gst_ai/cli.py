from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from gst_ai import __disclaimer__
from gst_ai.agents import Orchestrator
from gst_ai.reporters import to_json, to_markdown

app = typer.Typer(add_completion=False, help="AI accountant for CAs (research / workflow assistance only)")
console = Console()


@app.command()
def ingest(
    path: Path = typer.Argument(..., help="CSV (or configured extractor) of invoices"),
) -> None:
    """Read invoices, post them to the in-memory ledger, print trial balance."""
    orch = Orchestrator()
    invs = orch.ingest_invoices(str(path))
    console.print(f"[green]ingested[/green] {len(invs)} invoices")
    t = Table(title="Trial balance")
    t.add_column("Code"); t.add_column("Account"); t.add_column("Debit", justify="right"); t.add_column("Credit", justify="right")
    for row in orch.bookkeeper.ledger.trial_balance():
        t.add_row(row["code"], row["name"], f"{row['debit']:.2f}", f"{row['credit']:.2f}")
    console.print(t)
    d, c = orch.bookkeeper.ledger.total_check()
    console.print(f"[dim]Total debits: ₹{d:,.2f}  |  Total credits: ₹{c:,.2f}[/dim]")


@app.command()
def reconcile(
    ledger: Path = typer.Option(..., "--ledger", help="Purchase invoices CSV"),
    gstr2b: Path = typer.Option(..., "--gstr2b", help="GSTR-2B CSV"),
    period: str = typer.Option("052026", "--period"),
    output: str = typer.Option("table", "--output", "-o"),
    out_file: Path = typer.Option(None, "--out-file"),
) -> None:
    """Reconcile purchase ledger against GSTR-2B."""
    orch = Orchestrator()
    ledger_invs = orch.extractor.invoices(str(ledger))
    gstr2b_rows = orch.extractor.gstr2b(str(gstr2b))
    result = orch.reconciler.reconcile(ledger_invs, gstr2b_rows, period=period)

    if output == "json":
        rendered = to_json(result)
    elif output == "markdown":
        rendered = to_markdown(result)
    else:
        t = Table(title=f"Reconciliation — {period}  ({sum(result.summary.values())} rows)")
        t.add_column("Status"); t.add_column("Invoice"); t.add_column("GSTIN"); t.add_column("Notes", overflow="fold")
        for row in result.rows:
            t.add_row(row.status, row.invoice_number, row.party_gstin or "—", "; ".join(row.notes) or "—")
        console.print(t)
        console.print(f"[dim]summary: {result.summary}[/dim]")
        rendered = None

    if rendered is not None:
        if out_file:
            out_file.write_text(rendered, encoding="utf-8")
            console.print(f"[green]wrote[/green] {out_file}")
        else:
            print(rendered)


@app.command()
def gstr(
    invoices: Path = typer.Argument(..., help="Invoices CSV (sales + purchase)"),
    period: str = typer.Option("052026", "--period"),
    out_file: Path = typer.Option(None, "--out-file"),
) -> None:
    """Prepare GSTR-1 + GSTR-3B Markdown summary."""
    orch = Orchestrator()
    invs = orch.extractor.invoices(str(invoices))
    bundle = orch.prepare_returns(invs, period=period)
    md1 = to_markdown(orch.gst_filer.engine.gstr1(invs, period=period))
    md3 = to_markdown(orch.gst_filer.engine.gstr3b(invs, period=period))
    rendered = md1 + "\n\n---\n\n" + md3
    if out_file:
        out_file.write_text(rendered, encoding="utf-8")
        console.print(f"[green]wrote[/green] {out_file}")
    else:
        print(rendered)


@app.command()
def tax(
    income: float = typer.Argument(..., help="Gross income in INR"),
    regime: str = typer.Option("new", "--regime", "-r"),
    deductions: float = typer.Option(0.0, "--deductions"),
) -> None:
    """Compute income tax (old / new regime)."""
    out = Orchestrator().tax_advisor.compute(
        gross_income=income, regime=regime, other_deductions=deductions,
    )
    print(to_markdown(out))


@app.command()
def compare_tax(
    income: float = typer.Argument(...),
    deductions_old: float = typer.Option(0.0, "--deductions-old"),
) -> None:
    """Compare old vs new tax regime side-by-side."""
    print(to_json(Orchestrator().tax_advisor.compare_regimes(
        gross_income=income, other_deductions_old=deductions_old,
    )))


@app.command()
def ask(question: str = typer.Argument(..., help="Plain English question")) -> None:
    """Citation-enforced QA on GST / Income-tax / Companies Act."""
    print(to_markdown(Orchestrator().qa.ask(question)))


@app.command("plugins")
def list_plugins_cmd() -> None:
    from gst_ai.plugins import list_plugins
    for cat in ("llm", "extractor", "citation", "notification"):
        console.print(f"[bold]{cat}[/bold]: " + ", ".join(list_plugins(cat)))


@app.callback()
def _disclaimer() -> None:
    """gstai — AI accountant. Output requires CA review before any filing."""
    # Print disclaimer on every invocation so it's hard to miss.
    console.print(f"[dim]{__disclaimer__}[/dim]")


if __name__ == "__main__":
    app()
