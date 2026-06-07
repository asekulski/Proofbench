import pytest

from proofbench import metrics as _metrics  # noqa: F401  (registers metrics)
from proofbench import providers as _providers  # noqa: F401  (registers providers)
from proofbench.registry import available, get, register


def test_known_providers_and_metrics_are_registered():
    providers = available("provider")
    metrics = available("metric")
    assert {"mock", "anthropic", "openai", "ollama"} <= set(providers)
    assert {"functional", "quality", "latency", "cost", "runtime"} <= set(metrics)


def test_get_unknown_raises_with_helpful_message():
    with pytest.raises(KeyError) as info:
        get("metric", "does-not-exist")
    assert "does-not-exist" in str(info.value)


def test_duplicate_registration_is_rejected():
    @register("metric", "temp-unique-metric")
    class _One:
        pass

    with pytest.raises(ValueError):

        @register("metric", "temp-unique-metric")
        class _Two:
            pass
