"""Sibling Flow example: when you outgrow a single Crew.

Flows give you deterministic, event-driven topology with structured state.
Crews live *inside* flow steps when you need autonomous multi-agent behavior
on a chunk of work.

Official guidance: "For any production-ready application, start with a Flow
to define the overall structure, state, and logic. Use a Crew within a Flow
step when a specific complex task requires autonomous agents."
— https://docs.crewai.com/concepts/flows

Run inside Docker:
    docker compose run --rm crew python examples/flow/article_flow.py

It prints the command that lists the run's saved states when it finishes.
"""
from __future__ import annotations

from pathlib import Path

from pydantic import BaseModel
from crewai.flow.flow import Flow, listen, router, start
from crewai.flow.persistence import SQLiteFlowPersistence, persist

from crewai_template.crew import CrewaiTemplate

# crewAI's default database lives in the container's home directory, which
# `docker compose run --rm` throws away. `db/` is on the mounted project folder.
STATE_DB = Path("db/flow_states.db")
STATE_DB.parent.mkdir(exist_ok=True)


class ArticleState(BaseModel):
    topic: str = "Edge AI"
    research: str = ""
    decision: str = ""


# After each method below finishes, @persist saves a snapshot of the whole state
# (topic, research, decision) under the run's id, which crewAI adds to the state.
@persist(SQLiteFlowPersistence(str(STATE_DB)))
class ArticleFlow(Flow[ArticleState]):
    """Run the crew, gate on output length, branch to publish or expand."""

    @start()
    def run_research(self) -> None:
        print(f"→ researching: {self.state.topic}")
        result = CrewaiTemplate().crew().kickoff(inputs={"topic": self.state.topic})
        self.state.research = getattr(result, "raw", "") or str(result)

    @router(run_research)
    def gate(self) -> str:
        return "publish" if len(self.state.research) > 1000 else "expand"

    # A handler can't share its label's name: crewAI rejects that as a loop.
    @listen("publish")
    def publish_article(self) -> None:
        self.state.decision = "PUBLISHED"
        print(f"✓ {self.state.decision} — see report.md ({len(self.state.research)} chars)")

    @listen("expand")
    def request_expansion(self) -> None:
        self.state.decision = "NEEDS MORE RESEARCH"
        print(f"⚠ {self.state.decision} — only {len(self.state.research)} chars from research")


def kickoff() -> ArticleFlow:
    flow = ArticleFlow()
    flow.kickoff()
    print(f"Saved states: crewai flow states {flow.flow_id} --db {STATE_DB}")
    return flow


def plot() -> None:
    """`crewai flow plot` calls this — renders the flow as an HTML graph."""
    ArticleFlow().plot()


if __name__ == "__main__":
    kickoff()
