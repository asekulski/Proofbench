from proofbench.core.models import Completion, CompletionRequest, MetricSpec, Task
from proofbench.core.runner import Runner
from proofbench.core.sandbox import LocalSandbox
from proofbench.metrics.functional import FunctionalCorrectness
from proofbench.providers.base import Provider
from proofbench.reporting.leaderboard import build_leaderboard

TASK = Task(
    id="add",
    prompt="Implement add(a, b).",
    entry_point="add",
    tests=["assert add(2, 3) == 5", "assert add(0, 0) == 0"],
)


class CannedProvider(Provider):
    """A provider that always returns the same code, for testing the engine."""

    def __init__(self, model, code):
        super().__init__(model=model)
        self.kind = "canned"
        self._code = code

    async def complete(self, request: CompletionRequest) -> Completion:
        return Completion(text=f"```python\n{self._code}\n```", model=self.model)


async def test_runner_scores_and_ranks():
    good = CannedProvider("good", "def add(a, b):\n    return a + b")
    bad = CannedProvider("bad", "def add(a, b):\n    return a - b")

    runner = Runner(sandbox=LocalSandbox(), concurrency=4)
    results = await runner.run([TASK], [good, bad], [FunctionalCorrectness()])

    rows = build_leaderboard(results, [MetricSpec(name="functional", weight=1.0)])
    assert rows[0].model == "canned:good"
    assert rows[0].overall == 1.0
    assert rows[-1].model == "canned:bad"


async def test_runner_records_provider_errors():
    class Broken(Provider):
        def __init__(self):
            super().__init__(model="broken")
            self.kind = "broken"

        async def complete(self, request):
            raise RuntimeError("no key")

    runner = Runner(sandbox=LocalSandbox())
    results = await runner.run([TASK], [Broken()], [FunctionalCorrectness()])
    assert results[0].error is not None
    assert "no key" in results[0].error
