"""Main Textual screen orchestrating the four-column layout."""

from __future__ import annotations

from typing import Iterable, Optional

from textual.app import ComposeResult
from textual.containers import Horizontal
from textual.screen import Screen

from ...agents.executor import TaskExecutionError, TaskExecutor
from ...agents.manager import AgentManager, AgentNotFoundError
from ...utils.validators import ValidationError
from ..widgets import AgentConfigForm, AgentList, TaskPanel, ToolsPanel


class MainScreen(Screen):
    """Primary screen presenting the agent management workflow."""

    BINDINGS = [
        ("q", "quit", "Quit"),
        ("n", "new_agent", "New Agent"),
    ]

    DEFAULT_MODELS = (
        "gpt-4o",
        "gpt-4o-mini",
        "claude-sonnet-4-5",
        "claude-opus-4",
    )

    DEFAULT_TOOLS = (
        "get_weather",
        "calculate",
        "web_search",
        "file_read",
        "file_write",
        "execute_code",
    )

    def __init__(
        self,
        *,
        manager: Optional[AgentManager] = None,
        available_models: Optional[Iterable[str]] = None,
    ) -> None:
        super().__init__()
        self.manager = manager or AgentManager()
        self.available_models = tuple(available_models or self.DEFAULT_MODELS)
        self.agent_list = AgentList(self.manager, id="agents-panel")
        self.agent_config = AgentConfigForm(
            self.manager,
            available_models=self.available_models,
            id="config-panel",
        )
        self.task_panel = TaskPanel(id="task-panel")
        self.tools_panel = ToolsPanel(self.DEFAULT_TOOLS, id="tools-panel")
        self.executor = TaskExecutor(self.manager)

    def compose(self) -> ComposeResult:
        with Horizontal(id="main-layout"):
            yield self.agent_list
            yield self.agent_config
            yield self.task_panel
            yield self.tools_panel

    def on_mount(self) -> None:
        self.agent_config.prepare_new_agent()

    # Command handlers -----------------------------------------------------------

    def action_new_agent(self) -> None:
        self.agent_list.selected_agent_id = None
        self.agent_config.prepare_new_agent()
        self.task_panel.set_agent(None)

    # Message handlers -----------------------------------------------------------

    def on_agent_list_agent_selected(
        self, message: AgentList.AgentSelected
    ) -> None:
        self._load_agent(message.agent_id)
        message.stop()

    def on_agent_list_add_requested(self, message: AgentList.AddRequested) -> None:
        self.action_new_agent()
        message.stop()

    def on_agent_list_delete_requested(
        self, message: AgentList.DeleteRequested
    ) -> None:
        try:
            self.manager.delete_agent(message.agent_id)
        except AgentNotFoundError:
            pass
        else:
            self.agent_list.refresh_agents(preserve_selection=False)
            self.agent_config.prepare_new_agent()
            self.task_panel.set_agent(None)
            self.task_panel.show_message("Agent deleted", success=True)
        message.stop()

    def on_agent_config_form_agent_saved(
        self, message: AgentConfigForm.AgentSaved
    ) -> None:
        self.agent_list.refresh_agents(preserve_selection=False)
        if message.config.agent_id is not None:
            self.agent_list.focus_agent(message.config.agent_id)
        message.stop()

    def on_agent_config_form_edit_cancelled(
        self, message: AgentConfigForm.EditCancelled
    ) -> None:
        self.task_panel.show_message("Edit cancelled", success=False)
        message.stop()

    def on_task_panel_run_task(self, message: TaskPanel.RunTask) -> None:
        self.task_panel.clear_results()
        self.task_panel.show_message("Running task...", success=True)
        try:
            result = self.executor.run_task(
                message.agent_id,
                message.task,
                on_stream=self.task_panel.append_result_line,
            )
        except (TaskExecutionError, AgentNotFoundError) as error:
            self.task_panel.show_message(str(error), success=False)
        else:
            metadata = (
                f"Status: {result.status} | "
                f"Time: {result.execution_time:.2f}s"
            )
            self.task_panel.show_message(metadata)
        message.stop()

    def on_task_panel_clear_results(
        self, message: TaskPanel.ClearResults
    ) -> None:
        message.stop()

    # Internal helpers -----------------------------------------------------------

    def _load_agent(self, agent_id: int) -> None:
        try:
            self.agent_config.load_agent(agent_id)
        except (AgentNotFoundError, ValidationError) as error:
            self.task_panel.show_message(str(error), success=False)
            return
        self.task_panel.set_agent(agent_id)
        self.task_panel.show_message(f"Agent {agent_id} selected.")


__all__ = ["MainScreen"]


