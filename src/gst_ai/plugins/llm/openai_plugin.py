from __future__ import annotations

from gst_ai.config import llm_settings, settings
from gst_ai.plugins.base import LLMPlugin
from gst_ai.plugins.registry import register_plugin


class OpenAILLMPlugin(LLMPlugin):
    name = "openai"

    def __init__(self) -> None:
        cfg = llm_settings("openai")
        self.model = cfg.get("model") or "gpt-4o-mini"
        self.temperature = float(cfg.get("temperature", 0.1))
        self.api_key = settings.openai_api_key

    def generate(self, prompt: str, system: str | None = None) -> str:
        if not self.api_key:
            return "[openai-error] OPENAI_API_KEY missing"
        try:
            from openai import OpenAI
        except ImportError:
            return "[openai-error] openai package not installed"

        msgs = []
        if system:
            msgs.append({"role": "system", "content": system})
        msgs.append({"role": "user", "content": prompt})
        try:
            resp = OpenAI(api_key=self.api_key).chat.completions.create(
                model=self.model, messages=msgs, temperature=self.temperature
            )
            return (resp.choices[0].message.content or "").strip()
        except Exception as exc:
            return f"[openai-error] {exc.__class__.__name__}: {exc}"


register_plugin("llm", "openai", OpenAILLMPlugin)
