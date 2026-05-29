from __future__ import annotations

from gst_ai.engine import QAEngine
from gst_ai.plugins import get_plugin


def test_qa_returns_citations_for_on_topic():
    qa = QAEngine(
        citation_plugin=get_plugin("citation", "local_corpus"),
        llm_plugin=get_plugin("llm", "mock"),
    )
    resp = qa.ask("What are the conditions for taking input tax credit under GST?")
    assert not resp.refused
    assert resp.citations
    assert any(c.section_id == "16" for c in resp.citations)


def test_qa_refuses_when_no_citations():
    qa = QAEngine(
        citation_plugin=get_plugin("citation", "mock"),
        llm_plugin=get_plugin("llm", "mock"),
    )
    resp = qa.ask("How do I cook biryani?")
    assert resp.refused
    assert resp.reason == "no_citations"


def test_qa_does_not_invent_when_off_corpus():
    """Off-corpus question with local_corpus enabled: either no citation OR
    refusal at the overlap check. Either way the user is protected."""
    qa = QAEngine(
        citation_plugin=get_plugin("citation", "local_corpus"),
        llm_plugin=get_plugin("llm", "mock"),
    )
    resp = qa.ask("which colour are saturn's rings")
    # Either refused outright, or returned only with low-relevance citations.
    if not resp.refused:
        assert all(c.score < 0.6 for c in resp.citations)
