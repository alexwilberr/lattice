"""Replayer: loads a trace file and serves saved responses back to callers."""

import json
import os


class LatticeReplayError(RuntimeError):
    """Raised when a call in replay mode has no matching recorded entry."""


class Replayer:
    """Serves recorded responses that match incoming calls.

    Matching strategy, in order of preference:
      1. An unused entry whose provider, method, and request all match exactly.
      2. The next unused entry with the same provider and method (call order).
    This tolerates minor request reordering while still catching missing calls.
    """

    def __init__(self, name, traces_dir="lattice_traces"):
        self.name = name
        self.traces_dir = traces_dir
        self.path = os.path.join(traces_dir, "{}.json".format(name))
        if not os.path.exists(self.path):
            raise LatticeReplayError(
                "No trace found at '{}'. Record it first with lattice.record().".format(
                    self.path
                )
            )
        with open(self.path, "r", encoding="utf-8") as handle:
            document = json.load(handle)
        self.entries = document.get("entries", [])
        self._used = [False] * len(self.entries)

    def next_response(self, provider, method, request):
        exact = self._find(provider, method, request)
        if exact is not None:
            return exact
        ordered = self._find(provider, method, None)
        if ordered is not None:
            return ordered
        raise LatticeReplayError(
            "No recorded response for {}.{} matching the given request in trace '{}'.".format(
                provider, method, self.name
            )
        )

    def _find(self, provider, method, request):
        for index, entry in enumerate(self.entries):
            if self._used[index]:
                continue
            if entry.get("provider") != provider or entry.get("method") != method:
                continue
            if request is not None and entry.get("request") != request:
                continue
            self._used[index] = True
            return entry.get("response")
        return None
