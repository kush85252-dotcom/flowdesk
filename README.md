# Flowdesk

**Think. Plan. Build.**

Flowdesk is a local-first Windows desktop workspace for visual thinking, planning, note-taking, and algorithm design. It brings four focused Studios together in one PySide6 application.

## Project status

**In development · Target version: 1.0.0 · Pre-release**

Flowdesk is being prepared for its first stable V1 release. The application currently includes four Studios, shared settings, Standard and Advanced modes, and an in-development native project format.

The application has been launched successfully, and a full standalone Flowchart diagram has been opened successfully from a `.fdflow` file. The native `.flowdesk` archive implementation is covered by automated tests, but its complete end-to-end workflow inside the application still needs to be verified.

The goal is a dependable offline-first workspace. This README distinguishes implemented functionality from release goals and work that is still being verified.

## The four Studios

### Flowchart Studio

Build and edit visual processes on a dedicated diagram canvas.

- Use a searchable palette of common flowchart symbols, including start/end, process, decision, input/output, subprocess, document, database, manual input, preparation, delay, and connectors.
- Add, move, select, resize, duplicate, and delete shapes.
- Select multiple shapes at once.
- Use the optional canvas grid, zoom controls, mouse-wheel zoom, and fit-to-diagram.
- Connect shapes by dragging from directional connection handles or by using Connect mode.
- Keep connectors attached to shape outlines as shapes move or resize.
- Choose straight, elbow, or curved connector routing, and add connector labels such as "Yes" and "No".
- Edit shape labels, types, fill colors, dimensions, and connector styles in the format inspector.
- Undo and redo diagram edits.
- Save and reopen standalone diagrams as JSON-based `.fdflow` files or JSON files.
- Export diagrams as PNG images.

**Advanced Mode** adds quick actions for duplicating selections, fitting the canvas, toggling the grid, and viewing the selection count.

### Mind Map Studio

Organize ideas into connected maps.

- Create root ideas, child branches, and sibling branches.
- Add cross-links between selected nodes.
- Edit node details and colors.
- Collapse and expand branches.
- Switch between horizontal and vertical tree layouts.
- Search nodes and rearrange the map.
- Undo and redo changes.
- Save documents locally in the SQLite database.
- Export maps as PNG images.

**Advanced Mode** adds node search, expand-all, selected-branch collapse, rearrangement, and fit-canvas actions.

### Notes Studio

Write and format notes in the built-in editor.

- Create and save notes locally.
- Format text with bold, italic, underline, headings, and bullet lists.
- Use the editing toolbar for common formatting actions.

**Advanced Mode** adds live word and character counts, find-in-note, and Markdown export.

### Pseudocode Studio

Draft structured algorithms with reusable templates.

- Insert templates for algorithms, conditionals, loops, and functions.
- Edit and save pseudocode locally.
- Work in a dedicated plain-text editor.

**Advanced Mode** adds configurable 2-, 4-, or 8-space indentation, whitespace normalization, and a lightweight control-block structure checker. The checker is a diagnostic aid, not a complete pseudocode parser or execution engine.

## Standard and Advanced modes

Flowdesk has a global mode switch shared by all four Studios.

- **Standard Mode** keeps the workspace focused on everyday editing.
- **Advanced Mode** reveals additional tools in each Studio.

The Settings page includes global mode selection, default Studio selection, last-session restoration, workspace preferences, and reset-to-defaults. Settings are stored locally as JSON in the operating system's application configuration directory.

## Native project format: `.flowdesk`

Flowdesk's native project format is the **Flowdesk File Format (FFX)**. It is designed as a ZIP-based container with a JSON manifest, separate Studio documents, and optional embedded assets.

A project is designed around this structure:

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

The archive implementation in `flowdesk/project_format/` includes ZIP reading and writing, manifest validation, SHA-256 integrity checks, archive path and size checks, and temporary-file replacement during saves.

**Integration status:** the archive implementation has automated test coverage for archive round-tripping, embedded assets, integrity checks, and rejection of invalid archives. The complete user-facing `.flowdesk` workflow, including reliable data integration across all four Studios, still requires end-to-end application testing before V1.

**Important distinction:** `.fdflow` is the standalone Flowchart diagram format. `.flowdesk` is the whole-workspace project container. They are separate formats and are not interchangeable.

## V1 release goals

The first stable release aims to deliver:

1. Four coherent, usable Studios: Flowchart, Mind Map, Notes, and Pseudocode.
2. Consistent Standard and Advanced modes with working tools.
3. A complete and dependable native `.flowdesk` project workflow.
4. Clear document handling, export options, and safe error handling.
5. Verified settings persistence and project-data integrity.
6. A dependable Windows launch and packaging experience.
7. Documentation that matches the shipped application.

V1 is focused on a local desktop workflow. Cloud synchronization, real-time collaboration, user accounts, AI features, team management, and pseudocode execution are outside its current scope.

## Run locally

**Requirements:** Python 3.10 or newer and Windows. Windows is the primary development and release target; other desktop platforms are not currently guaranteed.

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py
```

## Technology

| Area | Technology |
|---|---|
| Language | Python |
| Desktop GUI | PySide6 |
| Local database | SQLite |
| Settings | JSON |
| Standalone diagram format | JSON / `.fdflow` |
| Native project container | ZIP + JSON / `.flowdesk` |
| Primary platform | Windows x64 |

## Design principles

- **Local-first:** core work stays on the user's device.
- **Offline-friendly:** the core workspace does not require a network connection.
- **Modular:** each Studio has a focused responsibility.
- **User-controlled:** no silent external data imports or unwanted installations.
- **Reliable:** project data and settings are validated and saved carefully.
- **Honest documentation:** implemented features are distinguished from work still in progress.

---

**Flowdesk**  
*Think. Plan. Build.*
