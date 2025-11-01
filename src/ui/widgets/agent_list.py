"""Agent list widget providing CRUD controls for agent selection."""

from __future__ import annotations

from typing import List, Optional

from textual.app import ComposeResult
from textual.message import Message
from textual.reactive import reactive
from textual.widgets import Button, Label, ListItem, ListView, Static

from ...agents.manager import AgentManager
from ...agents.factory import AgentConfig


class AgentList(Static):
    """Column widget showing available agents and related actions."""

    DEFAULT_CSS = """
    AgentList {
        dock: left;
        width: 25%;
        padding: 1 1;
        border: round $surface;
    }

    AgentList > Label.title {
        content-align: center middle;
        margin-bottom: 1;
    }

    AgentList .actions {
        layout: horizontal;
        height: auto;
        margin-top: 1;
        column-gap: 1;
        content-align: center middle;
    }

    AgentList .footer {
        margin-top: 1;
        text-align: center;
    }
    """

    class AgentSelected(Message):
        """Message emitted when an agent is selected from the list."""

        def __init__(self, sender: "AgentList", agent_id: int) -> None:
            super().__init__(sender)
            self.agent_id = agent_id

    class AddRequested(Message):
        """Message emitted when the add button is pressed."""

        def __init__(self, sender: "AgentList") -> None:
            super().__init__(sender)

    class DeleteRequested(Message):
        """Message emitted when deletion of the current agent is requested."""

        def __init__(self, sender: "AgentList", agent_id: int) -> None:
            super().__init__(sender)
            self.agent_id = agent_id

    manager: AgentManager
    _list_view: ListView
    _count_label: Label
    _agents: List[AgentConfig]
    selected_agent_id: reactive[Optional[int]] = reactive(None)

    def __init__(self, manager: AgentManager, *, id: Optional[str] = None) -> None:
        super().__init__(id=id)
        self.manager = manager
        self._agents = []

    def compose(self) -> ComposeResult:
        yield Label("Agents", classes="title")
        self._list_view = ListView(id="agent-list-view")
        yield self._list_view
        with Static(classes="actions"):
            yield Button("+ Add", id="add-agent")
            yield Button("✎ Edit", id="edit-agent")
            yield Button("× Delete", id="delete-agent", variant="error")
        self._count_label = Label("0 agents", classes="footer")
        yield self._count_label

    def on_mount(self) -> None:
        self.refresh_agents()

    def refresh_agents(self, *, preserve_selection: bool = True) -> None:
        """Reload the agent list from the manager."""

        previous_id = self.selected_agent_id if preserve_selection else None
        self._list_view.clear()
        self._agents = self.manager.list_agent_configs()
        self._count_label.update(f"{len(self._agents)} agents")
        self.selected_agent_id = None

        for config in self._agents:
            item = _AgentListItem(config)
            self._list_view.append(item)
            if config.agent_id == previous_id:
                self._list_view.index = len(self._list_view) - 1
                self.selected_agent_id = config.agent_id

    def get_selected_agent_config(self) -> Optional[AgentConfig]:
        """Return the currently selected agent configuration, if any."""

        return next(
            (agent for agent in self._agents if agent.agent_id == self.selected_agent_id),
            None,
        )

    def on_list_view_selected(self, event: ListView.Selected) -> None:
        item = event.item
        if isinstance(item, _AgentListItem) and item.agent_id is not None:
            self.selected_agent_id = item.agent_id
            self.post_message(self.AgentSelected(self, item.agent_id))

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "add-agent":
            self.post_message(self.AddRequested(self))
        elif event.button.id == "delete-agent" and self.selected_agent_id is not None:
            self.post_message(self.DeleteRequested(self, self.selected_agent_id))
        elif event.button.id == "edit-agent" and self.selected_agent_id is not None:
            self.post_message(self.AgentSelected(self, self.selected_agent_id))

    def focus_agent(self, agent_id: int) -> None:
        """Select and focus the agent with the provided identifier."""

        for index, agent in enumerate(self._agents):
            if agent.agent_id == agent_id:
                self._list_view.index = index
                self.selected_agent_id = agent_id
                self.post_message(self.AgentSelected(self, agent_id))
                break


class _AgentListItem(ListItem):
    """List item bound to a specific agent identifier."""

    def __init__(self, config: AgentConfig) -> None:
        label = Label(config.name, classes="agent-label")
        super().__init__(label)
        self.agent_id = config.agent_id


__all__ = ["AgentList"]


