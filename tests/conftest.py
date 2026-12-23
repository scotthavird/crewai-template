"""Isolate tests from the developer's shell and `.env`."""
from __future__ import annotations

import os

import pytest

# Import crewai before any test runs: importing it loads `.env`, which would
# otherwise put real keys back after the fixture below has cleared them.
import crewai  # noqa: F401
import crewai_tools  # noqa: F401

_MODEL_VARS = {"MODEL", "MODEL_NAME", "OPENAI_MODEL_NAME"}
_PROVIDER_PREFIXES = ("OPENAI_", "ANTHROPIC_", "GEMINI_", "GOOGLE_", "SERPER_")


@pytest.fixture(autouse=True)
def clean_env(request, monkeypatch, tmp_path):
    """Clear provider settings; a test sets the ones it needs. Integration tests keep the real ones."""
    if request.node.get_closest_marker("integration"):
        return
    for name in list(os.environ):
        if name in _MODEL_VARS or name.startswith(_PROVIDER_PREFIXES):
            monkeypatch.delenv(name)
    monkeypatch.setenv("CREWAI_STORAGE_DIR", str(tmp_path))
