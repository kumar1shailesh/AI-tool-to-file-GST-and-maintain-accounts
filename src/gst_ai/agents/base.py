from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from gst_ai.config import load_main_config


class BaseAgent:
    name: str = "base"

    def __init__(self) -> None:
        audit = load_main_config().get("audit") or {}
        self._audit_enabled = bool(audit.get("enabled", True))
        self._audit_path = Path(audit.get("file") or "./audit_log.jsonl")

    def audit(self, event: str, payload: dict) -> None:
        if not self._audit_enabled:
            return
        record = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "agent": self.name,
            "event": event,
            **payload,
        }
        try:
            self._audit_path.parent.mkdir(parents=True, exist_ok=True)
            with self._audit_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(record, default=str) + "\n")
        except OSError:
            pass
