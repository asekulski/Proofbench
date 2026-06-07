"""Execution speed of the generated code.

This metric is registered and ready to use but is not part of the sample suite,
so it doubles as a worked example of adding your own metric. Add it to a suite
by name to turn it on.

It runs the passing-style test snippets and records how long the candidate
takes, then maps the average onto a 0 to 1 score where faster is better. It only
looks at runs that exit cleanly, so a broken solution does not get a misleadingly
quick time.
"""

from __future__ import annotations

from ..core.context import EvalContext
from ..core.extract import extract_code
from ..core.models import Score
from ..registry import register
from .base import Metric


@register("metric", "runtime")
class Runtime(Metric):
    name = "runtime"

    def score(self, ctx: EvalContext) -> Score:
        code = extract_code(ctx.completion.text)
        if not code.strip() or not ctx.task.tests:
            return Score(metric=self.name, value=0.0, detail={"reason": "nothing to run"})

        durations = []
        for test in ctx.task.tests:
            result = ctx.sandbox.run(f"{code}\n\n{test}\n")
            if result.ok:
                durations.append(result.duration)

        if not durations:
            return Score(metric=self.name, value=0.0, detail={"reason": "no passing runs"})

        avg = sum(durations) / len(durations)
        return Score(
            metric=self.name,
            value=1.0 / (1.0 + avg * 50),
            detail={"avg_seconds": round(avg, 4), "runs": len(durations)},
        )
