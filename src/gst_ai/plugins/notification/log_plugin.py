from __future__ import annotations

import json
import sys
from datetime import datetime, timezone

from gst_ai.plugins.base import NotificationPlugin
from gst_ai.plugins.registry import register_plugin


class LogNotificationPlugin(NotificationPlugin):
    name = "log"

    def send(self, *, subject: str, body: str, **meta) -> bool:
        record = {"ts": datetime.now(timezone.utc).isoformat(), "subject": subject, "body": body, **meta}
        sys.stderr.write(json.dumps(record, default=str) + "\n")
        return True


register_plugin("notification", "log", LogNotificationPlugin)
