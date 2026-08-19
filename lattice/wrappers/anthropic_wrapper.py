"""Interception for the Anthropic Python SDK."""

from . import make_interceptor


def wrap_anthropic(client):
    """Patch ``client.messages.create`` to route through Lattice.

    The resource objects are cached on the client, so replacing the bound
    method on the instance is enough and does not affect other clients.
    """
    messages = getattr(client, "messages", None)
    if messages is not None and hasattr(messages, "create"):
        messages.create = make_interceptor(
            messages.create, "anthropic", "messages.create"
        )
    return client
