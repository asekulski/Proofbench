"""Pull runnable code out of a model response.

Models usually wrap code in a fenced block, sometimes with a language tag and
sometimes with prose around it. When there is no fence we assume the whole
response is meant to be code.
"""

from __future__ import annotations

import re

_FENCE = re.compile(r"```[ \t]*([a-zA-Z0-9_+-]*)[ \t]*\r?\n(.*?)```", re.DOTALL)


def extract_code(text: str) -> str:
    """Return the most likely code body from a model response.

    If the response has fenced blocks we prefer ones tagged as Python, and
    among those we take the longest, which is almost always the real answer
    rather than a one-line snippet in the explanation. With no fence at all we
    fall back to the trimmed text.
    """
    text = text or ""
    blocks = _FENCE.findall(text)
    if not blocks:
        return text.strip()

    python = [body for tag, body in blocks if tag.lower() in ("python", "py", "")]
    candidates = python or [body for _, body in blocks]
    return max(candidates, key=len).strip()
