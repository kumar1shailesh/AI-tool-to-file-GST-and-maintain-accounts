from __future__ import annotations

from gst_ai.plugins import get_plugin, list_plugins


def test_all_plugin_categories_discovered():
    assert {"mock", "ollama", "openai", "anthropic"} <= set(list_plugins("llm"))
    assert {"csv", "excel", "pdf", "tally"} <= set(list_plugins("extractor"))
    assert {"local_corpus", "mock"} <= set(list_plugins("citation"))
    assert {"log"} <= set(list_plugins("notification"))


def test_csv_extractor_reads_invoices():
    plugin = get_plugin("extractor", "csv")
    invs = plugin.invoices("./data/sample_invoices.csv")
    assert len(invs) >= 8
    assert any(i.direction == "sales" for i in invs)
    assert any(i.direction == "purchase" for i in invs)


def test_csv_extractor_reads_gstr2b():
    plugin = get_plugin("extractor", "csv")
    rows = plugin.gstr2b("./data/sample_gstr2b.csv")
    assert len(rows) >= 4


def test_local_corpus_returns_citations_for_itc_query():
    plugin = get_plugin("citation", "local_corpus")
    cits = plugin.search("conditions for taking input tax credit", top_k=3)
    assert len(cits) >= 1
    assert any(c.section_id == "16" for c in cits)


def test_local_corpus_returns_nothing_for_off_topic():
    plugin = get_plugin("citation", "local_corpus")
    cits = plugin.search("which colour are saturn rings", top_k=3)
    # Off-corpus query — may return 0 or low overlap; the QA engine handles
    # both refusal paths in its own test.
    assert all(c.score <= 0.5 for c in cits)
