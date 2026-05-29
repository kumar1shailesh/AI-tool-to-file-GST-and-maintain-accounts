from __future__ import annotations

from gst_ai.config import llm_settings, settings
from gst_ai.plugins.base import LLMPlugin
from gst_ai.plugins.registry import register_plugin


class OllamaLLMPlugin(LLMPlugin):
    name = "ollama"

    def __init__(self) -> None:
        cfg = llm_settings("ollama")
        self.base_url = (cfg.get("base_url") or settings.ollama_base_url).rstrip("/")
        self.model = cfg.get("model") or "llama3.1:8b"
        self.temperature = float(cfg.get("temperature", 0.1))

    def generate(self, prompt: str, system: str | None = None) -> str:
        import httpx

        body = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": self.temperature},
        }
        if system:
            body["system"] = system
        try:
            r = httpx.post(f"{self.base_url}/api/generate", json=body, timeout=60.0)
            r.raise_for_status()
            return str(r.json().get("response", "")).strip()
        except Exception as exc:
            return f"[ollama-error] {exc.__class__.__name__}: {exc}"


register_plugin("llm", "ollama", OllamaLLMPlugin)
