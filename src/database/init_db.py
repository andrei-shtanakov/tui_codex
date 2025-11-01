"""Utility for initialising the SQLite database schema."""

from __future__ import annotations

from .database import Database


def init_database() -> None:
    """Create all tables defined in the SQLAlchemy metadata."""

    database = Database()
    database.create_all()


if __name__ == "__main__":  # pragma: no cover - script entrypoint
    init_database()


