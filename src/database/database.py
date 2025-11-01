"""Database session management and helper queries."""

from __future__ import annotations

import os
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator, Optional, Sequence

from sqlalchemy import Engine, create_engine, select
from sqlalchemy.engine.url import URL, make_url
from sqlalchemy.orm import Session, sessionmaker

from .models import Agent, AgentTool, Base, TaskHistory, Tool

DEFAULT_SQLITE_URL = "sqlite:///data/agents.db"


class Database:
    """Utility wrapper around SQLAlchemy engine and sessions."""

    def __init__(self, url: Optional[str] = None, *, echo: bool = False) -> None:
        self.url: URL = make_url(url or os.getenv("DATABASE_URL", DEFAULT_SQLITE_URL))
        self._ensure_sqlite_path(self.url)
        self.engine: Engine = create_engine(
            self.url,
            echo=echo,
            future=True,
            connect_args={"check_same_thread": False}
            if self.url.get_backend_name() == "sqlite"
            else {},
        )
        self._session_factory = sessionmaker(
            bind=self.engine,
            autoflush=False,
            expire_on_commit=False,
            future=True,
        )

    def create_all(self) -> None:
        """Create all database tables."""

        Base.metadata.create_all(self.engine)

    def drop_all(self) -> None:
        """Drop all database tables."""

        Base.metadata.drop_all(self.engine)

    @contextmanager
    def session(self) -> Iterator[Session]:
        """Provide a transactional session scope."""

        session = self._session_factory()
        try:
            yield session
            session.commit()
        except Exception:  # pragma: no cover - defensive rollback
            session.rollback()
            raise
        finally:
            session.close()

    @staticmethod
    def _ensure_sqlite_path(url: URL) -> None:
        """Ensure that the SQLite database path exists before connecting."""

        if url.get_backend_name() != "sqlite":
            return
        database = url.database
        if not database or database == ":memory:":
            return
        path = Path(database).expanduser()
        if not path.parent.exists():
            path.parent.mkdir(parents=True, exist_ok=True)


_default_database: Optional[Database] = None


def get_default_database() -> Database:
    """Lazily initialise a module-level database instance."""

    global _default_database
    if _default_database is None:
        _default_database = Database()
        _default_database.create_all()
    return _default_database


@contextmanager
def get_session() -> Iterator[Session]:
    """Context manager providing a committed session from the default DB."""

    database = get_default_database()
    with database.session() as session:
        yield session


# Helper queries -----------------------------------------------------------------


def list_agents(session: Session) -> Sequence[Agent]:
    """Return all persisted agents ordered by name."""

    query = select(Agent).order_by(Agent.name.asc())
    return session.execute(query).scalars().all()


def get_agent_by_id(session: Session, agent_id: int) -> Optional[Agent]:
    """Fetch an agent by its primary key."""

    return session.get(Agent, agent_id)


def get_agent_by_name(session: Session, name: str) -> Optional[Agent]:
    """Fetch an agent by its unique name."""

    query = select(Agent).where(Agent.name == name)
    return session.execute(query).scalar_one_or_none()


def create_agent(
    session: Session,
    *,
    name: str,
    system_message: str,
    model: str,
    streaming: bool = False,
    tools_enabled: bool = False,
    temperature: float = 1.0,
    max_tokens: Optional[int] = None,
) -> Agent:
    """Create and persist a new agent."""

    agent = Agent(
        name=name,
        system_message=system_message,
        model=model,
        streaming=streaming,
        tools_enabled=tools_enabled,
        temperature=temperature,
        max_tokens=max_tokens,
    )
    session.add(agent)
    return agent


def delete_agent(session: Session, agent: Agent) -> None:
    """Delete an agent and its related associations."""

    session.delete(agent)


def list_tools(session: Session) -> Sequence[Tool]:
    """Return all tools ordered by name."""

    query = select(Tool).order_by(Tool.name.asc())
    return session.execute(query).scalars().all()


def get_tool_by_name(session: Session, name: str) -> Optional[Tool]:
    """Fetch a tool by its unique name."""

    query = select(Tool).where(Tool.name == name)
    return session.execute(query).scalar_one_or_none()


def create_tool(
    session: Session,
    *,
    name: str,
    description: Optional[str],
    implementation: str,
    enabled: bool = True,
) -> Tool:
    """Create and persist a new tool."""

    tool = Tool(
        name=name,
        description=description,
        implementation=implementation,
        enabled=enabled,
    )
    session.add(tool)
    return tool


def link_tool_to_agent(session: Session, agent: Agent, tool: Tool) -> None:
    """Associate a tool with an agent if not already linked."""

    if tool in agent.tools:
        return
    agent.tools.append(tool)


def unlink_tool_from_agent(session: Session, agent: Agent, tool: Tool) -> None:
    """Remove a tool association from an agent if present."""

    if tool in agent.tools:
        agent.tools.remove(tool)


def record_task_history(
    session: Session,
    *,
    agent: Agent,
    task: str,
    result: Optional[str],
    tokens_used: Optional[int],
    execution_time: Optional[float],
    status: str,
) -> TaskHistory:
    """Persist a task history entry for an agent."""

    history = TaskHistory(
        agent=agent,
        task=task,
        result=result,
        tokens_used=tokens_used,
        execution_time=execution_time,
        status=status,
    )
    session.add(history)
    return history


def list_task_history_for_agent(
    session: Session, agent_id: int, *, limit: Optional[int] = None
) -> Sequence[TaskHistory]:
    """Return task history entries for a specific agent ordered by recency."""

    query = select(TaskHistory).where(TaskHistory.agent_id == agent_id)
    query = query.order_by(TaskHistory.created_at.desc())
    if limit is not None:
        query = query.limit(limit)
    return session.execute(query).scalars().all()


def is_tool_linked(session: Session, *, agent_id: int, tool_id: int) -> bool:
    """Determine whether a tool is already linked to an agent."""

    query = select(AgentTool).where(
        AgentTool.agent_id == agent_id, AgentTool.tool_id == tool_id
    )
    return session.execute(query).first() is not None


__all__ = [
    "Database",
    "get_session",
    "get_default_database",
    "list_agents",
    "get_agent_by_id",
    "get_agent_by_name",
    "create_agent",
    "delete_agent",
    "list_tools",
    "get_tool_by_name",
    "create_tool",
    "link_tool_to_agent",
    "unlink_tool_from_agent",
    "record_task_history",
    "list_task_history_for_agent",
    "is_tool_linked",
]


