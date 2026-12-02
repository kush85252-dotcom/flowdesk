# Flowdesk

**Think. Plan. Build.**

Flowdesk is a modular, local-first Windows desktop workspace for visual thinking, planning, research, documentation, and development.

## Project status

**Early development · Version 0.2.0**

The application shell is built with PySide6. Flowchart Studio now has a dedicated diagram workspace with a searchable shape library, editable shapes, interactive connectors, a properties inspector, diagram persistence, undo/redo snapshots, and PNG export.

The other studios are still being developed. Some navigation entries may remain placeholders until their editing workflows are implemented.

## Flowchart Studio

- Searchable library of common flowchart symbols: start/end, process, decision, input/output, subprocess, document, database, manual input, preparation, delay, and connectors.
- Drag shapes around the canvas and select multiple items.
- Connect shapes by choosing **Connect**, clicking a source shape, then clicking a target shape.
- Elbow, straight, and curved connector paths with arrowheads and editable labels.
- Contextual inspector for shape labels, types, fill colors, dimensions, and connector styles.
- Grid toggle, mouse-wheel zoom, zoom controls, fit-to-diagram, duplicate, delete, undo, and redo.
- Save and reopen `.fdflow` or JSON diagrams. Export diagrams to PNG.

## Run locally

Requirements: Python 3.10+ and Windows (other desktop platforms may work, but Windows is the primary target).

    py -m venv .venv
    .\.venv\Scripts\Activate.ps1
    python -m pip install -r requirements.txt
    python main.py

## Workspaces

- **Flowchart Studio:** visual flowchart creation and editing.
- **Notes Studio:** planned Markdown notes and notebook organization.
- **Research Center:** planned source and findings organization.
- **Pseudocode Studio:** planned structured pseudocode editing.
- **Code & Text Editor:** planned multi-tab text and code workspace.

## Architecture

1. Presentation: PySide6 and Qt widgets.
2. Core services: application logic, database operations, search, autosave, and recovery (incremental implementation).
3. Persistence: SQLite and local filesystem.
4. Diagram interchange: versioned JSON-based `.fdflow` files.

## Technology

| Component | Technology |
|---|---|
| Language | Python |
| Desktop GUI | PySide6 |
| Database | SQLite |
| Diagram format | JSON / .fdflow |
| Platform | Windows x64 |

## Design principles

- **Local-first:** core functionality should work without cloud services.
- **Modular:** each studio has a dedicated responsibility.
- **User-controlled:** no silent external data imports or unwanted installations.
- **Offline-friendly:** network access is not required for the core workspace.
- **Extensible:** designed with future integrations and community extensions in mind.

---

**Flowdesk**  
Think. Plan. Build.
