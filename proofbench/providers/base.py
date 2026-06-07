"""The provider interface.

A provider turns a request into a completion. That is the whole contract.
Network providers talk to an API, the mock provider reads from fixtures, and a
test can supply its own in a few lines.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from ..core.models import Completion, CompletionRequest


class Provider(ABC):
    kind: str = "base"

    def __init__(self, model: str = "", **options: Any) -> None:
        self.model = model
        self.options = options

    @abstractmethod
    async def complete(self, request: CompletionRequest) -> Completion:
        """Return a completion for the request."""

    def label(self) -> str:
        return f"{self.kind}:{self.model}" if self.model else self.kind
