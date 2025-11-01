"""Centralised CSS styles for the Textual UI."""

APP_CSS = """
#main-layout {
    layout: horizontal;
}

AgentList, AgentConfigForm, TaskPanel, ToolsPanel {
    height: 100%;
}

TextLog {
    border: round $panel;
    padding: 0 1;
}
"""


__all__ = ["APP_CSS"]


