"""OpenAI Chat Completions API provider.

This also works with any service that exposes a compatible endpoint. Set
OPENAI_BASE_URL to point it elsewhere.
"""

from __future__ import annotations

import os
import time
from typing import Any

import httpx

from ..core.models import Completion, CompletionRequest
from ..registry import register
from .base import Provider

_DEFAULT_MODEL = "gpt-4o-mini"


@register("provider", "openai")
class OpenAIProvider(Provider):
    kind = "openai"

    async def complete(self, request: CompletionRequest) -> Completion:
        key = os.environ.get("OPENAI_API_KEY")
        if not key:
            raise RuntimeError("OPENAI_API_KEY is not set.")
        base = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")

        body: dict[str, Any] = {
            "model": self.model or _DEFAULT_MODEL,
            "messages": [{"role": m.role, "content": m.content} for m in request.messages],
        }
        if "temperature" in self.options:
            body["temperature"] = self.options["temperature"]
        if "max_tokens" in self.options:
            body["max_tokens"] = self.options["max_tokens"]

        headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}

        start = time.perf_counter()
        async with httpx.AsyncClient(timeout=120) as client:
            response = await client.post(
                f"{base}/chat/completions", json=body, headers=headers
            )
            response.raise_for_status()
            data = response.json()
        latency = time.perf_counter() - start

        choice = (data.get("choices") or [{}])[0]
        text = (choice.get("message") or {}).get("content", "") or ""
        usage = data.get("usage", {})
        return Completion(
            text=text,
            prompt_tokens=usage.get("prompt_tokens", 0),
            completion_tokens=usage.get("completion_tokens", 0),
            latency_seconds=latency,
            model=data.get("model", self.model or _DEFAULT_MODEL),
            raw=data,
        )
