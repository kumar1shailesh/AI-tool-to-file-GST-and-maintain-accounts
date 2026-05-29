from __future__ import annotations

import json
import re
from pathlib import Path

from gst_ai.config import load_citation_sources
from gst_ai.models import Citation
from gst_ai.plugins.base import CitationPlugin
from gst_ai.plugins.registry import register_plugin


_TOKEN = re.compile(r"[a-zA-Z]{3,}")


def _tokenize(text: str) -> set[str]:
    return {m.group(0).lower() for m in _TOKEN.finditer(text or "")}


class LocalCorpusCitationPlugin(CitationPlugin):
    """BM25-lite retrieval over the JSONL corpus in `data/citations/`.

    Each JSONL line is a record:
        {
          "source_id":     "cgst_act",
          "section_id":    "16",
          "section_title": "Eligibility and conditions for taking input tax credit",
          "text":          "..."
        }

    No external embedding model — keeps the platform deterministic and
    offline-safe. Swap with a real embeddings plugin if you need recall on
    paraphrased queries."""

    name = "local_corpus"

    def __init__(self) -> None:
        self._index: list[tuple[Citation, set[str]]] = []
        self._load()

    def _load(self) -> None:
        cfg = load_citation_sources()
        for source in cfg.get("sources") or []:
            path = Path(str(source.get("file")))
            if not path.exists():
                continue
            with path.open(encoding="utf-8") as fh:
                for line in fh:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        rec = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    citation = Citation(
                        source_id=rec.get("source_id") or str(source.get("id")),
                        source_title=str(source.get("title") or rec.get("source_id") or ""),
                        section_id=str(rec.get("section_id") or ""),
                        section_title=rec.get("section_title"),
                        text=str(rec.get("text") or ""),
                    )
                    blob = " ".join([citation.section_title or "", citation.text])
                    self._index.append((citation, _tokenize(blob)))

    def search(self, question: str, top_k: int = 5) -> list[Citation]:
        if not self._index:
            return []
        q_tokens = _tokenize(question)
        if not q_tokens:
            return []
        scored: list[tuple[float, Citation]] = []
        for citation, tokens in self._index:
            if not tokens:
                continue
            overlap = len(q_tokens & tokens)
            if overlap == 0:
                continue
            score = overlap / max(len(q_tokens), 1)
            scored.append((round(score, 4), citation.model_copy(update={"score": round(score, 4)})))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [c for _, c in scored[:top_k]]


register_plugin("citation", "local_corpus", LocalCorpusCitationPlugin)
