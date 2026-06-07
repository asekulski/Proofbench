"""Response latency: how long the model took to answer.

Lower is better, so we map seconds onto a 0 to 1 score where a fast answer sits
near 1 and a slow one decays toward 0. The raw seconds are kept in the detail.
"""

from __future__ import annotations

from ..core.context import EvalContext
from ..core.models import Score
from ..registry import register
from .base import Metric


@register("metric", "latency")
class Latency(Metric):
    name = "latency"

    def score(self, ctx: EvalContext) -> Score:
        seconds = max(0.0, ctx.completion.latency_seconds)
        return Score(
            metric=self.name,
            value=1.0 / (1.0 + seconds),
            detail={"latency_seconds": round(seconds, 4)},
        )
