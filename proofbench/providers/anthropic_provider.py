"""Anthropic Messages API provider."""

from __future__ import annotations

import os
import time
from typing import Any

import httpx

from ..core.models import Completion, CompletionRequest
from ..registry import register
from .base import Provider

_API = "https://api.anthropic.com/v1/messages"
_DEFAULT_MODEL = "claude-sonnet-4-6"


@register("provider", "anthropic")
class AnthropicProvider(Provider):
    kind = "anthropic"

    async def complete(self, request: CompletionRequest) -> Completion:
        key = os.environ.get("ANTHROPIC_API_KEY")
        if not key:
            raise RuntimeError("ANTHROPIC_API_KEY is not set.")

        system = "\n\n".join(m.content for m in request.messages if m.role == "system")
        chat = [
            {"role": m.role, "content": m.content}
            for m in request.messages
            if m.role != "system"
        ]
        body: dict[str, Any] = {
            "model": self.model or _DEFAULT_MODEL,
            "max_tokens": self.options.get("max_tokens", 2048),
            "messages": chat,
        }
        if system:
            body["system"] = system
        if "temperature" in self.options:
            body["temperature"] = self.options["temperature"]

        headers = {
            "x-api-key": key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        }

        start = time.perf_counter()
        async with httpx.AsyncClient(timeout=120) as client:
            response = await client.post(_API, json=body, headers=headers)
            response.raise_for_status()
            data = response.json()
        latency = time.perf_counter() - start

        text = "".join(
            block.get("text", "")
            for block in data.get("content", [])
            if block.get("type") == "text"
        )
        usage = data.get("usage", {})
        return Completion(
            text=text,
            prompt_tokens=usage.get("input_tokens", 0),
            completion_tokens=usage.get("output_tokens", 0),
            latency_seconds=latency,
            model=data.get("model", self.model or _DEFAULT_MODEL),
            raw=data,
        )
