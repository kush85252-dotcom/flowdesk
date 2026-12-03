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

## Native project format

Flowdesk is introducing its native **Flowdesk File Format (FFX)** using the
`.flowdesk` extension. The planned format is a ZIP-based project container
with a JSON manifest, separate JSON documents for each Studio, and optional
embedded assets.

### FFX 1.0 architecture

```text
MyProject.flowdesk
├── manifest.json
├── workspace/
│   ├── flowchart.json
│   ├── mindmap.json
│   ├── notes.json
│   └── pseudocode.json
├── assets/
└── extensions/
```

The initial archive-engine foundation lives in `flowdesk/project_format/`.
It includes ZIP reading and writing, manifest checks, SHA-256 integrity
verification, archive path and size checks, and same-directory temporary-file
replacement when saving. A JSON Schema for the manifest and focused archive
tests are included.

**Integration status:** the archive engine is a foundation, not yet the
application's unified project workflow. Flowchart's existing `.fdflow`
format and the Studios' existing local persistence remain unchanged. Main
window commands for New Project, Open Project, Save and Save As, along with
faithful Studio-data import/export and migration handling, are still to be
implemented. Do not treat a `.flowdesk` file as a fully supported user-facing
project format until that integration and runtime testing are complete.

The format is designed to remain local-first and backward-compatible. Unknown
optional data should be preserved by future readers, while unsupported
required features or incompatible major versions must be rejected safely.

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

- **Flowchart Studio:** searchable flowchart symbols, drag-to-connect connectors, multiple connector styles, formatting, undo/redo, file save/open, and PNG export.
- **Mind Map Studio:** create root ideas, child and sibling branches, cross-links between selected nodes, edit node details and colors, collapse branches, switch between horizontal and vertical tree layouts, search nodes, undo/redo, local database saving, and PNG export.
- **Notes Studio:** rich-text editing with bold, italic, underline, headings and bullet lists, plus local saving and note creation.
- **Pseudocode Studio:** structured pseudocode drafting with algorithm, conditional, loop and function templates, plus local saving.

The Studios are in active development. Their current capabilities are real and usable, but this milestone is not the completed V1 feature set. Advanced V1 work such as richer document libraries, expanded formatting, interpreter/debugger support, advanced diagram routing, and broader export options remains planned.

## Settings

Flowdesk stores user preferences in a versioned JSON file under the operating system application configuration directory. Settings are kept separate from project content. The Settings page currently supports global Standard/Advanced mode, startup Studio selection, last-session restoration, and window-size persistence. Advanced Studio controls are being added incrementally; the mode switch is the global foundation, not a claim that every planned advanced tool is already implemented.

## Architecture

1. **Presentation:** PySide6 and Qt widgets.
2. **Core services:** application logic, database operations, search, autosave, and recovery. These are being implemented incrementally.
3. **Persistence:** SQLite and the local filesystem.
4. **Diagram interchange:** versioned JSON-based `.fdflow` files; native workspace-container foundation in `.flowdesk`.

## Technology

| Component | Technology |
|---|---|
| Language | Python |
| Desktop GUI | PySide6 |
| Database | SQLite |
| Diagram format | JSON / .fdflow (existing) |
| Project container | ZIP + JSON / .flowdesk (engine foundation) |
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
