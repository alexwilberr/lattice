"""Recorder: captures wrapped SDK calls and writes them to a JSON trace file."""

import json
import os
from datetime import datetime, timezone


class Recorder:
    """Collects intercepted calls in memory and serializes them to disk.

    Each entry captures a UTC timestamp, the provider, the method name, the
    full request inputs, and the full (serialized) response.
    """

    def __init__(self, name, traces_dir="lattice_traces"):
        self.name = name
        self.traces_dir = traces_dir
        self.entries = []
        self.path = os.path.join(traces_dir, "{}.json".format(name))

    def record_call(self, provider, method, request, response):
        self.entries.append(
            {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "provider": provider,
                "method": method,
                "request": request,
                "response": response,
            }
        )

    def save(self):
        """Write the trace to ``<traces_dir>/<name>.json`` as readable JSON."""
        os.makedirs(self.traces_dir, exist_ok=True)
        document = {
            "trace": self.name,
            "version": 1,
            "entries": self.entries,
        }
        with open(self.path, "w", encoding="utf-8") as handle:
            json.dump(document, handle, indent=2, ensure_ascii=False, sort_keys=False)
        return self.path
