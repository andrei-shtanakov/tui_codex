"""Tests for the database helper functions."""

from __future__ import annotations

from pathlib import Path

from src.database.database import (
    Database,
    create_agent,
    list_agents,
    list_task_history_for_agent,
    record_task_history,
)


def test_create_and_list_agents(tmp_path: Path) -> None:
    db_file = tmp_path / "agents.db"
    database = Database(url=f"sqlite:///{db_file}")
    database.create_all()

    with database.session() as session:
        create_agent(
            session,
            name="Test Agent",
            system_message="You are a tester.",
            model="gpt-4o",
            streaming=True,
            tools_enabled=False,
            temperature=0.5,
            max_tokens=1024,
        )

    with database.session() as session:
        agents = list_agents(session)
        assert len(agents) == 1
        assert agents[0].name == "Test Agent"
        assert agents[0].streaming is True


def test_record_task_history(tmp_path: Path) -> None:
    db_file = tmp_path / "agents.db"
    database = Database(url=f"sqlite:///{db_file}")
    database.create_all()

    with database.session() as session:
        agent = create_agent(
            session,
            name="Recorder",
            system_message="Log everything.",
            model="gpt-4o-mini",
            streaming=False,
            tools_enabled=False,
            temperature=1.0,
            max_tokens=None,
        )
        session.flush()
        agent_id = agent.id
        record_task_history(
            session,
            agent=agent,
            task="Say hello",
            result="Hello world",
            tokens_used=10,
            execution_time=0.42,
            status="success",
        )

    with database.session() as session:
        history = list_task_history_for_agent(session, agent_id=agent_id)
        assert len(history) == 1
        entry = history[0]
        assert entry.task == "Say hello"
        assert entry.result == "Hello world"
        assert entry.tokens_used == 10
        assert entry.execution_time == 0.42
        assert entry.status == "success"


