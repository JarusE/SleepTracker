from __future__ import annotations
import re


def strip_ai_markdown(text: str) -> str:
    if not text or not isinstance(text, str):
        return text if text is not None else ""
    s = text.strip()
    s = re.sub("```[\\s\\S]*?```", " ", s)
    s = re.sub("`([^`]+)`", "\\1", s)
    s = re.sub("(?m)^#{1,6}\\s*", "", s)
    for _ in range(4):
        prev = s
        s = re.sub("\\*\\*([^*]+)\\*\\*", "\\1", s)
        s = re.sub("\\*([^*]+)\\*", "\\1", s)
        if s == prev:
            break
    s = re.sub("~~([^~]+)~~", "\\1", s)
    s = re.sub("[ \\t]+", " ", s)
    s = re.sub("\\n{3,}", "\n\n", s)
    return s.strip()


def first_summary_sentence(text: str, max_len: int = 240) -> str:
    s = strip_ai_markdown(text).strip()
    if not s:
        return ""
    parts = re.split("(?<=[.!?…])\\s+", s, maxsplit=1)
    first = parts[0].strip() if parts else s
    if len(first) > max_len:
        return first[: max_len - 1].rstrip() + "…"
    return first
