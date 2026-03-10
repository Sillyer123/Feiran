from __future__ import annotations

from typing import Any, Iterable, List, Tuple


def iter_text_fields(payload: Any) -> Iterable[Tuple[List[Any], str]]:
    """Yield (path, text) for supported fields.

    path is a list of path segments useful for setting the value back.
    Supported:
      - messages[].content (string)
      - prompt (string)
      - input (string)
    """
    if isinstance(payload, dict):
        # prompt/input
        for key in ("prompt", "input"):
            v = payload.get(key)
            if isinstance(v, str):
                yield ([key], v)

        # messages[].content
        msgs = payload.get("messages")
        if isinstance(msgs, list):
            for i, m in enumerate(msgs):
                if isinstance(m, dict):
                    c = m.get("content")
                    if isinstance(c, str):
                        yield (["messages", i, "content"], c)


def set_at_path(payload: Any, path: List[Any], value: str) -> None:
    cur = payload
    for seg in path[:-1]:
        cur = cur[seg]
    cur[path[-1]] = value
