"""Aggregate task results into a ranked leaderboard.

For each model we average every metric across the tasks it ran, then combine
those averages into one overall score using the weights from the suite. Models
are ranked by the overall score. The same numbers render to a terminal table or
to Markdown for a README or a pull request.
"""

from __future__ import annotations

from collections import defaultdict
from typing import Sequence

from rich.console import Console
from rich.table import Table

from ..core.models import MetricSpec, TaskResult


class LeaderboardRow:
    def __init__(self, model: str) -> None:
        self.model = model
        self.metrics: dict[str, float] = {}
        self.overall: float = 0.0
        self.tasks: int = 0
        self.errors: int = 0


def build_leaderboard(results: Sequence[TaskResult], metric_specs: Sequence[MetricSpec]) -> list[LeaderboardRow]:
    weights = {spec.name: spec.weight for spec in metric_specs}
    total_weight = sum(weights.values()) or 1.0

    grouped: dict[str, list[TaskResult]] = defaultdict(list)
    for result in results:
        grouped[f"{result.provider}:{result.model}"].append(result)

    rows: list[LeaderboardRow] = []
    for model, items in grouped.items():
        row = LeaderboardRow(model)
        row.tasks = len(items)
        row.errors = sum(1 for item in items if item.error)
        for name in weights:
            values = [
                score.value
                for item in items
                for score in item.scores
                if score.metric == name
            ]
            row.metrics[name] = sum(values) / len(values) if values else 0.0
        row.overall = sum(row.metrics[name] * weight for name, weight in weights.items()) / total_weight
        rows.append(row)

    rows.sort(key=lambda r: r.overall, reverse=True)
    return rows


def render_table(rows: Sequence[LeaderboardRow], metric_specs: Sequence[MetricSpec], title: str = "Leaderboard") -> None:
    table = Table(title=title, header_style="bold")
    table.add_column("#", justify="right")
    table.add_column("Model")
    table.add_column("Overall", justify="right")
    for spec in metric_specs:
        table.add_column(spec.name, justify="right")
    table.add_column("Tasks", justify="right")
    table.add_column("Errors", justify="right")

    for rank, row in enumerate(rows, start=1):
        cells = [str(rank), row.model, f"{row.overall:.3f}"]
        cells += [f"{row.metrics.get(spec.name, 0.0):.3f}" for spec in metric_specs]
        cells += [str(row.tasks), str(row.errors)]
        table.add_row(*cells)

    Console().print(table)


def render_markdown(rows: Sequence[LeaderboardRow], metric_specs: Sequence[MetricSpec]) -> str:
    headers = ["Rank", "Model", "Overall"] + [s.name for s in metric_specs] + ["Tasks", "Errors"]
    lines = ["| " + " | ".join(headers) + " |", "| " + " | ".join("---" for _ in headers) + " |"]
    for rank, row in enumerate(rows, start=1):
        cells = [str(rank), row.model, f"{row.overall:.3f}"]
        cells += [f"{row.metrics.get(s.name, 0.0):.3f}" for s in metric_specs]
        cells += [str(row.tasks), str(row.errors)]
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)
