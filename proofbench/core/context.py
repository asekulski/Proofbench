"""The bundle of state a metric receives when it scores a completion."""

from __future__ import annotations

from dataclasses import dataclass

from .models import Completion, Task
from .sandbox import Sandbox


@dataclass
class EvalContext:
    """What a metric is given to work with.

    A metric reads the task and the completion, and may use the sandbox to run
    code. Metrics do not depend on each other, so each one extracts the code it
    needs on its own. That keeps them independent and easy to add or remove.
    """

    task: Task
    completion: Completion
    sandbox: Sandbox
