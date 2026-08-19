"""Tests for Lattice using a fake SDK client (no network, no real SDKs).

The fake client mimics the Anthropic surface (``client.messages.create``) and
returns an object with ``model_dump`` so Lattice serializes it just like a real
pydantic response.
"""

import json
import os
import sys
import tempfile

# Allow running via `pytest` from the repo root without installing the package.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import lattice
from lattice.replayer import LatticeReplayError


class FakeTextBlock:
    def __init__(self, text):
        self.type = "text"
        self.text = text

    def model_dump(self, mode="json"):
        return {"type": self.type, "text": self.text}


class FakeMessage:
    """Stand-in for anthropic.types.Message: real attributes + model_dump."""

    def __init__(self, text):
        self.id = "msg_fake_123"
        self.role = "assistant"
        self.model = "claude-opus-4-5"
        self.content = [FakeTextBlock(text)]

    def model_dump(self, mode="json"):
        return {
            "id": self.id,
            "role": self.role,
            "model": self.model,
            "content": [block.model_dump(mode=mode) for block in self.content],
        }


class FakeMessages:
    def __init__(self, owner):
        self._owner = owner

    def create(self, **kwargs):
        self._owner.call_count += 1
        return FakeMessage("Hello from the fake API")


class FakeAnthropic:
    """Minimal client shaped like Anthropic() for wrap() to detect and patch."""

    def __init__(self):
        self.call_count = 0
        self.messages = FakeMessages(self)


def test_record_writes_trace(tmp_path=None):
    traces_dir = tempfile.mkdtemp()
    client = FakeAnthropic()

    with lattice.record("unit_trace", traces_dir=traces_dir):
        wrapped = lattice.wrap(client)
        response = wrapped.messages.create(
            model="claude-opus-4-5",
            max_tokens=100,
            messages=[{"role": "user", "content": "Hello"}],
        )

    assert response.content[0].text == "Hello from the fake API"
    assert client.call_count == 1

    path = os.path.join(traces_dir, "unit_trace.json")
    assert os.path.exists(path)

    with open(path, "r", encoding="utf-8") as handle:
        document = json.load(handle)

    assert document["trace"] == "unit_trace"
    assert len(document["entries"]) == 1
    entry = document["entries"][0]
    assert entry["provider"] == "anthropic"
    assert entry["method"] == "messages.create"
    assert entry["request"]["model"] == "claude-opus-4-5"
    assert entry["request"]["messages"][0]["content"] == "Hello"
    assert entry["response"]["data"]["content"][0]["text"] == "Hello from the fake API"
    assert "timestamp" in entry


def test_replay_returns_saved_response_without_calling_api():
    traces_dir = tempfile.mkdtemp()

    record_client = FakeAnthropic()
    with lattice.record("replay_trace", traces_dir=traces_dir):
        wrapped = lattice.wrap(record_client)
        wrapped.messages.create(
            model="claude-opus-4-5",
            max_tokens=100,
            messages=[{"role": "user", "content": "Hello"}],
        )
    assert record_client.call_count == 1

    replay_client = FakeAnthropic()
    with lattice.replay("replay_trace", traces_dir=traces_dir):
        wrapped = lattice.wrap(replay_client)
        response = wrapped.messages.create(
            model="claude-opus-4-5",
            max_tokens=100,
            messages=[{"role": "user", "content": "Hello"}],
        )

    assert response.content[0].text == "Hello from the fake API"
    # No real call happened during replay.
    assert replay_client.call_count == 0


def test_replay_missing_call_raises():
    traces_dir = tempfile.mkdtemp()

    with lattice.record("partial_trace", traces_dir=traces_dir):
        wrapped = lattice.wrap(FakeAnthropic())
        wrapped.messages.create(model="claude-opus-4-5", max_tokens=1, messages=[])

    error_raised = False
    with lattice.replay("partial_trace", traces_dir=traces_dir):
        wrapped = lattice.wrap(FakeAnthropic())
        wrapped.messages.create(model="claude-opus-4-5", max_tokens=1, messages=[])
        try:
            # Second call has no recorded counterpart.
            wrapped.messages.create(model="claude-opus-4-5", max_tokens=1, messages=[])
        except LatticeReplayError:
            error_raised = True

    assert error_raised


def test_no_session_is_passthrough():
    client = lattice.wrap(FakeAnthropic())
    response = client.messages.create(model="claude-opus-4-5", max_tokens=1, messages=[])
    assert response.content[0].text == "Hello from the fake API"


if __name__ == "__main__":
    test_record_writes_trace()
    test_replay_returns_saved_response_without_calling_api()
    test_replay_missing_call_raises()
    test_no_session_is_passthrough()
    print("All tests passed.")
