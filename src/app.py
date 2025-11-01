"""Application entrypoint for the AutoGen Agent Manager Textual UI."""

from __future__ import annotations

from textual.app import App

from .ui.screens.main_screen import MainScreen
from .ui.styles import APP_CSS


class AgentManagerApp(App[None]):
    """Textual application that hosts the main agent management screen."""

    CSS = APP_CSS
    TITLE = "AutoGen Agent Manager"
    SUB_TITLE = "Phase 1 MVP"

    def on_mount(self) -> None:
        self.push_screen(MainScreen())


__all__ = ["AgentManagerApp"]


