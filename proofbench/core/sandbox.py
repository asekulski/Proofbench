"""Run candidate code and report what happened.

Two backends ship with the project. The local backend runs code in a fresh
temporary directory with a wall-clock timeout. It is fast and has no
dependencies, and it is the right choice for trusted benchmark tasks. It does
not isolate the host, so for output you do not trust, use the Docker backend,
which runs each program in a throwaway container with networking disabled.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path


@dataclass
class ExecResult:
    returncode: int
    stdout: str
    stderr: str
    duration: float
    timed_out: bool

    @property
    def ok(self) -> bool:
        return self.returncode == 0 and not self.timed_out


class Sandbox:
    """Base class. A backend turns a program string into an ExecResult."""

    def __init__(self, timeout_seconds: float = 10.0) -> None:
        self.timeout_seconds = timeout_seconds

    def run(self, program: str, timeout: float | None = None) -> ExecResult:
        raise NotImplementedError


class LocalSandbox(Sandbox):
    """Run code with the current interpreter in a temporary working directory."""

    def run(self, program: str, timeout: float | None = None) -> ExecResult:
        limit = timeout if timeout is not None else self.timeout_seconds
        with tempfile.TemporaryDirectory(prefix="proofbench-") as work:
            path = Path(work) / "program.py"
            path.write_text(program, encoding="utf-8")
            start = time.perf_counter()
            try:
                proc = subprocess.run(
                    [sys.executable, "-I", str(path)],
                    capture_output=True,
                    text=True,
                    timeout=limit,
                    cwd=work,
                )
                return ExecResult(
                    returncode=proc.returncode,
                    stdout=proc.stdout,
                    stderr=proc.stderr,
                    duration=time.perf_counter() - start,
                    timed_out=False,
                )
            except subprocess.TimeoutExpired as exc:
                return ExecResult(
                    returncode=124,
                    stdout=_as_text(exc.stdout),
                    stderr=_as_text(exc.stderr) + "\n[timed out]",
                    duration=time.perf_counter() - start,
                    timed_out=True,
                )


class DockerSandbox(Sandbox):
    """Run code in a disposable container with no network access.

    This needs Docker on the path. The image only has to contain a Python
    interpreter. The default is a slim official image.
    """

    def __init__(self, timeout_seconds: float = 10.0, image: str = "python:3.11-slim") -> None:
        super().__init__(timeout_seconds)
        self.image = image
        if shutil.which("docker") is None:
            raise RuntimeError(
                "The docker sandbox backend needs the docker CLI on your PATH."
            )

    def run(self, program: str, timeout: float | None = None) -> ExecResult:
        limit = timeout if timeout is not None else self.timeout_seconds
        with tempfile.TemporaryDirectory(prefix="proofbench-") as work:
            Path(work, "program.py").write_text(program, encoding="utf-8")
            cmd = [
                "docker", "run", "--rm",
                "--network", "none",
                "--memory", "256m",
                "--cpus", "1",
                "-v", f"{work}:/sandbox:ro",
                "-w", "/sandbox",
                self.image,
                "python", "-I", "program.py",
            ]
            start = time.perf_counter()
            try:
                proc = subprocess.run(
                    cmd, capture_output=True, text=True, timeout=limit + 5
                )
                return ExecResult(
                    returncode=proc.returncode,
                    stdout=proc.stdout,
                    stderr=proc.stderr,
                    duration=time.perf_counter() - start,
                    timed_out=False,
                )
            except subprocess.TimeoutExpired as exc:
                return ExecResult(
                    returncode=124,
                    stdout=_as_text(exc.stdout),
                    stderr=_as_text(exc.stderr) + "\n[timed out]",
                    duration=time.perf_counter() - start,
                    timed_out=True,
                )


def _as_text(value: object) -> str:
    if value is None:
        return ""
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    return str(value)


def build_sandbox(backend: str, timeout_seconds: float, image: str = "python:3.11-slim") -> Sandbox:
    """Construct a sandbox from a suite's configuration."""
    backend = backend.lower()
    if backend == "local":
        return LocalSandbox(timeout_seconds=timeout_seconds)
    if backend == "docker":
        return DockerSandbox(timeout_seconds=timeout_seconds, image=image)
    raise ValueError(f"Unknown sandbox backend '{backend}'. Use 'local' or 'docker'.")
