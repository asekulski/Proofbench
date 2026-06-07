"""Data models shared across the project.

These are deliberately plain. A task describes a problem to solve, a completion
is what a model returned, a score is what a single metric thought of that
completion, and a task result ties them together for one model on one task.
"""

from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, Field


class Message(BaseModel):
    """One chat message handed to a provider."""

    role: str
    content: str


class CompletionRequest(BaseModel):
    """Everything a provider needs to produce a completion.

    The task id is included so that fixture-backed providers (used for offline
    runs and tests) can look up a canned answer. Network providers ignore it.
    """

    task_id: str
    messages: list[Message]
    params: dict[str, Any] = Field(default_factory=dict)


class Completion(BaseModel):
    """A model response plus the bookkeeping we score against."""

    text: str = ""
    prompt_tokens: int = 0
    completion_tokens: int = 0
    latency_seconds: float = 0.0
    model: str = ""
    raw: dict[str, Any] = Field(default_factory=dict)


class Task(BaseModel):
    """A single problem.

    For code tasks the model is asked to implement `entry_point`, and each entry
    in `tests` is an independent Python snippet that asserts something about it.
    Running each test on its own lets us report a pass rate rather than a single
    pass or fail.
    """

    id: str
    kind: str = "code"
    language: str = "python"
    prompt: str
    entry_point: str = ""
    tests: list[str] = Field(default_factory=list)
    reference: str = ""
    metadata: dict[str, Any] = Field(default_factory=dict)


class Score(BaseModel):
    """One metric's verdict on one completion.

    `value` is normalised so that higher is always better and the range is 0 to
    1. The raw numbers behind it live in `detail`.
    """

    metric: str
    value: float
    detail: dict[str, Any] = Field(default_factory=dict)


class TaskResult(BaseModel):
    """The outcome of running one model against one task."""

    task_id: str
    provider: str
    model: str
    completion: Completion
    scores: list[Score] = Field(default_factory=list)
    error: Optional[str] = None

    def value_for(self, metric: str) -> Optional[float]:
        for score in self.scores:
            if score.metric == metric:
                return score.value
        return None


class MetricSpec(BaseModel):
    """How a suite asks for a metric: its name, weight, and any options."""

    name: str
    weight: float = 1.0
    options: dict[str, Any] = Field(default_factory=dict)


class RunReport(BaseModel):
    """A complete run, saved to disk so it can be re-rendered later."""

    suite: str
    created_at: str = ""
    providers: list[str] = Field(default_factory=list)
    metrics: list[MetricSpec] = Field(default_factory=list)
    results: list[TaskResult] = Field(default_factory=list)
