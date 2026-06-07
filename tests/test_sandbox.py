from proofbench.core.sandbox import LocalSandbox


def test_clean_exit_is_ok():
    result = LocalSandbox().run("print('hello')")
    assert result.ok
    assert "hello" in result.stdout


def test_failing_assert_is_not_ok():
    result = LocalSandbox().run("assert 1 == 2")
    assert not result.ok
    assert result.returncode != 0


def test_timeout_is_reported():
    result = LocalSandbox(timeout_seconds=1).run("while True:\n    pass")
    assert result.timed_out
    assert not result.ok
