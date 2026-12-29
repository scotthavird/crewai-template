"""The crew. Three agents collaborate to research, analyse, and report on a topic.

Showcased patterns (top-to-bottom):
- @CrewBase + YAML config
- @before_kickoff input transformation
- Per-agent LLM right-sizing (Gemini Flash-Lite / Sonnet 5 / Opus 5)
- BaseTool subclass (WebScraperTool, DataAnalyzerTool) and @tool decorator (word_count)
- SerperDevTool web search wired into the researcher
- async_execution=True on the research task (intra-crew parallelism)
- output_pydantic structured output on the analysis task
- Function guardrail with retries on the report task
- Crew-level memory + knowledge_sources with explicit embedder
- Commented MCP block at the bottom
"""
# crewai's @CrewBase rewrites `agents_config` / `tasks_config` from str → dict
# at runtime, and Agent(config=…) accepts the loaded dict. Pyright's stubs
# don't model that rewrite, so we suppress the resulting false positives.
# pyright: reportCallIssue=none
# pyright: reportArgumentType=none
# pyright: reportAttributeAccessIssue=none
from __future__ import annotations

import os
from datetime import datetime

from crewai import LLM, Agent, Crew, Process, Task
from crewai.knowledge.source.text_file_knowledge_source import TextFileKnowledgeSource
from crewai.project import CrewBase, after_kickoff, agent, before_kickoff, crew, task
from crewai_tools import SerperDevTool

from crewai_template.schemas import AnalysisReport, ensure_markdown_report
from crewai_template.tools import (
    DataAnalyzerTool,
    WebScraperTool,
    word_count,
)


@CrewBase
class CrewaiTemplate:
    """Research → Analysis → Report crew."""

    agents_config = "config/agents.yaml"
    tasks_config = "config/tasks.yaml"

    # ── lifecycle ───────────────────────────────────────────────────────
    @before_kickoff
    def _prep(self, inputs: dict) -> dict:
        inputs.setdefault("current_year", str(datetime.now().year))
        inputs.setdefault("focus_areas", "the most important aspects of the topic")
        return inputs

    @after_kickoff
    def _summarise(self, output):
        print(f"\n— crew finished — wrote {len(getattr(output, 'raw', '') or '')} chars to report.md\n")
        return output

    # ── agents ──────────────────────────────────────────────────────────
    # Each agent is right-sized to its workload. If the relevant API key
    # isn't set, the agent falls back to the env-default `MODEL` so the
    # template still runs with only `OPENAI_API_KEY`.
    #
    # No `temperature` here: Claude Opus 5 and Sonnet 5 reject it with a 400,
    # and Gemini 3.5 has dropped sampling parameters.

    @agent
    def researcher(self) -> Agent:
        # Cheap + fast: the researcher does many tool calls. Tool-calling
        # latency dominates token cost here, so a lightweight model wins.
        researcher_llm = (
            LLM(model="gemini/gemini-3.5-flash-lite")
            if os.getenv("GEMINI_API_KEY")
            else None  # falls back to env MODEL (default openai/gpt-6-luna)
        )
        return Agent(
            config=self.agents_config["researcher"],  # type: ignore[index]
            tools=[SerperDevTool(), WebScraperTool(), word_count],
            llm=researcher_llm,
            verbose=True,
        )

    @agent
    def analyst(self) -> Agent:
        # Quality + structured output: the analyst converts messy notes into
        # a Pydantic AnalysisReport. Sonnet 5 thinks adaptively by default and
        # crewAI uses its native structured outputs.
        analyst_llm = (
            LLM(model="anthropic/claude-sonnet-5")
            if os.getenv("ANTHROPIC_API_KEY")
            else None  # falls back to env MODEL
        )
        return Agent(
            config=self.agents_config["analyst"],  # type: ignore[index]
            tools=[DataAnalyzerTool()],
            llm=analyst_llm,
            verbose=True,
        )

    @agent
    def editor(self) -> Agent:
        # Long-form writing + 1M context: the editor consumes the full
        # research dump + analyst report. Opus 5's 1M context handles
        # this without truncation. `reasoning=True` adds a planning pass.
        editor_llm = (
            LLM(model="anthropic/claude-opus-5")
            if os.getenv("ANTHROPIC_API_KEY")
            else None  # falls back to env MODEL
        )
        return Agent(
            config=self.agents_config["editor"],  # type: ignore[index]
            llm=editor_llm,
            reasoning=True,
            verbose=True,
        )

    # ── tasks ───────────────────────────────────────────────────────────
    @task
    def research_task(self) -> Task:
        return Task(
            config=self.tasks_config["research_task"],  # type: ignore[index]
            async_execution=True,
        )

    @task
    def analysis_task(self) -> Task:
        return Task(
            config=self.tasks_config["analysis_task"],  # type: ignore[index]
            context=[self.research_task()],
            output_pydantic=AnalysisReport,
        )

    @task
    def report_task(self) -> Task:
        return Task(
            config=self.tasks_config["report_task"],  # type: ignore[index]
            context=[self.analysis_task()],
            guardrail=ensure_markdown_report,
            guardrail_max_retries=2,  # type: ignore[call-arg] — accepted by crewai 1.14 runtime; type stubs lag
            output_file="report.md",
            markdown=True,
        )

    # ── crew ────────────────────────────────────────────────────────────
    @crew
    def crew(self) -> Crew:
        return Crew(
            agents=self.agents,  # pyright: ignore[reportAttributeAccessIssue] — populated by @CrewBase
            tasks=self.tasks,    # pyright: ignore[reportAttributeAccessIssue] — populated by @CrewBase
            process=Process.sequential,
            # process=Process.hierarchical,  # requires manager_llm; costs +1 LLM call per delegation
            memory=True,
            embedder={
                "provider": "openai",
                "config": {"model": "text-embedding-3-small"},
            },
            knowledge_sources=[
                TextFileKnowledgeSource(file_paths=["company_brief.txt"]),
            ],
            verbose=True,
        )


# ── MCP integration (uncomment to enable) ────────────────────────────────
# Give an agent the tools of any MCP server through its `mcps` field. crewAI
# manages the connection, so there is no adapter to open or close.
#
# from crewai.mcp import MCPServerStdio
#
# In `researcher` above, add to Agent(...):
#
#     mcps=[MCPServerStdio(command="uvx", args=["--with", "mcp<2", "pubmedmcp@0.1.3"])],
#
# (This server needs `mcp<2`: it crashes on startup with mcp 2.x.)
# The server doesn't inherit your API keys; pass the ones it needs with `env={...}`.
# Remote servers use MCPServerHTTP or MCPServerSSE from the same module.
# See https://docs.crewai.com/mcp/overview
