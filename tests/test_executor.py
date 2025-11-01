"""Tests for the task executor."""

from __future__ import annotations

from pathlib import Path
from typing import List

import pytest

from src.agents.executor import TaskExecutor
from src.agents.manager import AgentManager
from src.database.database import Database, list_task_history_for_agent


class _StubAgent:
    def __init__(self, response: str) -> None:
        self._response = response

    def run(self, task: str) -> str:  # pragma: no cover - simple stub
        return f"{self._response}: {task}"


def _make_manager(tmp_path: Path) -> AgentManager:
    database = Database(url=f"sqlite:///{tmp_path/'agents.db'}")
    database.create_all()
    return AgentManager(database=database, available_models=("gpt-4o",))


def test_executor_records_history(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    manager = _make_manager(tmp_path)
    config = manager.create_agent(
        name="Runner",
        system_message="Respond",
        model="gpt-4o",
        streaming=False,
        tools_enabled=False,
        temperature=0.5,
        max_tokens=None,
    )

    streams: List[str] = []

    def _on_stream(chunk: str) -> None:
        streams.append(chunk)

    monkeypatch.setattr(
        AgentManager,
        "build_runtime_agent",
        lambda self, _agent_id: _StubAgent("OK"),
    )

    executor = TaskExecutor(manager)
    result = executor.run_task(config.agent_id or 0, "Hello", on_stream=_on_stream)

    assert "Hello" in result.result
    assert streams == [result.result]

    with manager.database.session() as session:
        history = list_task_history_for_agent(session, config.agent_id or 0)
        assert len(history) == 1
        assert history[0].status == "success"


