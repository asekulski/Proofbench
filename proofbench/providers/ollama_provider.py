"""Ollama provider for locally hosted open models.

Point OLLAMA_HOST at your server if it is not on the default localhost port.
"""

from __future__ import annotations

import os
import time
from typing import Any

import httpx

from ..core.models import Completion, CompletionRequest
from ..registry import register
from .base import Provider

_DEFAULT_MODEL = "llama3"


@register("provider", "ollama")
class OllamaProvider(Provider):
    kind = "ollama"

    async def complete(self, request: CompletionRequest) -> Completion:
        host = os.environ.get("OLLAMA_HOST", "http://localhost:11434").rstrip("/")
        body: dict[str, Any] = {
            "model": self.model or _DEFAULT_MODEL,
            "messages": [{"role": m.role, "content": m.content} for m in request.messages],
            "stream": False,
        }
        options = {k: self.options[k] for k in ("temperature", "num_predict") if k in self.options}
        if options:
            body["options"] = options

        start = time.perf_counter()
        async with httpx.AsyncClient(timeout=300) as client:
            response = await client.post(f"{host}/api/chat", json=body)
            response.raise_for_status()
            data = response.json()
        latency = time.perf_counter() - start

        text = (data.get("message") or {}).get("content", "") or ""
        return Completion(
            text=text,
            prompt_tokens=data.get("prompt_eval_count", 0),
            completion_tokens=data.get("eval_count", 0),
            latency_seconds=latency,
            model=data.get("model", self.model or _DEFAULT_MODEL),
            raw=data,
        )
