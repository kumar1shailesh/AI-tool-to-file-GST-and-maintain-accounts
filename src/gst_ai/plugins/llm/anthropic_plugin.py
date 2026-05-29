from __future__ import annotations

from gst_ai.config import llm_settings, settings
from gst_ai.plugins.base import LLMPlugin
from gst_ai.plugins.registry import register_plugin


class AnthropicLLMPlugin(LLMPlugin):
    name = "anthropic"

    def __init__(self) -> None:
        cfg = llm_settings("anthropic")
        self.model = cfg.get("model") or "claude-sonnet-4-5"
        self.temperature = float(cfg.get("temperature", 0.1))
        self.api_key = settings.anthropic_api_key

    def generate(self, prompt: str, system: str | None = None) -> str:
        if not self.api_key:
            return "[anthropic-error] ANTHROPIC_API_KEY missing"
        try:
            from anthropic import Anthropic
        except ImportError:
            return "[anthropic-error] anthropic package not installed"
        try:
            resp = Anthropic(api_key=self.api_key).messages.create(
                model=self.model, max_tokens=1024, temperature=self.temperature,
                system=system or "",
                messages=[{"role": "user", "content": prompt}],
            )
            return ("".join(b.text for b in resp.content if hasattr(b, "text"))).strip()
        except Exception as exc:
            return f"[anthropic-error] {exc.__class__.__name__}: {exc}"


register_plugin("llm", "anthropic", AnthropicLLMPlugin)
