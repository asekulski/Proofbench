"""Loading suites, tasks, providers, and metrics from configuration.

A suite is a YAML file that names the tasks to run, the models to run them
against, the metrics to score with, and how the sandbox should behave. Tasks are
their own YAML files so they can be shared between suites and reviewed on their
own.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field

from . import metrics as _metrics  # noqa: F401  (import triggers registration)
from . import providers as _providers  # noqa: F401  (import triggers registration)
from .core.models import MetricSpec, Task
from .core.sandbox import Sandbox, build_sandbox
from .metrics.base import Metric
from .providers.base import Provider
from .registry import get


class SandboxSpec(BaseModel):
    backend: str = "local"
    timeout_seconds: float = 10.0
    image: str = "python:3.11-slim"


class Suite(BaseModel):
    name: str
    description: str = ""
    tasks_dir: str = ""
    tasks: list[str] = Field(default_factory=list)
    providers: list[str]
    metrics: list[MetricSpec]
    sandbox: SandboxSpec = Field(default_factory=SandboxSpec)
    concurrency: int = 8
    provider_options: dict[str, dict[str, Any]] = Field(default_factory=dict)


def load_suite(path: str | Path) -> Suite:
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    return Suite.model_validate(data)


def load_task(path: str | Path) -> Task:
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    return Task.model_validate(data)


def load_tasks(suite: Suite, base_dir: str | Path = ".") -> list[Task]:
    """Resolve a suite's tasks.

    An explicit `tasks` list wins. Otherwise every YAML file in `tasks_dir` is
    loaded, sorted by id for a stable order.
    """
    base = Path(base_dir)
    if suite.tasks:
        return [load_task(base / item) for item in suite.tasks]
    if suite.tasks_dir:
        folder = base / suite.tasks_dir
        files = sorted(folder.glob("*.yaml")) + sorted(folder.glob("*.yml"))
        tasks = [load_task(f) for f in files]
        return sorted(tasks, key=lambda t: t.id)
    raise ValueError("Suite must set either 'tasks' or 'tasks_dir'.")


def build_provider(spec: str, options: dict[str, dict[str, Any]] | None = None) -> Provider:
    """Build a provider from a 'kind:model' string, for example 'anthropic:claude-sonnet-4-6'."""
    kind, _, model = spec.partition(":")
    cls = get("provider", kind)
    kwargs = dict((options or {}).get(kind, {}))
    return cls(model=model, **kwargs)  # type: ignore[operator]


def build_metric(spec: MetricSpec) -> Metric:
    cls = get("metric", spec.name)
    return cls(**spec.options)  # type: ignore[operator]


def build_sandbox_from_spec(spec: SandboxSpec) -> Sandbox:
    return build_sandbox(spec.backend, spec.timeout_seconds, spec.image)
