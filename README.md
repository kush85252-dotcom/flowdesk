# Flowdesk

**Think. Plan. Build.**

Flowdesk is a modular, local-first Windows desktop workspace for visual thinking, planning, research, documentation, and development.

## Project status

**Early development · Version 0.2.0 · Not yet a V1 release**

Flowdesk is under active development. The application shell and the first major Flowchart Studio workflows are in place. The project is not production-ready yet, and the other studios are still being built.

The goal is to reach a thoroughly tested, polished V1 before making the project's first public release.

## Flowchart Studio

Flowchart Studio is the most developed workspace so far.

### Shapes and canvas

- Searchable library of common flowchart symbols: start/end, process, decision, input/output, subprocess, document, database, manual input, preparation, delay, and connectors.
- Add shapes to the canvas, move them, select them, resize them, duplicate them, and delete them.
- Multi-selection support.
- Optional canvas grid, zoom controls, mouse-wheel zoom, and fit-to-diagram.

### Connecting shapes

- Hover over a shape to reveal its four directional connection handles.
- Drag a handle onto another shape to create a connector.
- The target shape is highlighted while connecting.
- Connectors attach to shape outlines and update when connected shapes move or resize.
- A click-based Connect mode is also available as an alternative.
- Choose elbow, straight, or curved connector routing.
- Add labels to connectors, such as "Yes" and "No".

### Editing and files

- Format inspector for shape labels, shape types, fill colors, dimensions, and connector styles.
- Undo and redo using diagram snapshots.
- Save and reopen diagrams in the JSON-based `.fdflow` format or as JSON.
- Export diagrams as PNG images.

**Still in development:** fixed connection-point editing, draggable connector waypoints, more advanced routing, and further editor polish.

## Run locally

Requirements: Python 3.10+ and Windows (other desktop platforms may work, but Windows is the primary target).

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py
```

## Workspaces

- **Flowchart Studio:** visual flowchart creation and editing. Currently the most developed workspace.
- **Notes Studio:** planned Markdown notes and notebook organization.
- **Research Center:** planned source and findings organization.
- **Pseudocode Studio:** planned structured pseudocode editing.
- **Code & Text Editor:** planned multi-tab text and code workspace.

Some workspace navigation entries may be placeholders while their editing workflows are being implemented.

## Architecture

1. **Presentation:** PySide6 and Qt widgets.
2. **Core services:** application logic, database operations, search, autosave, and recovery. These are being implemented incrementally.
3. **Persistence:** SQLite and the local filesystem.
4. **Diagram interchange:** versioned JSON-based `.fdflow` files.

## Technology

| Component | Technology |
|---|---|
| Language | Python |
| Desktop GUI | PySide6 |
| Database | SQLite |
| Diagram format | JSON / .fdflow |
| Primary platform | Windows x64 |

## Design principles

- **Local-first:** core functionality should work without cloud services.
- **Modular:** each studio has a dedicated responsibility.
- **User-controlled:** no silent external data imports or unwanted installations.
- **Offline-friendly:** network access is not required for the core workspace.
- **Extensible:** designed with future integrations and community extensions in mind.

## Project roadmap

Flowdesk is being developed toward a complete V1. Priorities include:

1. Finish and polish Flowchart Studio's editing workflows.
2. Improve reliability, file handling, and keyboard interactions.
3. Build out the remaining studios.
4. Test the application across real workflows and fix reported issues.
5. Prepare documentation and release packaging for V1.

Features may change as development and testing continue. The README describes the current development state, not a promise that every planned feature is already available.

---

**Flowdesk**  
Think. Plan. Build.
