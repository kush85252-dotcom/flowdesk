# Flowdesk

**Think. Plan. Build.**

Flowdesk is a modular, local-first Windows desktop workspace for visual thinking, planning, research, documentation, and development.

## Project status

**Early development · Version 0.1.0**

The repository contains the initial PySide6 application shell, studio navigation, a first interactive Flowchart Studio canvas, and a SQLite schema foundation. Notes, Research, Pseudocode, and Code & Text are currently navigation placeholders.

The flowchart prototype supports movable process and decision nodes, selection, deletion, and zoom. Connectors, project-file persistence, validation, simulation, and export are planned follow-up work.

## Run locally

Requirements: Python 3.10+ and Windows (other desktop platforms may work, but Windows is the primary target).

    py -m venv .venv
    .\.venv\Scripts\Activate.ps1
    python -m pip install -r requirements.txt
    python main.py

## Workspaces

- **Flowchart Studio:** visual flowchart creation, beginning with movable process and decision nodes.
- **Notes Studio:** planned Markdown notes and notebook organization.
- **Research Center:** planned source and findings organization.
- **Pseudocode Studio:** planned structured pseudocode editing.
- **Code & Text Editor:** planned multi-tab text and code workspace.

## Architecture

1. Presentation: PySide6 and Qt widgets.
2. Resource linking: UUID-based relationships between workspace resources (planned).
3. Core services: application logic, database operations, search, autosave, and recovery (incremental implementation).
4. Persistence: SQLite and local filesystem.

## Technology

| Component | Technology |
|---|---|
| Language | Python |
| Desktop GUI | PySide6 |
| Database | SQLite |
| Search | SQLite FTS5 (planned) |
| Data formats | JSON, Markdown, .fd (planned) |
| Platform | Windows x64 |

## Design principles

- **Local-first:** core functionality should work without cloud services.
- **Modular:** each studio has a dedicated responsibility.
- **Connected:** resources will be able to reference and interact with one another.
- **User-controlled:** no silent external data imports or unwanted installations.
- **Offline-friendly:** network access is not required for the core workspace.
- **Extensible:** designed with future integrations and community extensions in mind.

## Development direction

1. Application foundation and local persistence.
2. Flowchart editing, connections, validation, simulation, and export.
3. Notes, research, pseudocode, and shared resource linking.
4. Search, recovery, import/export, and polish.

---

**Flowdesk**  
Think. Plan. Build.
