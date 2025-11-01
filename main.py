"""Console entrypoint to launch the Textual application."""

from __future__ import annotations

from src.app import AgentManagerApp


def main() -> None:
    """Run the AutoGen Agent Manager application."""

    app = AgentManagerApp()
    app.run()


if __name__ == "__main__":
    main()
