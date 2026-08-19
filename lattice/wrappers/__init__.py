"""Wrappers that intercept SDK calls without changing SDK behavior.

The interceptor is a thin pass-through: in record mode it calls the real
method and logs the request/response; in replay mode it returns the saved
response and makes no network call. When no session is active, it is a no-op
that simply delegates to the original method.
"""

import functools
import importlib
import json
from types import SimpleNamespace

__all__ = ["wrap", "make_interceptor", "serialize_response", "deserialize_response"]


def wrap(client):
    """Wrap an Anthropic or OpenAI client so its calls are intercepted.

    Returns the same client instance (mutated in place); the underlying SDK
    behavior is unchanged.
    """
    module = type(client).__module__ or ""

    if module.startswith("anthropic") or hasattr(client, "messages"):
        from .anthropic_wrapper import wrap_anthropic

        return wrap_anthropic(client)

    if module.startswith("openai") or hasattr(client, "chat") or hasattr(client, "responses"):
        from .openai_wrapper import wrap_openai

        return wrap_openai(client)

    raise TypeError(
        "lattice.wrap() does not know how to wrap a client of type "
        "{!r}. Supported: Anthropic and OpenAI clients.".format(type(client))
    )


def make_interceptor(original, provider, method):
    """Build a drop-in replacement for ``original`` bound method."""

    @functools.wraps(original)
    def interceptor(*args, **kwargs):
        # Imported lazily to avoid a circular import at package load time.
        import lattice

        session = lattice._active_session()
        if session is None:
            return original(*args, **kwargs)

        mode, handler = session
        request = _json_safe(kwargs)

        if mode == "record":
            response = original(*args, **kwargs)
            handler.record_call(provider, method, request, serialize_response(response))
            return response

        if mode == "replay":
            envelope = handler.next_response(provider, method, request)
            return deserialize_response(envelope)

        return original(*args, **kwargs)

    return interceptor


def serialize_response(response):
    """Convert an SDK response into a JSON-friendly envelope for storage."""
    response_type = type(response)
    type_path = "{}:{}".format(response_type.__module__, response_type.__qualname__)
    if hasattr(response, "model_dump"):
        data = response.model_dump(mode="json")
    else:
        data = _json_safe(response)
    return {"__type__": type_path, "data": data}


def deserialize_response(envelope):
    """Reconstruct a response from a stored envelope.

    If the original type (e.g. an Anthropic/OpenAI pydantic model) can be
    imported, rebuild the exact type so attribute access matches the live SDK.
    Otherwise fall back to attribute-accessible namespaces.
    """
    type_path = envelope.get("__type__")
    data = envelope.get("data")

    cls = _import_type(type_path) if type_path else None
    if cls is not None and hasattr(cls, "model_validate"):
        try:
            return cls.model_validate(data)
        except Exception:
            pass
    return _to_namespace(data)


def _import_type(type_path):
    if not type_path or ":" not in type_path:
        return None
    module_name, qualname = type_path.split(":", 1)
    try:
        obj = importlib.import_module(module_name)
    except Exception:
        return None
    for part in qualname.split("."):
        obj = getattr(obj, part, None)
        if obj is None:
            return None
    return obj


def _to_namespace(value):
    if isinstance(value, dict):
        converted = {key: _to_namespace(val) for key, val in value.items()}
        try:
            return SimpleNamespace(**converted)
        except TypeError:
            return converted
    if isinstance(value, list):
        return [_to_namespace(item) for item in value]
    return value


def _json_safe(obj):
    """Round-trip through JSON so requests are serializable and comparable."""
    return json.loads(json.dumps(obj, default=_json_default))


def _json_default(obj):
    if hasattr(obj, "model_dump"):
        return obj.model_dump(mode="json")
    if hasattr(obj, "__dict__"):
        return vars(obj)
    return str(obj)
