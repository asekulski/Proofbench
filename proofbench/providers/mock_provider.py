"""A provider that answers from a fixtures file instead of an API.

This is what makes the project runnable with no keys and no network. A fixtures
file maps a task id to a code string. The model name selects the profile, so
`mock:strong` and `mock:weak` read `fixtures/strong.json` and
`fixtures/weak.json`. It is also handy in tests, where you want a known answer.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ..core.models import Completion, CompletionRequest
from ..registry import register
from .base import Provider


@register("provider", "mock")
class MockProvider(Provider):
    kind = "mock"

    def __init__(self, model: str = "strong", fixtures_dir: str = "fixtures", **options: Any) -> None:
        super().__init__(model=model or "strong", **options)
        self.profile = self.model
        self.fixtures_dir = Path(fixtures_dir)
        self._answers = self._load()

    def _load(self) -> dict[str, str]:
        path = self.fixtures_dir / f"{self.profile}.json"
        if path.exists():
            return json.loads(path.read_text(encoding="utf-8"))
        return {}

    async def complete(self, request: CompletionRequest) -> Completion:
        code = self._answers.get(request.task_id, "")
        if code:
            text = f"```python\n{code.rstrip()}\n```"
        else:
            text = "I was not able to solve this task."

        prompt_chars = sum(len(m.content) for m in request.messages)
        # A small, deterministic stand-in for real timing and usage so the
        # leaderboard has something to show offline.
        latency = (0.2 if self.profile == "strong" else 0.15) + len(text) / 5000.0
        return Completion(
            text=text,
            prompt_tokens=prompt_chars // 4,
            completion_tokens=max(1, len(text) // 4),
            latency_seconds=round(latency, 4),
            model=f"mock:{self.profile}",
        )
