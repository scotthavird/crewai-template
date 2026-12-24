"""Entry-point tests: check what main.py passes to crewAI, without calling an LLM."""
from __future__ import annotations

import sys
from unittest.mock import patch

from crewai import Crew


def test_train_passes_iterations_and_json_filename(monkeypatch):
    from crewai_template import main

    monkeypatch.setenv("MODEL", "openai/gpt-6-luna")
    monkeypatch.setenv("OPENAI_API_KEY", "dummy")
    # `crewai train -n 5 -f trained.json` runs `uv run train 5 trained.json`.
    monkeypatch.setattr(sys, "argv", ["train", "5", "trained.json"])

    with patch.object(Crew, "train") as train:
        main.train()

    train.assert_called_once()
    assert train.call_args.kwargs["n_iterations"] == 5
    assert train.call_args.kwargs["filename"] == "trained.json"
