# GST AI Accountant — workflow assistant for CAs and finance teams

> **Disclaimer.** This tool prepares and assists; it does not file. Every
> output must be reviewed and signed off by a qualified Chartered Accountant
> before any statutory submission. Submission to the GSTN portal is
> intentionally disabled by default.

Plug-and-play platform that handles the day-to-day grind of CA work:

- **Bulk invoice ingestion** (CSV today, XLSX / PDF / Tally as plugin slots).
- **Double-entry bookkeeping** against a Schedule III chart of accounts.
- **GSTR-1 and GSTR-3B preparation** with HSN/SAC summary.
- **GSTR-2B reconciliation** — the big one. Matches purchase ledger vs the
  GSTN auto-drafted statement, with configurable tolerances and clear
  status codes.
- **Income tax computation** for old & new regime (FY 25-26 slabs) with
  side-by-side comparison.
- **Citation-enforced QA** over a bundled GST / IGST / Income-tax /
  Companies Act corpus — the assistant **refuses to answer** when it
  cannot cite a section, eliminating the most common hallucination class.

## Architecture

```
                 configs/ (YAML — fully tunable)
                       │
                ┌──────▼─────┐
                │ Orchestrator│
                └──────┬─────┘
   ┌───────────┬──────┴──────┬───────────────┬──────────────┐
   ▼           ▼             ▼               ▼              ▼
Bookkeeper  GSTFiler   Reconciliation   TaxAdvisor   ComplianceQA
   │           │             │               │              │
LedgerEng   GSTEngine   ReconciliationEng  TaxEngine     QAEngine
                                                              │
                                                        Citation plugin
                                                        + LLM plugin
   │           │             │
   └───────────┴── plugins ──┴───────────────┘
        llm | extractor | citation | notification
```

## How the anti-hallucination QA works

Most "AI for CAs" tools confidently misquote sections. This one:

1. Retrieves up to **5 sections** from the local JSONL corpus
   (`data/citations/*.jsonl`) — BM25-lite, offline, deterministic.
2. **Refuses immediately** if the retriever returns nothing.
3. Otherwise builds a tight prompt with **ONLY the cited text** and asks
   the LLM (Ollama by default — open source, local) to summarise it.
4. If the LLM still tries to answer outside the cited material, the
   **overlap gate** in [src/gst_ai/engine/qa_engine.py](src/gst_ai/engine/qa_engine.py)
   rejects the response and emits a refusal.

Result: every accepted answer has at least one citation block with
`source_id`, `section_id`, and the exact statutory text snippet.

## Quickstart

```powershell
git clone https://github.com/kumar1shailesh/AI-tool-to-file-GST-and-maintain-accounts.git
cd AI-tool-to-file-GST-and-maintain-accounts
python -m venv .venv; .\.venv\Scripts\Activate.ps1
pip install -e .

# Inspect what's registered
gstai plugins

# Ingest the bundled invoices and print a trial balance
gstai ingest data/sample_invoices.csv

# Bulk reconciliation against the bundled GSTR-2B fixture
gstai reconcile --ledger data/sample_invoices.csv --gstr2b data/sample_gstr2b.csv \
                --period 052026 --output markdown --out-file recon.md

# GSTR-1 + GSTR-3B Markdown summary for the period
gstai gstr data/sample_invoices.csv --period 052026 --out-file gstr.md

# Income tax — single and side-by-side
gstai tax 1500000 --regime new
gstai compare-tax 1500000 --deductions-old 200000

# Citation-enforced QA
gstai ask "What are the conditions for taking input tax credit?"
gstai ask "Which colour are Saturn's rings?"          # will refuse

# API
copy .env.example .env                # set GST_API_KEY
gstai-serve                           # http://127.0.0.1:8400/
```

## API

All POSTs require `X-Api-Key: $GST_API_KEY` unless `DISABLE_AUTH=true`.

| Endpoint | Purpose |
| --- | --- |
| `POST /ingest` | Read invoices via the configured extractor + post to ledger. |
| `POST /reconcile` | Bulk GSTR-2B vs purchase ledger reconciliation. |
| `POST /reconcile.md` | Same, rendered as Markdown for the CA team. |
| `POST /gstr/prepare` | GSTR-1 + GSTR-3B summary for the period. |
| `POST /tax/compute` | Income-tax computation (new or old regime). |
| `POST /tax/compare` | Old vs new regime side-by-side, recommends one. |
| `POST /qa` | Citation-enforced QA over GST / IT / Companies Act. |
| `POST /qa.md` | Same, Markdown with the citation block. |
| `GET  /health`, `GET /config`, `GET /docs` | Health, active config, Swagger UI. |

## Plugins shipped

| Category | Plugins |
| --- | --- |
| **LLM** | `mock` (deterministic, default for tests), `ollama` (default runtime, open-source), `openai`, `anthropic` |
| **Extractor** | `csv` (default), `excel` / `pdf` / `tally` (stubs ready for live wiring) |
| **Citation** | `local_corpus` (default — bundled JSONL of GST/IT/Companies Act), `mock` (no citations — exercises refusal path) |
| **Notification** | `log` |

Add your own in three lines — see [docs/plugins.md](docs/plugins.md).

## Reconciliation status codes

Every row in the recon output carries one of:

| Status | Meaning |
| --- | --- |
| `MATCH` | Present in both, all values within tolerance. |
| `MATCH_WITH_DIFF` | Present in both, date or other non-tax differences within tolerance. |
| `VALUE_MISMATCH` | Present in both, but tax/taxable values differ beyond tolerance. |
| `MISSING_IN_2B` | Booked in ledger but not yet in GSTR-2B (supplier delay?). |
| `MISSING_IN_LEDGER` | In GSTR-2B but not booked — missed entry. |
| `DUPLICATE_IN_LEDGER` | Same invoice booked twice. |

Tolerances live in [configs/reconciliation_rules.yaml](configs/reconciliation_rules.yaml) — change policy without touching code.

## Safety model

1. **`SUBMIT_TO_GSTN=false`** is the default. The `gst_filer.submit()`
   method hard-refuses unless `SUBMIT_TO_GSTN=true` AND
   `submit_to_gstn: true` are both set. There is no live submission
   adapter — the tool ends at "prepared".
2. **Citation-enforced QA** — see above.
3. **Append-only `audit_log.jsonl`** on every agent decision (ingest,
   reconciliation, tax computation, QA call).
4. **Disclaimer threaded** through CLI, API, Markdown output, and the
   `__disclaimer__` package attribute.

## Tests

```powershell
pytest -q
```

Pytest forces `DISABLE_AUTH=true` and `SUBMIT_TO_GSTN=false` for the suite.
The tests cover models, every plugin, ledger posting + trial balance, the
GST/3B engine, **reconciliation status codes** against the bundled
fixtures (including a deliberate VALUE_MISMATCH and a MISSING_IN_LEDGER),
income-tax computation across regimes, the QA engine's refusal paths, and
every API endpoint.

## Docs

- [docs/architecture.md](docs/architecture.md) — component & data flow.
- [docs/plugins.md](docs/plugins.md) — write a plugin in 3 lines.
- [docs/reconciliation.md](docs/reconciliation.md) — full status taxonomy + tuning.
- [docs/citations.md](docs/citations.md) — extend the corpus.
- [docs/disclaimer.md](docs/disclaimer.md) — long-form legal notice.

## License

MIT
