from __future__ import annotations

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import HTMLResponse, PlainTextResponse
from pydantic import BaseModel

from gst_ai import __disclaimer__, __version__
from gst_ai.agents import Orchestrator
from gst_ai.api.auth import require_api_key
from gst_ai.config import can_submit_to_gstn, load_main_config, settings
from gst_ai.plugins import list_plugins
from gst_ai.reporters import to_markdown

api = FastAPI(
    title="GST AI Accountant",
    version=__version__,
    description=__disclaimer__,
)

_ORCH = Orchestrator()


class IngestRequest(BaseModel):
    path: str


class ReconcileRequest(BaseModel):
    ledger_path: str
    gstr2b_path: str
    period: str


class PrepareReturnsRequest(BaseModel):
    invoices_path: str
    period: str


class TaxRequest(BaseModel):
    gross_income: float
    regime: str = "new"
    other_deductions: float = 0.0


class CompareTaxRequest(BaseModel):
    gross_income: float
    other_deductions_old: float = 0.0


class QARequest(BaseModel):
    question: str


@api.get("/health")
def health() -> dict:
    return {
        "ok": True,
        "version": __version__,
        "submit_to_gstn_enabled": can_submit_to_gstn(),
        "plugins": {cat: list_plugins(cat) for cat in (
            "llm", "extractor", "citation", "notification",
        )},
        "disclaimer": __disclaimer__,
    }


@api.get("/config")
def config(_=Depends(require_api_key)) -> dict:
    return load_main_config()


@api.post("/ingest")
def ingest(req: IngestRequest, _=Depends(require_api_key)) -> dict:
    invs = _ORCH.ingest_invoices(req.path)
    return {"count": len(invs), "invoices": [i.model_dump(mode="json") for i in invs]}


@api.post("/reconcile")
def reconcile(req: ReconcileRequest, _=Depends(require_api_key)) -> dict:
    ledger = _ORCH.extractor.invoices(req.ledger_path)
    rows = _ORCH.extractor.gstr2b(req.gstr2b_path)
    result = _ORCH.reconciler.reconcile(ledger, rows, period=req.period)
    return result.model_dump(mode="json")


@api.post("/reconcile.md", response_class=PlainTextResponse)
def reconcile_md(req: ReconcileRequest, _=Depends(require_api_key)) -> str:
    ledger = _ORCH.extractor.invoices(req.ledger_path)
    rows = _ORCH.extractor.gstr2b(req.gstr2b_path)
    return to_markdown(_ORCH.reconciler.reconcile(ledger, rows, period=req.period))


@api.post("/gstr/prepare")
def gstr_prepare(req: PrepareReturnsRequest, _=Depends(require_api_key)) -> dict:
    invs = _ORCH.extractor.invoices(req.invoices_path)
    if not invs:
        raise HTTPException(status_code=400, detail="no invoices found at path")
    return _ORCH.prepare_returns(invs, period=req.period)


@api.post("/tax/compute")
def tax_compute(req: TaxRequest, _=Depends(require_api_key)) -> dict:
    return _ORCH.tax_advisor.compute(
        gross_income=req.gross_income,
        regime=req.regime,
        other_deductions=req.other_deductions,
    ).model_dump(mode="json")


@api.post("/tax/compare")
def tax_compare(req: CompareTaxRequest, _=Depends(require_api_key)) -> dict:
    return _ORCH.tax_advisor.compare_regimes(
        gross_income=req.gross_income,
        other_deductions_old=req.other_deductions_old,
    )


@api.post("/qa")
def qa(req: QARequest, _=Depends(require_api_key)) -> dict:
    return _ORCH.qa.ask(req.question).model_dump(mode="json")


@api.post("/qa.md", response_class=PlainTextResponse)
def qa_md(req: QARequest, _=Depends(require_api_key)) -> str:
    return to_markdown(_ORCH.qa.ask(req.question))


@api.get("/", response_class=HTMLResponse)
def dashboard() -> str:
    return _DASHBOARD


_DASHBOARD = f"""\
<!doctype html><html><head><title>GST AI Accountant</title>
<style>
 body {{ font-family: system-ui, sans-serif; max-width: 760px; margin: 40px auto; color: #222; }}
 code {{ background: #f4f4f4; padding: 2px 6px; border-radius: 4px; }}
 ul {{ line-height: 1.7; }} h1 {{ margin-bottom: 0; }} small {{ color: #888; }}
 .warn {{ background: #fff3cd; padding: 10px; border-radius: 6px; }}
</style></head>
<body>
<h1>GST AI Accountant</h1>
<small>API up. Swagger at <a href="/docs">/docs</a>.</small>
<p class="warn"><strong>Disclaimer.</strong> {__disclaimer__}</p>
<h2>Endpoints</h2>
<ul>
 <li><code>POST /ingest</code> — read invoices via the configured extractor</li>
 <li><code>POST /reconcile</code> — bulk GSTR-2B reconciliation (Markdown via <code>.md</code>)</li>
 <li><code>POST /gstr/prepare</code> — GSTR-1 + GSTR-3B summaries</li>
 <li><code>POST /tax/compute</code> — income-tax computation</li>
 <li><code>POST /tax/compare</code> — old vs new regime</li>
 <li><code>POST /qa</code> — citation-enforced QA on GST / IT / Companies Act</li>
 <li><code>GET  /health</code>, <code>GET /config</code></li>
</ul>
</body></html>
"""


def main() -> None:
    import uvicorn

    uvicorn.run("gst_ai.api.server:api", host=settings.host, port=settings.port)


if __name__ == "__main__":
    main()
