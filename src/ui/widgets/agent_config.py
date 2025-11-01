"""Agent configuration form widget."""

from __future__ import annotations

from typing import Iterable, Optional

from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.message import Message
from textual.reactive import reactive
from textual.widgets import Button, Checkbox, Input, Label, Select, Static, TextArea

from ...agents.factory import AgentConfig
from ...agents.manager import AgentManager
from ...utils.validators import ValidationError


class AgentConfigForm(Static):
    """Form that allows creating and editing agent configurations."""

    DEFAULT_CSS = """
    AgentConfigForm {
        dock: left;
        width: 30%;
        padding: 1 1;
        border: round $surface;
        row-gap: 1;
    }

    AgentConfigForm > Label.title {
        content-align: center middle;
        margin-bottom: 1;
    }

    AgentConfigForm .field {
        row-gap: 1;
    }

    AgentConfigForm .buttons {
        column-gap: 1;
        content-align: center middle;
    }

    AgentConfigForm .status {
        height: auto;
        text-align: center;
    }
    """

    class AgentSaved(Message):
        """Message fired when an agent configuration is saved."""

        def __init__(self, sender: "AgentConfigForm", config: AgentConfig) -> None:
            super().__init__(sender)
            self.config = config

    class EditCancelled(Message):
        """Message fired when the edit form is cancelled."""

        def __init__(self, sender: "AgentConfigForm") -> None:
            super().__init__(sender)

    manager: AgentManager
    current_agent_id: reactive[Optional[int]] = reactive(None)

    def __init__(
        self,
        manager: AgentManager,
        *,
        available_models: Optional[Iterable[str]] = None,
        id: Optional[str] = None,
    ) -> None:
        super().__init__(id=id)
        self.manager = manager
        self.available_models = tuple(available_models) if available_models else None
        self._name_input = Input(placeholder="Name", id="agent-name")
        self._system_message = TextArea(
            placeholder="System message",
            id="agent-system-message",
            max_lines=6,
        )
        self._model_select: Select[str] = Select(
            self._build_model_options(),
            prompt="Select model",
            id="agent-model",
        )
        self._streaming_checkbox = Checkbox("Streaming", id="agent-streaming")
        self._tools_checkbox = Checkbox("Enable tools", id="agent-tools")
        self._temperature_input = Input(
            placeholder="Temperature (0.0-2.0)",
            id="agent-temperature",
        )
        self._max_tokens_input = Input(
            placeholder="Max tokens (optional)",
            id="agent-max-tokens",
        )
        self._status_label = Label("", classes="status")

    def compose(self) -> ComposeResult:
        yield Label("Agent Configuration", classes="title")

        with Vertical(id="field-name", classes="field"):
            yield Label("Name", classes="field-label")
            yield self._name_input

        with Vertical(id="field-system-message", classes="field"):
            yield Label("System Message", classes="field-label")
            yield self._system_message

        with Vertical(id="field-model", classes="field"):
            yield Label("Model", classes="field-label")
            yield self._model_select

        with Vertical(id="field-options", classes="field"):
            yield Label("Options", classes="field-label")
            with Horizontal(id="agent-options"):
                yield self._streaming_checkbox
                yield self._tools_checkbox

        with Vertical(id="field-advanced", classes="field"):
            yield Label("Advanced", classes="field-label")
            with Horizontal(id="agent-advanced"):
                yield self._temperature_input
                yield self._max_tokens_input

        with Horizontal(classes="buttons"):
            yield Button("Save", id="save-agent", variant="success")
            yield Button("Cancel", id="cancel-agent")

        yield self._status_label

    def on_mount(self) -> None:
        self._temperature_input.value = "1.0"

    # Public API -----------------------------------------------------------------

    def set_available_models(self, models: Iterable[str]) -> None:
        """Refresh the model select options."""

        self.available_models = tuple(models)
        self._model_select.set_options(self._build_model_options())

    def load_agent(self, agent_id: int) -> None:
        """Populate the form with the given agent configuration."""

        config = self.manager.get_agent_config(agent_id)
        self._apply_config(config)
        self.current_agent_id = agent_id
        self._set_status(f"Editing agent '{config.name}'", success=True)

    def prepare_new_agent(self) -> None:
        """Reset the form for a new agent entry."""

        self.current_agent_id = None
        self._name_input.value = ""
        self._system_message.value = ""
        self._model_select.value = None
        self._streaming_checkbox.value = False
        self._tools_checkbox.value = False
        self._temperature_input.value = "1.0"
        self._max_tokens_input.value = ""
        self._set_status("New agent", success=True)

    # Event handlers -------------------------------------------------------------

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "save-agent":
            self._handle_save()
        elif event.button.id == "cancel-agent":
            self.post_message(self.EditCancelled(self))

    # Internal helpers -----------------------------------------------------------

    def _handle_save(self) -> None:
        try:
            payload = self._collect_form_data()
        except ValidationError as error:
            self._set_status(str(error), success=False)
            return

        try:
            if self.current_agent_id is None:
                config = self.manager.create_agent(**payload)
                self.current_agent_id = config.agent_id
            else:
                config = self.manager.update_agent(self.current_agent_id, **payload)
        except ValidationError as error:
            self._set_status(str(error), success=False)
            return

        self._set_status("Agent saved", success=True)
        self.post_message(self.AgentSaved(self, config))

    def _collect_form_data(self) -> dict[str, object]:
        temperature_str = self._temperature_input.value or "1.0"
        max_tokens_str = self._max_tokens_input.value or ""

        try:
            temperature = float(temperature_str or "1.0")
        except ValueError as error:  # pragma: no cover - defensive
            raise ValidationError("Temperature must be a number.") from error

        max_tokens: Optional[int]
        if max_tokens_str:
            try:
                max_tokens = int(max_tokens_str)
            except ValueError as error:  # pragma: no cover - defensive
                raise ValidationError("Max tokens must be an integer.") from error
        else:
            max_tokens = None

        model_value = self._model_select.value
        if model_value is None:
            raise ValidationError("Please select a model.")

        return {
            "name": self._name_input.value,
            "system_message": self._system_message.value,
            "model": model_value,
            "streaming": bool(self._streaming_checkbox.value),
            "tools_enabled": bool(self._tools_checkbox.value),
            "temperature": temperature,
            "max_tokens": max_tokens,
        }

    def _apply_config(self, config: AgentConfig) -> None:
        self._name_input.value = config.name
        self._system_message.value = config.system_message
        self._model_select.value = config.model
        self._streaming_checkbox.value = config.streaming
        self._tools_checkbox.value = config.tools_enabled
        self._temperature_input.value = f"{config.temperature:.2f}"
        self._max_tokens_input.value = (
            str(config.max_tokens) if config.max_tokens is not None else ""
        )

    def _set_status(self, message: str, *, success: bool) -> None:
        colour = "green" if success else "red"
        self._status_label.update(f"[{colour}]{message}[/]")

    def _build_model_options(self) -> list[tuple[str, str]]:
        if not self.available_models:
            return []
        return [(model, model) for model in self.available_models]


__all__ = ["AgentConfigForm"]


