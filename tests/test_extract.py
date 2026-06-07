from proofbench.core.extract import extract_code


def test_extracts_fenced_python_block():
    text = "Here you go:\n```python\ndef f():\n    return 1\n```\nDone."
    assert extract_code(text) == "def f():\n    return 1"


def test_prefers_longest_block():
    text = "```python\nx = 1\n```\nand\n```python\ndef big():\n    return 42\n```"
    assert "def big()" in extract_code(text)


def test_untagged_fence_is_accepted():
    text = "```\nprint('hi')\n```"
    assert extract_code(text) == "print('hi')"


def test_falls_back_to_raw_text():
    assert extract_code("def f():\n    return 1") == "def f():\n    return 1"


def test_empty_input():
    assert extract_code("") == ""
