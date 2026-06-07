"""A small plugin registry.

Providers, metrics, and other extension points register themselves here with a
decorator. The rest of the code looks them up by name, so adding a new metric or
provider is a matter of dropping a file in the right package and decorating the
class. Nothing else needs to change.
"""

from __future__ import annotations

from typing import Callable, TypeVar

T = TypeVar("T")

_REGISTRY: dict[str, dict[str, object]] = {}


def register(kind: str, name: str) -> Callable[[T], T]:
    """Register an object under a kind and name.

    Example:
        @register("metric", "functional")
        class FunctionalCorrectness(Metric):
            ...
    """

    def decorator(obj: T) -> T:
        bucket = _REGISTRY.setdefault(kind, {})
        if name in bucket:
            raise ValueError(f"{kind} '{name}' is already registered")
        bucket[name] = obj  # type: ignore[assignment]
        return obj

    return decorator


def get(kind: str, name: str) -> object:
    """Look up a registered object, raising a clear error if it is missing."""
    try:
        return _REGISTRY[kind][name]
    except KeyError:
        known = ", ".join(available(kind)) or "none"
        raise KeyError(
            f"No {kind} registered under '{name}'. Known {kind}s: {known}."
        ) from None


def available(kind: str) -> list[str]:
    """Return the sorted names registered for a kind."""
    return sorted(_REGISTRY.get(kind, {}))
