import json

from proofbench.core.models import CompletionRequest, Message
from proofbench.providers.mock_provider import MockProvider


async def test_returns_fixture_answer(tmp_path):
    (tmp_path / "strong.json").write_text(
        json.dumps({"add": "def add(a, b):\n    return a + b\n"}), encoding="utf-8"
    )
    provider = MockProvider(model="strong", fixtures_dir=str(tmp_path))
    request = CompletionRequest(task_id="add", messages=[Message(role="user", content="add")])

    completion = await provider.complete(request)

    assert "def add" in completion.text
    assert completion.text.strip().startswith("```python")
    assert completion.model == "mock:strong"


async def test_unknown_task_returns_no_solution(tmp_path):
    (tmp_path / "strong.json").write_text("{}", encoding="utf-8")
    provider = MockProvider(model="strong", fixtures_dir=str(tmp_path))
    request = CompletionRequest(task_id="missing", messages=[Message(role="user", content="x")])

    completion = await provider.complete(request)

    assert "def " not in completion.text
