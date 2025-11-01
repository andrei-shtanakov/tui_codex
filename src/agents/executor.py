"""Task execution utilities for running agent prompts."""

from __future__ import annotations

from dataclasses import dataclass
from time import perf_counter
from typing import Callable, Optional

from ..database.database import (
    get_agent_by_id,
    record_task_history,
)
from ..database.models import TaskHistory
from .manager import AgentManager, AgentNotFoundError

StreamCallback = Callable[[str], None]


@dataclass(slots=True)
class TaskExecutionResult:
    """Aggregated result of a single task execution."""

    agent_id: int
    task: str
    result: str
    status: str
    execution_time: float
    tokens_used: Optional[int]
    history: TaskHistory


class TaskExecutionError(RuntimeError):
    """Raised when a task execution fails unexpectedly."""


class TaskExecutor:
    """Execute tasks against agents and persist the outputs."""

    def __init__(self, manager: AgentManager) -> None:
        self.manager = manager

    def run_task(
        self,
        agent_id: int,
        task: str,
        *,
        on_stream: Optional[StreamCallback] = None,
    ) -> TaskExecutionResult:
        """Execute a task and capture its result."""

        start = perf_counter()
        status = "success"
        tokens_used: Optional[int] = None
        final_text = ""

        try:
            runtime_agent = self.manager.build_runtime_agent(agent_id)
            response = runtime_agent.run(task)
            final_text = self._normalise_response(response)
            if on_stream is not None:
                on_stream(final_text)
        except AgentNotFoundError:
            raise
        except Exception as error:  # pragma: no cover - dependent on provider
            status = "error"
            final_text = str(error)
            if on_stream is not None:
                on_stream(final_text)
            raise TaskExecutionError(str(error)) from error
        finally:
            duration = perf_counter() - start
            history = self._persist_history(
                agent_id,
                task,
                final_text,
                tokens_used,
                duration,
                status,
            )

        return TaskExecutionResult(
            agent_id=agent_id,
            task=task,
            result=final_text,
            status=status,
            execution_time=duration,
            tokens_used=tokens_used,
            history=history,
        )

    def _persist_history(
        self,
        agent_id: int,
        task: str,
        result: str,
        tokens_used: Optional[int],
        execution_time: float,
        status: str,
    ) -> TaskHistory:
        with self.manager.database.session() as session:
            agent = get_agent_by_id(session, agent_id)
            if agent is None:
                raise AgentNotFoundError(f"Agent with id {agent_id} was not found.")
            history = record_task_history(
                session,
                agent=agent,
                task=task,
                result=result,
                tokens_used=tokens_used,
                execution_time=execution_time,
                status=status,
            )
            session.flush()
            return history

    @staticmethod
    def _normalise_response(response: object) -> str:
        if isinstance(response, str):
            return response
        if hasattr(response, "content"):
            content = getattr(response, "content")
            if isinstance(content, str):
                return content
        return str(response)


__all__ = [
    "TaskExecutor",
    "TaskExecutionError",
    "TaskExecutionResult",
    "StreamCallback",
]


