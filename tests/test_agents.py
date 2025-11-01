"""Tests for the agent manager domain logic."""

from __future__ import annotations

from pathlib import Path

import pytest

from src.agents.manager import AgentManager, AgentNotFoundError
from src.database.database import Database
from src.utils.validators import ValidationError


def _make_manager(tmp_path: Path) -> AgentManager:
    database = Database(url=f"sqlite:///{tmp_path/'agents.db'}")
    database.create_all()
    return AgentManager(database=database, available_models=("gpt-4o", "gpt-4o-mini"))


def test_create_agent(tmp_path: Path) -> None:
    manager = _make_manager(tmp_path)
    config = manager.create_agent(
        name="Alpha",
        system_message="Be helpful",
        model="gpt-4o",
        streaming=True,
        tools_enabled=False,
        temperature=0.7,
        max_tokens=2048,
    )

    assert config.agent_id is not None
    assert config.name == "Alpha"

    configs = manager.list_agent_configs()
    assert len(configs) == 1
    assert configs[0].name == "Alpha"


def test_create_agent_duplicate_name(tmp_path: Path) -> None:
    manager = _make_manager(tmp_path)
    manager.create_agent(
        name="Alpha",
        system_message="Be helpful",
        model="gpt-4o",
        streaming=False,
        tools_enabled=False,
        temperature=0.5,
        max_tokens=None,
    )

    with pytest.raises(ValidationError):
        manager.create_agent(
            name="Alpha",
            system_message="Duplicate",
            model="gpt-4o",
            streaming=False,
            tools_enabled=False,
            temperature=0.5,
            max_tokens=None,
        )


def test_update_agent(tmp_path: Path) -> None:
    manager = _make_manager(tmp_path)
    config = manager.create_agent(
        name="Alpha",
        system_message="Be helpful",
        model="gpt-4o",
        streaming=False,
        tools_enabled=False,
        temperature=0.5,
        max_tokens=None,
    )

    updated = manager.update_agent(
        config.agent_id or 0,
        name="Beta",
        system_message="Be concise",
        model="gpt-4o-mini",
        streaming=True,
        tools_enabled=True,
        temperature=1.2,
        max_tokens=1024,
    )

    assert updated.name == "Beta"
    assert updated.streaming is True
    assert updated.tools_enabled is True


def test_duplicate_agent(tmp_path: Path) -> None:
    manager = _make_manager(tmp_path)
    config = manager.create_agent(
        name="Alpha",
        system_message="Be helpful",
        model="gpt-4o",
        streaming=False,
        tools_enabled=True,
        temperature=0.5,
        max_tokens=None,
    )

    duplicate = manager.duplicate_agent(config.agent_id or 0, new_name="Alpha Copy")
    assert duplicate.name == "Alpha Copy"
    assert duplicate.tools_enabled is True

    configs = manager.list_agent_configs()
    assert len(configs) == 2


def test_delete_agent(tmp_path: Path) -> None:
    manager = _make_manager(tmp_path)
    config = manager.create_agent(
        name="Alpha",
        system_message="Be helpful",
        model="gpt-4o",
        streaming=False,
        tools_enabled=False,
        temperature=0.5,
        max_tokens=None,
    )

    manager.delete_agent(config.agent_id or 0)
    assert manager.list_agent_configs() == []

    with pytest.raises(AgentNotFoundError):
        manager.delete_agent(config.agent_id or 0)


