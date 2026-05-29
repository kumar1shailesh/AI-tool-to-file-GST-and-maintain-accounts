from __future__ import annotations

import os

# Force DISABLE_AUTH before any gst_ai import — pydantic-settings reads env at
# module load and the API singleton wires `require_api_key` at import time.
os.environ["DISABLE_AUTH"] = "true"
os.environ["SUBMIT_TO_GSTN"] = "false"
