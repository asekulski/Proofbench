"""Token cost: what the answer would cost to produce.

Prices are per million tokens and are matched against the model name by
substring, so a price table does not need to list every exact model id. The
table is only a default. Override it per run through the metric options in a
suite if your pricing differs.

Cheaper is better, so the dollar estimate is mapped onto a 0 to 1 score. The
estimate and the token counts stay in the detail.
"""

from __future__ import annotations

from typing import Any

from ..core.context import EvalContext
from ..core.models import Score
from ..registry import register
from .base import Metric

# (input per million tokens, output per million tokens) in US dollars.
_DEFAULT_PRICES: dict[str, tuple[float, float]] = {
    "claude-opus": (15.0, 75.0),
    "claude-sonnet": (3.0, 15.0),
    "claude-haiku": (0.8, 4.0),
    "claude": (3.0, 15.0),
    "gpt-4o-mini": (0.15, 0.6),
    "gpt-4o": (2.5, 10.0),
    "gpt": (0.5, 1.5),
    "llama": (0.0, 0.0),
    "ollama": (0.0, 0.0),
    "mock": (0.1, 0.3),
}


@register("metric", "cost")
class TokenCost(Metric):
    name = "cost"

    def __init__(self, prices: dict[str, Any] | None = None, **options: Any) -> None:
        super().__init__(**options)
        self.prices = {**_DEFAULT_PRICES, **(prices or {})}

    def _price_for(self, model: str) -> tuple[float, float]:
        name = (model or "").lower()
        for key, price in self.prices.items():
            if key in name:
                return tuple(price)  # type: ignore[return-value]
        return (1.0, 3.0)

    def score(self, ctx: EvalContext) -> Score:
        comp = ctx.completion
        price_in, price_out = self._price_for(comp.model)
        usd = (comp.prompt_tokens * price_in + comp.completion_tokens * price_out) / 1_000_000
        return Score(
            metric=self.name,
            value=1.0 / (1.0 + usd * 1000),
            detail={
                "estimated_usd": round(usd, 6),
                "prompt_tokens": comp.prompt_tokens,
                "completion_tokens": comp.completion_tokens,
            },
        )
