"""Flow example tests: run it with a stubbed crew and read back the state it saved."""
from __future__ import annotations

import importlib
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
from crewai.flow.persistence import SQLiteFlowPersistence

from crewai_template.crew import CrewaiTemplate

FLOW_DIR = Path(__file__).parents[1] / "examples" / "flow"


@pytest.mark.parametrize(
    ("research", "handler", "decision"),
    [
        pytest.param("x" * 1001, "publish_article", "PUBLISHED", id="publish"),
        pytest.param("too short", "request_expansion", "NEEDS MORE RESEARCH", id="expand"),
    ],
)
def test_flow_saves_its_state(monkeypatch, tmp_path, research, handler, decision):
    # The example saves to db/ in the working directory: use a temporary one.
    # Importing opens the database, so each test needs a fresh import.
    monkeypatch.chdir(tmp_path)
    monkeypatch.syspath_prepend(str(FLOW_DIR))
    monkeypatch.delitem(sys.modules, "article_flow", raising=False)
    stub = SimpleNamespace(kickoff=lambda inputs: SimpleNamespace(raw=research))
    monkeypatch.setattr(CrewaiTemplate, "crew", lambda self: stub)

    flow = importlib.import_module("article_flow").kickoff()

    # A new instance on the same file reads what is on disk, not the flow's memory.
    saved = SQLiteFlowPersistence(str(tmp_path / "db" / "flow_states.db"))
    state = saved.load_state(flow.flow_id)
    assert state == flow.state.model_dump()
    assert state["research"] == research
    assert state["decision"] == decision

    history = saved.list_state_history(flow.flow_id)
    assert [record.method_name for record in history] == ["run_research", "gate", handler]
