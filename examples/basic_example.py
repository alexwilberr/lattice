"""End-to-end example: record a real Anthropic call, then replay it offline.

Run with an API key set to record:

    export ANTHROPIC_API_KEY=sk-ant-...   # (Windows: setx ANTHROPIC_API_KEY ...)
    python examples/basic_example.py

The first run records to lattice_traces/my_trace.json. Every run after that
replays from the trace with no network access required.
"""

import os

import lattice
from anthropic import Anthropic


TRACE = "my_trace"


def do_call():
    client = lattice.wrap(Anthropic())
    return client.messages.create(
        model="claude-opus-4-5",
        max_tokens=100,
        messages=[{"role": "user", "content": "Hello"}],
    )


def main():
    if os.getenv("ANTHROPIC_API_KEY"):
        print("Recording a real API call...")
        with lattice.record(TRACE):
            response = do_call()
        print("Recorded response:", response.content[0].text)
    else:
        print("ANTHROPIC_API_KEY not set; skipping record step.")

    print("\nReplaying from the saved trace (no API call)...")
    with lattice.replay(TRACE):
        response = do_call()
    print("Replayed response:", response.content[0].text)


if __name__ == "__main__":
    main()
