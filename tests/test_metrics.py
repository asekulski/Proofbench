from proofbench.core.context import EvalContext
from proofbench.core.models import Completion, Task
from proofbench.core.sandbox import LocalSandbox
from proofbench.metrics.functional import FunctionalCorrectness
from proofbench.metrics.quality import CodeQuality

TASK = Task(
    id="add",
    prompt="Implement add(a, b).",
    entry_point="add",
    tests=[
        "assert add(2, 3) == 5",
        "assert add(-1, 1) == 0",
    ],
)


def _ctx(text: str) -> EvalContext:
    return EvalContext(task=TASK, completion=Completion(text=text, model="mock:test"), sandbox=LocalSandbox())


def test_functional_full_pass():
    score = FunctionalCorrectness().score(_ctx("```python\ndef add(a, b):\n    return a + b\n```"))
    assert score.value == 1.0
    assert score.detail["passed"] == 2


def test_functional_partial_pass():
    # Correct for the first case only.
    code = "```python\ndef add(a, b):\n    return a + b if a > 0 else 99\n```"
    score = FunctionalCorrectness().score(_ctx(code))
    assert 0.0 < score.value < 1.0


def test_functional_no_code():
    score = FunctionalCorrectness().score(_ctx("I cannot help with that."))
    assert score.value == 0.0


def test_quality_rewards_valid_code():
    score = CodeQuality().score(_ctx("```python\ndef add(a, b):\n    return a + b\n```"))
    assert score.value > 0.0


def test_quality_punishes_syntax_error():
    score = CodeQuality().score(_ctx("```python\ndef add(a, b)\n    return a + b\n```"))
    assert score.value == 0.0
