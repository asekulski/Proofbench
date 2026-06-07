"""Saving and loading runs.

A run is stored as a single JSON file holding the suite name, the providers and
metrics used, and every task result. That is enough to rebuild the leaderboard
later or to compare two runs without rerunning anything.
"""

from __future__ import annotations

from pathlib import Path

from ..core.models import RunReport


def save_report(report: RunReport, path: str | Path) -> None:
    target = Path(path)
    if target.parent:
        target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(report.model_dump_json(indent=2), encoding="utf-8")


def load_report(path: str | Path) -> RunReport:
    return RunReport.model_validate_json(Path(path).read_text(encoding="utf-8"))
