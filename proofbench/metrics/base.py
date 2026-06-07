"""The metric interface.

A metric looks at the evaluation context and returns a single Score. Scoring
runs candidate code through the sandbox, which is blocking work, so `score` is
an ordinary synchronous method. The runner calls it on a worker thread, which
keeps the async event loop free for the network calls to providers.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from ..core.context import EvalContext
from ..core.models import Score


class Metric(ABC):
    name: str = "metric"

    def __init__(self, **options: Any) -> None:
        self.options = options

    @abstractmethod
    def score(self, ctx: EvalContext) -> Score:
        """Return a Score for the completion in the context."""
