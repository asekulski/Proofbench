# Proofbench

Proofbench runs the same coding tasks against several language models, executes the code each one writes, and scores the results. Instead of trusting a vendor benchmark or a vibe, you point it at a set of tasks and a list of models and it tells you which model actually solved the most problems, wrote the cleanest code, answered fastest, and cost the least.

The focus is models that produce software. A task asks for a function or a program, the model writes it, and Proofbench checks whether the code works by running it against tests, then layers other measurements on top. Everything is built around a small registry, so adding a new task, metric, or model provider is a self contained change that the rest of the code never has to know about.

## How it works

There are four pieces and they stay out of each other's way.

- A **task** describes a problem and carries its own tests. Tasks are plain YAML files.
- A **provider** is an adapter for a model. It takes a request and returns whatever the model said. Anthropic, OpenAI, and Ollama providers ship with the project, plus a mock provider that reads canned answers from a file so the whole thing runs offline.
- A **metric** looks at one answer and returns a score between 0 and 1 where higher is always better. Correctness, code quality, latency, and cost are included.
- The **runner** pairs every task with every model, asks each provider for an answer, runs the generated code in a sandbox, and passes the result to each metric. It then aggregates everything into a ranked leaderboard.

Providers and metrics find each other through a name based registry. The runner only knows the interfaces, not the implementations, which is what keeps the project easy to extend.

## What it measures

The default metrics are:

- **functional**: the fraction of a task's tests that pass when the generated code runs. Each test is independent, so a solution that handles the common cases but misses an edge case lands between 0 and 1 rather than failing outright.
- **quality**: a static analysis score from radon's maintainability index. Code that does not parse scores zero.
- **latency**: how quickly the model answered, mapped so that faster is better.
- **cost**: an estimate in dollars from the token usage and a configurable price table, mapped so that cheaper is better.

A **runtime** metric that times how fast the generated code executes is also included. It is left out of the sample suite on purpose so it can serve as a worked example of turning a metric on.

## Quickstart

The sample suite runs with no API keys. It scores two mock models, one with correct solutions and one with subtle bugs, so you can see the full pipeline immediately.

```
git clone https://github.com/asekulski/Proofbench.git
cd Proofbench
python -m venv .venv
.venv\Scripts\activate          # on macOS or Linux: source .venv/bin/activate
pip install -e .
proofbench run suites/sample.yaml
```

You will see a leaderboard like this:

```
                          Proofbench: sample
  #   Model         Overall   functional   quality   latency    cost   Tasks   Errors
  1   mock:strong     0.928        1.000     0.745     0.810   0.977       5        0
  2   mock:weak       0.642        0.517     0.751     0.845   0.977       5        0
```

The strong model passes every test and ranks first. The weak model passes some and ranks below it. That gap is the whole point of the tool.

## Running real models

Set the keys for the providers you want and either edit the suite or override the models on the command line.

```
set ANTHROPIC_API_KEY=...        # on macOS or Linux: export ANTHROPIC_API_KEY=...
proofbench run suites/sample.yaml --provider anthropic:claude-sonnet-4-6 --provider openai:gpt-4o-mini
```

A provider is named `kind:model`. The kind selects the adapter and the model is passed straight through to the API, so `anthropic:claude-opus-4-6`, `openai:gpt-4o`, and `ollama:llama3` all work. Copy `.env.example` to `.env` to keep your keys out of the shell history.

## Defining a task

A task is a YAML file. The model is told to implement `entry_point`, and each item in `tests` is an independent Python assertion that calls it.

```yaml
id: two-sum
kind: code
language: python
entry_point: two_sum
prompt: |
  Implement a Python function two_sum(nums, target) that returns the indices of
  the two numbers in nums that add up to target. Assume exactly one answer exists.
tests:
  - "assert sorted(two_sum([2, 7, 11, 15], 9)) == [0, 1]"
  - "assert sorted(two_sum([3, 3], 6)) == [0, 1]"
```

Drop the file in a folder and point a suite at it with `tasks_dir`. A suite also lists the models to run and the metrics to score with, each with a weight that decides how much it counts toward the overall score. See `suites/sample.yaml` for a complete example.

## Adding a metric

Subclass `Metric`, register it with a name, and return a `Score`. Nothing else changes, and the metric is immediately usable by name in any suite.

```python
from proofbench.core.context import EvalContext
from proofbench.core.extract import extract_code
from proofbench.core.models import Score
from proofbench.metrics.base import Metric
from proofbench.registry import register


@register("metric", "line-count")
class LineCount(Metric):
    name = "line-count"

    def score(self, ctx: EvalContext) -> Score:
        code = extract_code(ctx.completion.text)
        lines = len(code.splitlines())
        return Score(metric=self.name, value=1.0 / (1.0 + lines / 20), detail={"lines": lines})
```

Adding a provider works the same way. Subclass `Provider`, register it under a kind, and implement `complete`. The existing providers in `proofbench/providers` are short and make good templates.

## Saving and sharing results

Save a full run, then re-render it later without rerunning anything, or export the leaderboard as Markdown for a pull request or a report.

```
proofbench run suites/sample.yaml --out runs/latest.json --markdown leaderboard.md
proofbench report runs/latest.json
proofbench report runs/latest.json --format markdown
```

A saved run holds every answer and every score, so it is also a record you can diff against a later run to see whether a model changed.

## How code is executed

Generated code has to run for the correctness metric to mean anything, so it runs in a sandbox.

The default **local** backend runs each program with the current Python interpreter in a throwaway temporary directory under a wall clock timeout. It is fast and needs nothing extra, and it is the right choice for tasks you wrote and trust. It does not isolate the host, so it should not be pointed at output you do not trust.

The **docker** backend runs each program in a disposable container with networking turned off and memory and CPU capped. Use it for anything untrusted. Switch backends in the suite:

```yaml
sandbox:
  backend: docker
  timeout_seconds: 10
  image: python:3.11-slim
```

## Generating a task with a model

There is a helper that asks a model to draft a new task file from a one line brief. Treat the output as a starting point and read the tests before using them.

```
proofbench generate-task "reverse the words in a sentence" --provider anthropic:claude-sonnet-4-6
```

## Project layout

```
proofbench/
  core/         data models, the runner, the sandbox, code extraction
  providers/    model adapters (mock, anthropic, openai, ollama)
  metrics/      functional, quality, latency, cost, runtime
  reporting/    leaderboard aggregation and saved runs
  config.py     loading suites and tasks, building objects from names
  cli.py        the command line interface
suites/         suite definitions
tasks_data/     task files grouped into folders
fixtures/       canned answers for the mock provider
tests/          the test suite
```

## Running the tests

```
pip install -e ".[dev]"
pytest
```

## Roadmap

- Support for tasks in languages other than Python through the Docker backend.
- A metric that checks generated code against a security linter.
- Repeating each task several times to report variance, not just a single score.
- A small web view for browsing saved runs and comparing them side by side.

## License

MIT. See [LICENSE](LICENSE).
