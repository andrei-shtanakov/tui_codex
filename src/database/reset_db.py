"""Utility for resetting the SQLite database schema."""

from __future__ import annotations

from .database import Database


def reset_database() -> None:
    """Drop all tables and recreate them from the SQLAlchemy metadata."""

    database = Database()
    database.drop_all()
    database.create_all()


if __name__ == "__main__":  # pragma: no cover - script entrypoint
    reset_database()


