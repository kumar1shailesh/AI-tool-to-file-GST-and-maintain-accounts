# Writing a plugin

Every external surface is a registered plugin. Contracts live in
[src/gst_ai/plugins/base.py](../src/gst_ai/plugins/base.py). Plugin
modules under `src/gst_ai/plugins/<category>/` are auto-discovered.

## Three-line pattern

```python
from gst_ai.plugins import ExtractorPlugin, register_plugin
from gst_ai.models import Invoice
from pathlib import Path


class TallyXMLExtractor(ExtractorPlugin):
    name = "tally_xml"

    def invoices(self, path: str | Path) -> list[Invoice]:
        ...   # parse the Tally XML export


register_plugin("extractor", "tally_xml", TallyXMLExtractor)
```

Then set `plugins.extractor: tally_xml` in `configs/default.yaml`.

## Contracts

| Category | Interface |
| --- | --- |
| `LLMPlugin` | `generate(prompt, system=None) -> str` |
| `ExtractorPlugin` | `invoices(path) -> list[Invoice]`; optional `gstr2b(path) -> list[GSTR2BRow]` |
| `CitationPlugin` | `search(question, top_k=5) -> list[Citation]` |
| `NotificationPlugin` | `send(*, subject, body, **meta) -> bool` |

## Suggested plugins to add

- **`extractor/xlsx`** — invoices in .xlsx (openpyxl).
- **`extractor/pdf_template`** — PDF invoices using a template registry +
  fall-back LLM line-item extraction.
- **`extractor/zoho`**, **`extractor/tally`** — pull from accounting
  product APIs.
- **`citation/embeddings`** — sentence-transformers / Vertex embedding
  retrieval; keep the `local_corpus` plugin as the offline fallback.
- **`notification/email`**, **`notification/slack`** — drop-in routes for
  the recon summary report.

## Discovery details

`get_plugin("citation", "local_corpus")` triggers a lazy walk of
`gst_ai/plugins/citation/` and imports each module, which runs your
`register_plugin(...)`. `list_plugins("citation")` enumerates what is
currently registered.
