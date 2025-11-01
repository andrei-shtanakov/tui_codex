"""SQLAlchemy models describing the application's persistence layer."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import List, Optional

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    """Base class for declarative SQLAlchemy models."""


def utcnow() -> datetime:
    """Return a timezone-aware UTC timestamp."""

    return datetime.now(timezone.utc)


class TimestampMixin:
    """Mixin that adds timestamp columns to inheriting models."""

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )


class Agent(Base, TimestampMixin):
    """Persistent representation of an AutoGen agent configuration."""

    __tablename__ = "agents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(length=255), unique=True, nullable=False)
    system_message: Mapped[str] = mapped_column(Text, nullable=False)
    model: Mapped[str] = mapped_column(String(length=255), nullable=False)
    streaming: Mapped[bool] = mapped_column(Boolean, default=False)
    tools_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    temperature: Mapped[float] = mapped_column(Float, default=1.0)
    max_tokens: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    tools: Mapped[List[Tool]] = relationship(
        "Tool", secondary="agent_tools", back_populates="agents"
    )
    task_history: Mapped[List[TaskHistory]] = relationship(
        "TaskHistory", cascade="all, delete-orphan", back_populates="agent"
    )


class Tool(Base, TimestampMixin):
    """Persistent representation of a tool definition."""

    __tablename__ = "tools"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(length=255), unique=True, nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    implementation: Mapped[str] = mapped_column(Text, nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)

    agents: Mapped[List[Agent]] = relationship(
        "Agent", secondary="agent_tools", back_populates="tools"
    )


class AgentTool(Base):
    """Association table for the many-to-many agent to tool relationship."""

    __tablename__ = "agent_tools"

    agent_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("agents.id", ondelete="CASCADE"), primary_key=True
    )
    tool_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("tools.id", ondelete="CASCADE"), primary_key=True
    )


class TaskHistory(Base, TimestampMixin):
    """Captured execution history for an agent task."""

    __tablename__ = "task_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    agent_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("agents.id", ondelete="CASCADE"), nullable=False
    )
    task: Mapped[str] = mapped_column(Text, nullable=False)
    result: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    tokens_used: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    execution_time: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    status: Mapped[str] = mapped_column(String(length=32), default="success")

    agent: Mapped[Agent] = relationship("Agent", back_populates="task_history")


