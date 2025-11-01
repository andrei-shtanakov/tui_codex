<!-- 7aafcd22-9646-4dca-b7fe-dd88015ac637 a939e288-54d1-4811-90f8-9f471f699239 -->
# Phase 1 MVP Plan

## Steps

1. Harden data layer: align `src/database/models.py` and `src/database/database.py` with documented schema, add helper queries for agents, tools, and task history, and ensure SQLite init/reset scripts match.
2. Implement agent domain logic: build `src/agents/factory.py` to instantiate AutoGen agents from DB records, and complete `src/agents/manager.py` CRUD/duplication APIs with validation via `src/utils/validators.py`.
3. Wire basic UI workflow: update `src/ui/screens/main_screen.py` plus widgets (`agent_list.py`, `agent_config.py`, `task_panel.py`, `tools_panel.py`) to support selection, CRUD forms, and persistence via manager layer.
4. Deliver task execution loop: flesh out `src/agents/executor.py` to run tasks without tools, stream output to UI, capture metadata, and persist results through the database layer.
5. Testing & quality: extend `tests/test_agents.py`, `tests/test_database.py`, and `tests/test_ui.py` to cover new flows; run `pyrefly check`, `uv run ruff check .`, and `uv run pytest`.

### To-dos

- [x] Implement documented schema and helpers in database package
- [x] Complete agent factory and manager CRUD with validation
- [x] Hook UI widgets and main screen to agent manager for CRUD
- [x] Implement executor streaming task handling and persistence
- [x] Add regression tests and run linters/type checks
