"""The console listener must be registered on crewAI's event bus."""
from __future__ import annotations

from crewai import Task
from crewai.events import TaskStartedEvent, crewai_event_bus

from crewai_template import observability  # noqa: F401 — importing registers the listener


def test_listener_prints_task_start(capsys):
    task = Task(description="Research OpenCV", expected_output="Notes")
    future = crewai_event_bus.emit(None, TaskStartedEvent(context=None, task=task))
    if future is not None:
        future.result(timeout=10)

    assert "▶  Research OpenCV" in capsys.readouterr().out
