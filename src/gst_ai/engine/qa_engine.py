from __future__ import annotations

import re

from gst_ai.config import qa_config
from gst_ai.models import Citation, QAResponse


_TOKEN = re.compile(r"[a-zA-Z]{3,}")


def _tokens(text: str) -> set[str]:
    return {m.group(0).lower() for m in _TOKEN.finditer(text or "")}


class QAEngine:
    """Citation-enforced QA.

    Algorithm:
      1. Retrieve top-k sections from the citation plugin.
      2. If no citations come back, refuse to answer.
      3. Compose a tight prompt with ONLY the cited text and ask the LLM to
         summarise it. The LLM is instructed to refuse if the context does
         not cover the question.
      4. Verify the answer has lexical overlap with the citations; otherwise
         flip to refusal (catches the case where a chatty model invents an
         off-context answer)."""

    SYSTEM_PROMPT = (
        "You are an assistant for chartered accountants. Answer the user's "
        "question USING ONLY the cited sections below. If the cited sections "
        "do not directly cover the question, reply exactly: "
        "'I cannot answer this from the available sources — please consult a "
        "qualified Chartered Accountant.' "
        "Quote section numbers in your answer. Do not invent statutory text. "
        "Two to four sentences maximum."
    )

    REFUSAL_MARKER = "I cannot answer this from the available sources"

    def __init__(self, citation_plugin, llm_plugin) -> None:
        self.citation_plugin = citation_plugin
        self.llm_plugin = llm_plugin
        cfg = qa_config()
        self.require_citations = bool(cfg.get("require_citations", True))
        self.min_overlap = float(cfg.get("min_citation_overlap", 0.10))
        self.max_citations = int(cfg.get("max_citations", 5))

    def ask(self, question: str) -> QAResponse:
        citations: list[Citation] = self.citation_plugin.search(question, top_k=self.max_citations)

        if not citations and self.require_citations:
            return QAResponse(
                question=question,
                answer=(
                    "No matching section was found in the citation corpus, "
                    "so the assistant declined to answer. Please consult a "
                    "qualified Chartered Accountant."
                ),
                citations=[],
                refused=True,
                reason="no_citations",
            )

        prompt = self._build_prompt(question, citations)
        answer = self.llm_plugin.generate(prompt, system=self.SYSTEM_PROMPT).strip()

        if self.REFUSAL_MARKER.lower() in answer.lower():
            return QAResponse(
                question=question, answer=answer,
                citations=citations, refused=True, reason="llm_refused",
            )

        if self.require_citations and not self._has_overlap(answer, citations):
            return QAResponse(
                question=question,
                answer=(
                    "The assistant's draft answer did not sufficiently match "
                    "the cited sections, so it was rejected. Please consult a "
                    "qualified Chartered Accountant."
                ),
                citations=citations, refused=True, reason="low_overlap",
            )

        return QAResponse(
            question=question, answer=answer, citations=citations, refused=False,
        )

    def _build_prompt(self, question: str, citations: list[Citation]) -> str:
        lines = ["Context:"]
        for c in citations:
            tag = f"[{c.source_id} § {c.section_id}]"
            title = f" {c.section_title}" if c.section_title else ""
            lines.append(f"- {tag}{title}: {c.text[:600]}")
        lines.append("")
        lines.append(f"Question: {question}")
        lines.append("Answer:")
        return "\n".join(lines)

    def _has_overlap(self, answer: str, citations: list[Citation]) -> bool:
        if not citations:
            return False
        cited_text = " ".join(c.text + " " + (c.section_title or "") for c in citations)
        a, b = _tokens(answer), _tokens(cited_text)
        if not a:
            return False
        overlap = len(a & b) / max(len(a), 1)
        return overlap >= self.min_overlap
