"""Task execution panel for running prompts against selected agents."""

from __future__ import annotations

from typing import Optional

from textual.app import ComposeResult
from textual.message import Message
from textual.reactive import reactive
from textual.widgets import Button, Label, Static, TextArea, TextLog


class TaskPanel(Static):
    """Widget containing task input, execution controls, and results display."""

    DEFAULT_CSS = """
    TaskPanel {
        dock: left;
        width: 30%;
        padding: 1 1;
        border: round $surface;
        row-gap: 1;
    }

    TaskPanel > Label.title {
        content-align: center middle;
        margin-bottom: 1;
    }

    TaskPanel TextArea {
        height: 7;
    }

    TaskPanel TextLog {
        height: 12;
    }

    TaskPanel .buttons {
        column-gap: 1;
        content-align: center middle;
    }
    """

    class RunTask(Message):
        """Message emitted when the user requests a task execution."""

        def __init__(self, sender: "TaskPanel", agent_id: int, task: str) -> None:
            super().__init__(sender)
            self.agent_id = agent_id
            self.task = task

    class ClearResults(Message):
        """Message emitted when the results view should be cleared."""

        def __init__(self, sender: "TaskPanel") -> None:
            super().__init__(sender)

    current_agent_id: reactive[Optional[int]] = reactive(None)

    def __init__(self, *, id: Optional[str] = None) -> None:
        super().__init__(id=id)
        self._task_input = TextArea(placeholder="Enter task description", id="task-input")
        self._results_log = TextLog(highlight=True, markup=True, id="task-results")

    def compose(self) -> ComposeResult:
        yield Label("Task & Results", classes="title")
        yield self._task_input
        with Static(classes="buttons"):
            yield Button("Run Task", id="run-task", variant="success")
            yield Button("Clear", id="clear-task")
        yield self._results_log

    def set_agent(self, agent_id: Optional[int]) -> None:
        """Update which agent subsequent task runs should target."""

        self.current_agent_id = agent_id

    def show_message(self, message: str, *, success: bool = True) -> None:
        """Write a message to the results log in coloured text."""

        colour = "green" if success else "red"
        self._results_log.write(f"[{colour}]{message}[/]")

    def clear_results(self) -> None:
        """Clear the results log."""

        self._results_log.clear()

    def append_result_line(self, text: str) -> None:
        """Append a line of output to the results log."""

        self._results_log.write(text)

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "run-task":
            if self.current_agent_id is None:
                self.show_message("Select an agent before running a task.", success=False)
                return
            task = self._task_input.value.strip()
            if not task:
                self.show_message("Task input cannot be empty.", success=False)
                return
            self.post_message(self.RunTask(self, self.current_agent_id, task))
        elif event.button.id == "clear-task":
            self._task_input.value = ""
            self.clear_results()
            self.post_message(self.ClearResults(self))


__all__ = ["TaskPanel"]


