"""Smoke test — verifies the crew assembles. Hits a real LLM only with RUN_INTEGRATION=1."""
from __future__ import annotations

import os

import pytest


FALLBACK = "gpt-6-luna"
GEMINI = "gemini-3.5-flash-lite"
SONNET = "claude-sonnet-5"
OPUS = "claude-opus-5"


@pytest.mark.parametrize(
    ("keys", "models"),
    [
        pytest.param(["OPENAI_API_KEY"], [FALLBACK, FALLBACK, FALLBACK], id="openai"),
        pytest.param(["OPENAI_API_KEY", "GEMINI_API_KEY"], [GEMINI, FALLBACK, FALLBACK], id="gemini"),
        pytest.param(["OPENAI_API_KEY", "ANTHROPIC_API_KEY"], [FALLBACK, SONNET, OPUS], id="anthropic"),
        pytest.param(
            ["OPENAI_API_KEY", "GEMINI_API_KEY", "ANTHROPIC_API_KEY"], [GEMINI, SONNET, OPUS], id="all"
        ),
    ],
)
def test_crew_assembles(monkeypatch, keys, models):
    """Build the crew without kicking off, once per provider path, with dummy keys."""
    from crewai_template.crew import CrewaiTemplate

    monkeypatch.setenv("MODEL", f"openai/{FALLBACK}")
    for key in keys:
        monkeypatch.setenv(key, "dummy")

    crew = CrewaiTemplate().crew()

    assert [agent.llm.model for agent in crew.agents] == models
    # The Claude and Gemini models in crew.py reject or ignore sampling parameters.
    assert all(agent.llm.temperature is None for agent in crew.agents)
    assert len(crew.tasks) == 3, f"expected 3 tasks, got {len(crew.tasks)}"
    assert crew.memory is True


@pytest.mark.parametrize(
    ("inputs", "expected"),
    [
        pytest.param({"topic": "EVs", "focus_areas": "battery pricing"}, "battery pricing", id="given"),
        pytest.param({"topic": "EVs"}, "the most important aspects of the topic", id="default"),
    ],
)
def test_focus_areas_reach_the_prompts(monkeypatch, inputs, expected):
    from crewai_template.crew import CrewaiTemplate

    monkeypatch.setenv("MODEL", f"openai/{FALLBACK}")
    monkeypatch.setenv("OPENAI_API_KEY", "dummy")
    crew = CrewaiTemplate().crew()

    # What kickoff does before the first LLM call.
    for callback in crew.before_kickoff_callbacks:
        inputs = callback(inputs)
    crew._interpolate_inputs(inputs)

    assert f"Focus on: {expected}." in crew.tasks[0].description
    assert f"Prioritise findings about: {expected}." in crew.tasks[1].description


def test_agent_keeps_mcp_server_config(monkeypatch):
    """The commented MCP example in crew.py builds. No server starts until the agent runs."""
    from crewai import Agent
    from crewai.mcp import MCPServerStdio

    monkeypatch.setenv("OPENAI_API_KEY", "dummy")
    server = MCPServerStdio(command="uvx", args=["--with", "mcp<2", "pubmedmcp@0.1.3"])

    agent = Agent(role="r", goal="g", backstory="b", llm=f"openai/{FALLBACK}", mcps=[server])

    assert agent.mcps == [server]


@pytest.mark.integration
@pytest.mark.skipif(
    os.getenv("RUN_INTEGRATION") != "1" or not os.getenv("OPENAI_API_KEY"),
    reason="set RUN_INTEGRATION=1 and OPENAI_API_KEY to run this test",
)
def test_crew_kickoff_produces_report():
    from crewai_template.crew import CrewaiTemplate

    result = CrewaiTemplate().crew().kickoff(inputs={"topic": "OpenCV"})
    assert result is not None
    assert hasattr(result, "raw")
    assert len(result.raw) > 200
