"""The proofbench command-line interface."""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console

from .config import (
    build_metric,
    build_provider,
    build_sandbox_from_spec,
    load_suite,
    load_tasks,
)
from .core.models import CompletionRequest, Message, RunReport
from .core.runner import Runner
from .registry import available
from .reporting.leaderboard import build_leaderboard, render_markdown, render_table
from .reporting.store import load_report, save_report

app = typer.Typer(
    add_completion=False,
    help="Proofbench: a modular evaluation harness for code-generating language models.",
)
console = Console()


@app.command()
def run(
    suite_path: Path = typer.Argument(..., help="Path to a suite YAML file."),
    provider: Optional[list[str]] = typer.Option(
        None, "--provider", "-p", help="Override the suite's providers. Repeatable."
    ),
    limit: Optional[int] = typer.Option(None, "--limit", "-n", help="Run only the first N tasks."),
    out: Optional[Path] = typer.Option(None, "--out", "-o", help="Save the full run to a JSON file."),
    markdown: Optional[Path] = typer.Option(None, "--markdown", help="Write the leaderboard as Markdown."),
) -> None:
    """Run a suite and print the leaderboard."""
    suite = load_suite(suite_path)

    tasks = load_tasks(suite)
    if limit:
        tasks = tasks[:limit]

    provider_specs = provider or suite.providers
    providers = [build_provider(spec, suite.provider_options) for spec in provider_specs]
    metrics = [build_metric(spec) for spec in suite.metrics]
    sandbox = build_sandbox_from_spec(suite.sandbox)

    console.print(
        f"Running [bold]{suite.name}[/bold]: {len(tasks)} tasks x {len(providers)} models "
        f"x {len(metrics)} metrics"
    )

    runner = Runner(sandbox=sandbox, concurrency=suite.concurrency)
    results = asyncio.run(runner.run(tasks, providers, metrics))

    rows = build_leaderboard(results, suite.metrics)
    render_table(rows, suite.metrics, title=f"Proofbench: {suite.name}")

    errors = [r for r in results if r.error]
    if errors:
        console.print(f"[yellow]{len(errors)} task runs returned an error.[/yellow]")
        for result in errors[:5]:
            console.print(f"  {result.provider}:{result.model} on {result.task_id}: {result.error}")

    report = RunReport(
        suite=suite.name,
        created_at=datetime.now(timezone.utc).isoformat(),
        providers=provider_specs,
        metrics=suite.metrics,
        results=results,
    )
    if out:
        save_report(report, out)
        console.print(f"Saved run to [bold]{out}[/bold]")
    if markdown:
        markdown.parent.mkdir(parents=True, exist_ok=True)
        markdown.write_text(render_markdown(rows, suite.metrics) + "\n", encoding="utf-8")
        console.print(f"Wrote Markdown leaderboard to [bold]{markdown}[/bold]")


@app.command(name="list")
def list_extensions(kind: str = typer.Argument("all", help="One of: providers, metrics, all.")) -> None:
    """List the registered providers and metrics."""
    if kind in ("providers", "all"):
        console.print("[bold]Providers[/bold]: " + ", ".join(available("provider")))
    if kind in ("metrics", "all"):
        console.print("[bold]Metrics[/bold]: " + ", ".join(available("metric")))


@app.command()
def report(
    results_path: Path = typer.Argument(..., help="A run JSON file written by 'run --out'."),
    fmt: str = typer.Option("table", "--format", "-f", help="table or markdown."),
) -> None:
    """Re-render the leaderboard from a saved run."""
    saved = load_report(results_path)
    rows = build_leaderboard(saved.results, saved.metrics)
    if fmt == "markdown":
        print(render_markdown(rows, saved.metrics))
    else:
        render_table(rows, saved.metrics, title=f"Proofbench: {saved.suite}")


@app.command(name="generate-task")
def generate_task(
    brief: str = typer.Argument(..., help="A short description of the task to generate."),
    provider: str = typer.Option("anthropic:claude-sonnet-4-6", "--provider", "-p"),
) -> None:
    """Ask a model to draft a new task file from a one-line brief.

    The output is a task YAML you can review and drop into a tasks folder. This
    is a starting point, not a finished task. Always read the generated tests
    before trusting them.
    """
    schema = (
        "Produce a YAML document with these fields and nothing else:\n"
        "id: a short kebab-case identifier\n"
        "kind: code\n"
        "language: python\n"
        "entry_point: the function name the solver must implement\n"
        "prompt: a clear problem statement naming the function and its signature\n"
        "tests: a list of independent Python assert statements that call the function\n"
    )
    messages = [
        Message(role="system", content="You write precise coding-evaluation tasks. Output only YAML."),
        Message(role="user", content=f"{schema}\nThe task should cover: {brief}"),
    ]
    built = build_provider(provider)
    request = CompletionRequest(task_id="generated", messages=messages)
    completion = asyncio.run(built.complete(request))
    print(completion.text)


def main() -> None:
    app()


if __name__ == "__main__":
    main()
