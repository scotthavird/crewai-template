"""Lightweight `@tool` decorator examples.

Two custom-tool patterns ship with this template:

1. **`@tool` decorator** (this file) — tiny, function-style. Pick this when
   the tool is a one-liner with no shared state.
2. **`BaseTool` subclass** — see `web_scraper.py` and `data_analyzer.py`.
   Pick this when you want a Pydantic `args_schema`, instance state, or
   reusable helper methods.

The plain `_word_count` callable is kept separate so unit tests can call it
directly without the decorator wrapper in the way.
"""
from crewai.tools import tool


def _word_count(text: str) -> int:
    return len(text.split())


@tool("Word Count")
def word_count(text: str) -> int:
    """Count whitespace-separated words in `text`."""
    return _word_count(text)
