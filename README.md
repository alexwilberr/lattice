# Lattice

**Record and replay for AI agents.** Lattice wraps the Anthropic and OpenAI
Python SDKs, captures every API call to a human-readable JSON trace, and replays
those exact responses later without hitting the network.

Use it to debug agent failures, write fast and deterministic tests, and replay
exact production runs locally.

## Install

```bash
pip install -e .            # core (no runtime deps)
pip install -e ".[all]"     # also install anthropic + openai
```

Lattice itself has **no runtime dependencies** beyond the standard library. The
`anthropic` and `openai` packages are only needed by your own code.

Requires Python 3.9+.

## Quickstart

```python
import lattice
from anthropic import Anthropic

# Record a run
with lattice.record("my_trace"):
    client = lattice.wrap(Anthropic())
    response = client.messages.create(
        model="claude-opus-4-5",
        max_tokens=100,
        messages=[{"role": "user", "content": "Hello"}],
    )

# Later, replay it perfectly without hitting the API
with lattice.replay("my_trace"):
    client = lattice.wrap(Anthropic())
    response = client.messages.create(
        model="claude-opus-4-5",
        max_tokens=100,
        messages=[{"role": "user", "content": "Hello"}],
    )
    # Returns the exact same response as before — no API call made.
```

OpenAI works the same way:

```python
import lattice
from openai import OpenAI

with lattice.record("openai_trace"):
    client = lattice.wrap(OpenAI())
    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[{"role": "user", "content": "Hello"}],
    )
```

## How it works

- `lattice.wrap(client)` replaces the client's `create` method(s) with a thin
  interceptor. It does **not** change how the SDK works — in record mode it just
  calls the real method and logs the input/output.
- `lattice.record(name)` opens a session; on exit it writes
  `lattice_traces/<name>.json`.
- `lattice.replay(name)` opens a session that serves saved responses and makes
  no network calls.
- Responses are stored as the SDK's `model_dump()` plus a type marker, so on
  replay Lattice rebuilds the exact same response type (e.g. an Anthropic
  `Message`) — `response.content[0].text` behaves identically.

### Trace format

Traces are plain JSON in `lattice_traces/`:

```json
{
  "trace": "my_trace",
  "version": 1,
  "entries": [
    {
      "timestamp": "2026-08-18T23:59:00.000000+00:00",
      "provider": "anthropic",
      "method": "messages.create",
      "request": { "model": "claude-opus-4-5", "max_tokens": 100, "messages": [ ... ] },
      "response": { "__type__": "anthropic.types.message:Message", "data": { ... } }
    }
  ]
}
```

### Replay matching

For each call in replay mode, Lattice finds the first unused entry with the same
provider/method **and** an exactly matching request. If none matches exactly, it
falls back to the next unused entry for that method (call order). If nothing is
left, it raises `LatticeReplayError`.

## Wrapped methods

- Anthropic: `client.messages.create`
- OpenAI: `client.chat.completions.create`, and `client.responses.create` when
  available.

## Limitations

- Synchronous, non-streaming calls only (async clients and streaming responses
  are not yet intercepted).

## Testing

```bash
pip install pytest
pytest                 # from the repo root
```

The test suite uses a fake client, so it needs no API keys and no real SDKs.
