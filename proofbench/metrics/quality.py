"""Code quality from static analysis.

Correct code can still be a mess. This metric reads the candidate without
running it and reports a maintainability score. Code that does not parse scores
zero, since a syntax error is the worst possible maintainability outcome.

The score comes from radon's maintainability index, which folds together
volume, cyclomatic complexity, and lines of code into a single 0 to 100 number.
We also report average cyclomatic complexity in the detail for context.
"""

from __future__ import annotations

from ..core.context import EvalContext
from ..core.extract import extract_code
from ..core.models import Score
from ..registry import register
from .base import Metric


@register("metric", "quality")
class CodeQuality(Metric):
    name = "quality"

    def score(self, ctx: EvalContext) -> Score:
        code = extract_code(ctx.completion.text)
        if not code.strip():
            return Score(metric=self.name, value=0.0, detail={"reason": "no code found"})

        try:
            compile(code, "<candidate>", "exec")
        except SyntaxError as exc:
            return Score(metric=self.name, value=0.0, detail={"reason": f"syntax error: {exc.msg}"})

        from radon.complexity import cc_visit
        from radon.metrics import mi_visit

        try:
            mi = float(mi_visit(code, multi=True))
        except Exception:  # radon can choke on unusual but valid input
            mi = 0.0
        mi = max(0.0, min(100.0, mi))

        try:
            blocks = cc_visit(code)
            avg_cc = sum(b.complexity for b in blocks) / len(blocks) if blocks else 0.0
        except Exception:
            avg_cc = 0.0

        return Score(
            metric=self.name,
            value=mi / 100.0,
            detail={"maintainability_index": round(mi, 2), "avg_cyclomatic_complexity": round(avg_cc, 2)},
        )
