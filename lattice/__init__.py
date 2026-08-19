"""Lattice: record and replay for AI agent SDK calls.

Public API:
    lattice.record(name)  -> context manager that records SDK calls to a trace
    lattice.replay(name)  -> context manager that replays a saved trace
    lattice.wrap(client)  -> wrap an Anthropic/OpenAI client for interception
"""

import contextlib

from .recorder import Recorder
from .replayer import Replayer, LatticeReplayError
from .wrappers import wrap

__all__ = ["record", "replay", "wrap", "Recorder", "Replayer", "LatticeReplayError"]
__version__ = "0.1.0"

DEFAULT_TRACES_DIR = "lattice_traces"

# Holds the active session as a tuple: ("record", Recorder) | ("replay", Replayer)
# or None when no session is active. Interceptors read this at call time.
_session = None


def _active_session():
    """Return the active session tuple, or None. Used by the wrappers."""
    return _session


@contextlib.contextmanager
def record(name, traces_dir=DEFAULT_TRACES_DIR):
    """Record every wrapped SDK call made inside this block to a trace file.

    The trace is written to ``<traces_dir>/<name>.json`` on exit.
    """
    global _session
    previous = _session
    recorder = Recorder(name, traces_dir)
    _session = ("record", recorder)
    try:
        yield recorder
    finally:
        recorder.save()
        _session = previous


@contextlib.contextmanager
def replay(name, traces_dir=DEFAULT_TRACES_DIR):
    """Replay a previously recorded trace instead of making real API calls."""
    global _session
    previous = _session
    replayer = Replayer(name, traces_dir)
    _session = ("replay", replayer)
    try:
        yield replayer
    finally:
        _session = previous
