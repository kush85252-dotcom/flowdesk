# Flowdesk

**Think. Plan. Build.**

Flowdesk is a modular, local-first Windows desktop workspace for visual thinking, planning, research, documentation, and development.

## Project status

**Early development · Version 0.3.0 · Not yet a V1 release**

Flowdesk is under active development. The application shell and the first usable editing workflows in all four Studios are in place. The project is not production-ready yet; each Studio is still being expanded and tested toward the complete V1 specification.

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

## Studios

Flowdesk is organized around four Studios. All four are now reachable from the main application navigation.

- **Flowchart Studio:** searchable flowchart symbols, drag-to-connect connectors, multiple connector styles, formatting, undo/redo, file save/open, and PNG export. Advanced Mode adds quick actions for duplicating the selection, fitting the canvas, toggling the grid, and viewing the current selection count.
- **Mind Map Studio:** create root ideas, child and sibling branches, cross-links between selected nodes, edit node details and colors, collapse branches, switch between horizontal and vertical tree layouts, search nodes, undo/redo, local database saving, and PNG export. Advanced Mode adds find, expand-all, collapse-selected, rearrange, and fit-canvas actions.
- **Notes Studio:** rich-text editing with bold, italic, underline, headings and bullet lists, plus local saving and note creation. Advanced Mode adds live word/character counts, find-in-note, and Markdown export.
- **Pseudocode Studio:** structured pseudocode drafting with algorithm, conditional, loop and function templates, plus local saving. Advanced Mode adds indentation-width selection, whitespace normalization, and offline checks for matching control-block markers.

The Studios are in active development. Their current capabilities are real and usable, but this milestone is not the completed V1 feature set. Advanced Mode is a global preference that reveals the advanced tool panel in all four active Studios. It can be switched from the main application mode control or Settings. The pseudocode block checker is a lightweight structural check, not a full language parser or code executor. Further work such as richer document libraries, expanded formatting, interpreter/debugger support, advanced diagram routing, and broader export options remains planned.

## Settings

Flowdesk stores user preferences in a versioned JSON file under the operating system application configuration directory. Settings are kept separate from project content. The Settings page currently supports global Standard/Advanced mode, startup Studio selection, last-session restoration, and window-size persistence. The global mode setting is synchronized with the advanced tool panels in Flowchart, Mind Map, Notes, and Pseudocode Studios.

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

1. Expand and polish the Flowchart Studio editing engine.
2. Expand Mind Map Studio with advanced node properties, layouts, and navigation.
3. Expand Notes Studio with notebook organization, tags, search, attachments, and revision history.
4. Expand Pseudocode Studio with language validation, execution, and debugging.
5. Strengthen shared project management, recovery, exports, testing, and Windows packaging.

Features may change as development and testing continue. The README describes the current development state, not a promise that every planned feature is already available.

---

**Flowdesk**  
Think. Plan. Build.
