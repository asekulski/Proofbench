"""Functional correctness: does the generated code actually work.

Each task carries a list of independent test snippets. We append each one to
the candidate code and run it in the sandbox. A snippet passes if the program
exits cleanly. The score is the fraction of snippets that pass, so a solution
that handles the easy cases but trips on an edge case lands between 0 and 1
rather than failing outright.
"""

from __future__ import annotations

from ..core.context import EvalContext
from ..core.extract import extract_code
from ..core.models import Score
from ..registry import register
from .base import Metric


@register("metric", "functional")
class FunctionalCorrectness(Metric):
    name = "functional"

    def score(self, ctx: EvalContext) -> Score:
        code = extract_code(ctx.completion.text)
        if not code.strip():
            return Score(metric=self.name, value=0.0, detail={"reason": "no code found"})
        if not ctx.task.tests:
            return Score(metric=self.name, value=0.0, detail={"reason": "task has no tests"})

        passed = 0
        cases = []
        for index, test in enumerate(ctx.task.tests):
            program = f"{code}\n\n{test}\n"
            result = ctx.sandbox.run(program)
            if result.ok:
                passed += 1
                cases.append({"index": index, "passed": True})
            else:
                cases.append({
                    "index": index,
                    "passed": False,
                    "stderr": result.stderr.strip()[-300:],
                    "timed_out": result.timed_out,
                })

        total = len(ctx.task.tests)
        return Score(
            metric=self.name,
            value=passed / total,
            detail={"passed": passed, "total": total, "cases": cases},
        )
