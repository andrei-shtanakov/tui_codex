"""Tools panel showing available tool integrations."""

from __future__ import annotations

from typing import Iterable, List, Optional

from textual.app import ComposeResult
from textual.message import Message
from textual.widgets import Checkbox, Label, Static


class ToolsPanel(Static):
    """Widget listing tools that can be enabled for agents."""

    DEFAULT_CSS = """
    ToolsPanel {
        dock: left;
        width: 15%;
        padding: 1 1;
        border: round $surface;
        row-gap: 1;
    }

    ToolsPanel > Label.title {
        content-align: center middle;
        margin-bottom: 1;
    }

    ToolsPanel Checkbox {
        margin-bottom: 1;
    }
    """

    class ToolToggled(Message):
        """Message emitted when a tool checkbox is toggled."""

        def __init__(self, sender: "ToolsPanel", tool_name: str, enabled: bool) -> None:
            super().__init__(sender)
            self.tool_name = tool_name
            self.enabled = enabled

    def __init__(
        self,
        tools: Optional[Iterable[str]] = None,
        *,
        id: Optional[str] = None,
    ) -> None:
        super().__init__(id=id)
        self._tools: List[str] = list(tools or [])
        self._checkboxes: List[Checkbox] = []

    def compose(self) -> ComposeResult:
        yield Label("Tools", classes="title")
        for tool in self._tools:
            checkbox = Checkbox(tool, id=f"tool-{tool}")
            self._checkboxes.append(checkbox)
            yield checkbox

    def set_tools(self, tools: Iterable[str]) -> None:
        """Replace the tool list and rebuild the checkbox controls."""

        self._tools = list(tools)
        for checkbox in self._checkboxes:
            checkbox.remove()
        self._checkboxes = []
        for tool in self._tools:
            checkbox = Checkbox(tool, id=f"tool-{tool}")
            self._checkboxes.append(checkbox)
            self.mount(checkbox)

    def on_checkbox_changed(self, event: Checkbox.Changed) -> None:
        tool_name = event.checkbox.label.plain
        self.post_message(self.ToolToggled(self, tool_name, event.checkbox.value))


__all__ = ["ToolsPanel"]


