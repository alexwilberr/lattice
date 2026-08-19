"""Interception for the OpenAI Python SDK."""

from . import make_interceptor


def wrap_openai(client):
    """Patch OpenAI create methods to route through Lattice.

    Covers ``client.chat.completions.create`` and, when available on the
    installed SDK version, ``client.responses.create``.
    """
    chat = getattr(client, "chat", None)
    if chat is not None:
        completions = getattr(chat, "completions", None)
        if completions is not None and hasattr(completions, "create"):
            completions.create = make_interceptor(
                completions.create, "openai", "chat.completions.create"
            )

    responses = getattr(client, "responses", None)
    if responses is not None and hasattr(responses, "create"):
        responses.create = make_interceptor(
            responses.create, "openai", "responses.create"
        )

    return client
