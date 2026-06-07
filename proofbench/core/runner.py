"""The evaluation engine.

For every task and every model the runner builds a prompt, asks the provider for
a completion, then scores that completion with each metric. Provider calls are
async so many can be in flight at once, and the blocking metric work runs on
worker threads. A semaphore caps how many tasks run concurrently so a large
suite does not open hundreds of connections at once.
"""

from __future__ import annotations

import asyncio
from typing import Iterable, Sequence

from ..metrics.base import Metric
from ..providers.base import Provider
from .context import EvalContext
from .models import Completion, CompletionRequest, Message, Score, Task, TaskResult
from .sandbox import Sandbox

_CODE_SYSTEM = (
    "You are an expert software engineer. Implement exactly what the user asks "
    "for. Respond with a single fenced Python code block and nothing else. Do "
    "not include explanations, examples, or test code."
)

_TEXT_SYSTEM = "Answer the user's question accurately and concisely."


def build_messages(task: Task) -> list[Message]:
    system = _CODE_SYSTEM if task.kind == "code" else _TEXT_SYSTEM
    return [Message(role="system", content=system), Message(role="user", content=task.prompt)]


class Runner:
    def __init__(self, sandbox: Sandbox, concurrency: int = 8) -> None:
        self.sandbox = sandbox
        self._semaphore = asyncio.Semaphore(max(1, concurrency))

    async def _evaluate(self, task: Task, provider: Provider, metrics: Sequence[Metric]) -> TaskResult:
        async with self._semaphore:
            request = CompletionRequest(task_id=task.id, messages=build_messages(task))
            try:
                completion = await provider.complete(request)
            except Exception as exc:
                return TaskResult(
                    task_id=task.id,
                    provider=provider.kind,
                    model=provider.model,
                    completion=Completion(model=provider.model),
                    error=f"{type(exc).__name__}: {exc}",
                )

            ctx = EvalContext(task=task, completion=completion, sandbox=self.sandbox)
            scored = await asyncio.gather(
                *(asyncio.to_thread(metric.score, ctx) for metric in metrics),
                return_exceptions=True,
            )

            scores: list[Score] = []
            for metric, outcome in zip(metrics, scored):
                if isinstance(outcome, Exception):
                    scores.append(Score(metric=metric.name, value=0.0, detail={"error": str(outcome)}))
                else:
                    scores.append(outcome)

            return TaskResult(
                task_id=task.id,
                provider=provider.kind,
                model=provider.model,
                completion=completion,
                scores=scores,
            )

    async def run(
        self,
        tasks: Iterable[Task],
        providers: Sequence[Provider],
        metrics: Sequence[Metric],
    ) -> list[TaskResult]:
        jobs = [
            self._evaluate(task, provider, metrics)
            for task in tasks
            for provider in providers
        ]
        return list(await asyncio.gather(*jobs))
