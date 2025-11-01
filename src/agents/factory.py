"""Factory utilities for constructing AutoGen agents from persisted configs."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Optional

from sqlalchemy.orm import Session

from ..database import models


@dataclass(slots=True)
class AgentConfig:
    """In-memory representation of an agent configuration."""

    agent_id: Optional[int]
    name: str
    system_message: str
    model: str
    streaming: bool
    tools_enabled: bool
    temperature: float
    max_tokens: Optional[int]

    @classmethod
    def from_orm(cls, agent: models.Agent) -> "AgentConfig":
        """Build an agent configuration from an ORM instance."""

        return cls(
            agent_id=agent.id,
            name=agent.name,
            system_message=agent.system_message,
            model=agent.model,
            streaming=agent.streaming,
            tools_enabled=agent.tools_enabled,
            temperature=agent.temperature,
            max_tokens=agent.max_tokens,
        )


def build_agent(config: AgentConfig, *, session: Optional[Session] = None) -> Any:
    """Instantiate and return an AutoGen agent for the provided configuration."""

    try:
        from autogen_agentchat.agents import ConversableAgent
    except ImportError as exc:  # pragma: no cover - optional dependency
        raise RuntimeError(
            "The 'autogen-agentchat' package is required to build agents."
        ) from exc

    llm_config: Dict[str, Any] = {
        "model": config.model,
        "temperature": config.temperature,
    }
    if config.max_tokens is not None:
        llm_config["max_tokens"] = config.max_tokens

    agent_kwargs: Dict[str, Any] = {
        "name": config.name,
        "system_message": config.system_message,
        "llm_config": llm_config,
        "stream": config.streaming,
    }

    if session is not None and config.tools_enabled:
        agent_kwargs["tools"] = [tool.name for tool in _load_tools(session)]

    return ConversableAgent(**agent_kwargs)


def _load_tools(session: Session) -> list[models.Tool]:
    """Retrieve enabled tools to attach to the agent instance."""

    from ..database.database import list_tools

    return [tool for tool in list_tools(session) if tool.enabled]


__all__ = ["AgentConfig", "build_agent"]


