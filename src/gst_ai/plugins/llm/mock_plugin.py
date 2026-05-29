from __future__ import annotations

from gst_ai.plugins.base import LLMPlugin
from gst_ai.plugins.registry import register_plugin


class MockLLMPlugin(LLMPlugin):
    """Deterministic LLM for tests + offline demos.

    Important: returns the EXACT context bullets from the prompt so the QA
    engine's citation-overlap assertion still passes. Real LLMs paraphrase;
    the mock keeps test runs deterministic.
    """

    name = "mock"

    def generate(self, prompt: str, system: str | None = None) -> str:
        # If the QA engine put a "Context:" block in the prompt, echo a brief
        # summary so the answer always contains words from the cited sections.
        if "Context:" in prompt and "Question:" in prompt:
            ctx_start = prompt.find("Context:") + len("Context:")
            ctx_end = prompt.find("Question:")
            context = prompt[ctx_start:ctx_end].strip()
            first_sentence = context.split(".")[0]
            return f"Based on the cited sections: {first_sentence}."
        first = next((ln.strip() for ln in prompt.splitlines() if ln.strip()), "(empty)")
        return f"[mock-llm] {first[:140]}"


register_plugin("llm", "mock", MockLLMPlugin)
