"""Agent manager responsible for CRUD and duplication operations."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, List, Optional

from sqlalchemy.orm import Session

from ..database.database import (
    Database,
    create_agent,
    delete_agent,
    get_agent_by_id,
    get_agent_by_name,
    get_default_database,
    list_agents,
)
from ..database.models import Agent
from ..utils.validators import ValidationError, validate_agent_config
from .factory import AgentConfig, build_agent


class AgentNotFoundError(RuntimeError):
    """Raised when an agent cannot be located in the database."""


@dataclass(slots=True)
class AgentManager:
    """High-level API for managing agent configurations."""

    database: Database
    available_models: Optional[Iterable[str]] = None

    def __init__(
        self,
        database: Optional[Database] = None,
        *,
        available_models: Optional[Iterable[str]] = None,
    ) -> None:
        self.database = database or get_default_database()
        self.available_models = tuple(available_models) if available_models else None

    # Retrieval -----------------------------------------------------------------

    def list_agent_configs(self) -> List[AgentConfig]:
        """Return all agent configurations as dataclasses."""

        with self.database.session() as session:
            agents = list_agents(session)
            return [AgentConfig.from_orm(agent) for agent in agents]

    def get_agent_config(self, agent_id: int) -> AgentConfig:
        """Return a single agent configuration by id."""

        with self.database.session() as session:
            agent = self._get_agent_or_raise(session, agent_id)
            return AgentConfig.from_orm(agent)

    # Mutation -------------------------------------------------------------------

    def create_agent(
        self,
        *,
        name: str,
        system_message: str,
        model: str,
        streaming: bool,
        tools_enabled: bool,
        temperature: float,
        max_tokens: Optional[int],
    ) -> AgentConfig:
        """Validate, persist, and return a new agent configuration."""

        payload = validate_agent_config(
            name=name,
            system_message=system_message,
            model=model,
            streaming=streaming,
            tools_enabled=tools_enabled,
            temperature=temperature,
            max_tokens=max_tokens,
            available_models=self.available_models,
        )

        with self.database.session() as session:
            if get_agent_by_name(session, payload["name"]):
                raise ValidationError("An agent with that name already exists.")
            agent = create_agent(session, **payload)
            session.flush()
            return AgentConfig.from_orm(agent)

    def update_agent(
        self,
        agent_id: int,
        *,
        name: str,
        system_message: str,
        model: str,
        streaming: bool,
        tools_enabled: bool,
        temperature: float,
        max_tokens: Optional[int],
    ) -> AgentConfig:
        """Validate, persist, and return an updated agent configuration."""

        payload = validate_agent_config(
            name=name,
            system_message=system_message,
            model=model,
            streaming=streaming,
            tools_enabled=tools_enabled,
            temperature=temperature,
            max_tokens=max_tokens,
            available_models=self.available_models,
        )

        with self.database.session() as session:
            agent = self._get_agent_or_raise(session, agent_id)
            if agent.name != payload["name"]:
                self._ensure_name_available(session, payload["name"])
            for field, value in payload.items():
                setattr(agent, field, value)
            session.flush()
            return AgentConfig.from_orm(agent)

    def delete_agent(self, agent_id: int) -> None:
        """Remove an agent and detach associated resources."""

        with self.database.session() as session:
            agent = self._get_agent_or_raise(session, agent_id)
            delete_agent(session, agent)

    def duplicate_agent(self, agent_id: int, *, new_name: str) -> AgentConfig:
        """Clone an agent configuration under a new name."""

        normalized_name = self._validate_duplicate_name(new_name)
        with self.database.session() as session:
            agent = self._get_agent_or_raise(session, agent_id)
            self._ensure_name_available(session, normalized_name)
            duplicate = create_agent(
                session,
                name=normalized_name,
                system_message=agent.system_message,
                model=agent.model,
                streaming=agent.streaming,
                tools_enabled=agent.tools_enabled,
                temperature=agent.temperature,
                max_tokens=agent.max_tokens,
            )
            for tool in agent.tools:
                duplicate.tools.append(tool)
            session.flush()
            return AgentConfig.from_orm(duplicate)

    # Agent instantiation --------------------------------------------------------

    def build_runtime_agent(self, agent_id: int) -> object:
        """Construct a runtime AutoGen agent for the specified configuration."""

        with self.database.session() as session:
            agent = self._get_agent_or_raise(session, agent_id)
            config = AgentConfig.from_orm(agent)
            return build_agent(config, session=session)

    # Internal helpers -----------------------------------------------------------

    def _get_agent_or_raise(self, session: Session, agent_id: int) -> Agent:
        agent = get_agent_by_id(session, agent_id)
        if agent is None:
            raise AgentNotFoundError(f"Agent with id {agent_id} was not found.")
        return agent

    def _ensure_name_available(self, session: Session, name: str) -> None:
        if get_agent_by_name(session, name) is not None:
            raise ValidationError("An agent with that name already exists.")

    def _validate_duplicate_name(self, new_name: str) -> str:
        normalized = new_name.strip()
        if not normalized:
            raise ValidationError("Duplicate agent name must not be empty.")
        return normalized


__all__ = ["AgentManager", "AgentNotFoundError"]


