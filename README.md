# Flowdesk

**Think. Plan. Build.**

Flowdesk is a local-first Windows desktop workspace for visual thinking, planning, documentation, and algorithm design. It brings four focused Studios into one PySide6 application.

## Project status

**V1 development · Target version: 1.0.0 · Pre-release**

Flowdesk is being developed toward its first complete V1 release. The current application includes the four core Studios, shared settings, and Standard/Advanced workspace modes. V1 is not being declared released yet: the remaining work is focused on completing the project workflow, expanding the Studios where needed, and validating the complete application through testing and packaging.

The V1 goal is a dependable offline-first desktop workspace, not a collection of unfinished feature previews. Each included Studio must have a coherent, usable editing workflow before the release is considered complete.

## The four Studios

### Flowchart Studio

Create and edit visual processes using a dedicated diagram canvas.

- Searchable library of common flowchart symbols, including start/end, process, decision, input/output, subprocess, document, database, manual input, preparation, delay, and connectors.
- Add, move, select, resize, duplicate, and delete shapes.
- Multi-selection support.
- Optional canvas grid, zoom controls, mouse-wheel zoom, and fit-to-diagram.
- Drag from directional connection handles to connect shapes.
- Connectors attach to shape outlines and update when connected shapes move or resize.
- Click-based Connect mode.
- Straight, elbow, and curved connector routing.
- Connector labels, such as "Yes" and "No".
- Format inspector for shape labels, types, fill colors, dimensions, and connector styles.
- Undo and redo using diagram snapshots.
- Save and reopen standalone diagrams in the JSON-based `.fdflow` format or as JSON.
- Export diagrams as PNG images.

**Advanced Mode:** duplicate selection, fit canvas, toggle grid, and live selection count.

Further diagram-editor polish and more advanced routing remain part of V1 development.

### Mind Map Studio

Explore ideas as connected, structured maps.

- Create root ideas, child branches, and sibling branches.
- Add cross-links between selected nodes.
- Edit node details and colors.
- Collapse branches and switch between horizontal and vertical tree layouts.
- Search nodes and rearrange the map.
- Undo and redo.
- Save documents to the local database.
- Export maps as PNG images.

**Advanced Mode:** find nodes, expand all branches, collapse selected branches, rearrange the map, and fit the canvas.

### Notes Studio

Write and format rich-text notes.

- Create and save notes locally.
- Format text with bold, italic, underline, headings, and bullet lists.
- Use the editing toolbar for common formatting actions.

**Advanced Mode:** live word and character counts, find within the current note, and export the note as Markdown.

### Pseudocode Studio

Draft structured algorithms with reusable templates.

- Insert templates for algorithms, conditionals, loops, and functions.
- Edit and save pseudocode locally.
- Work in a dedicated plain-text editing area.

**Advanced Mode:** choose a 2, 4, or 8-space tab width, normalize whitespace, and check matching control-block structure. The structure checker is a lightweight diagnostic, not a complete pseudocode parser or execution engine.

## Standard and Advanced modes

Flowdesk includes a global mode switch:

- **Standard Mode** keeps the workspace focused on everyday editing.
- **Advanced Mode** reveals additional tools in all four Studios.

The Settings page currently includes global mode selection, default Studio selection, last-session restoration, workspace preferences, and reset-to-defaults. Settings are stored locally in a JSON file under the operating system's application configuration directory.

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

The archive-engine foundation in `flowdesk/project_format/` supports ZIP reading and writing, manifest validation, SHA-256 integrity checks, archive path and size checks, and temporary-file replacement during saves. A JSON Schema and focused archive tests are included.

**Integration status:** the native archive foundation is in the codebase, and Flowchart has a project-document loading entry point. The complete user-facing New/Open/Save/Save As workflow and full data integration across all four Studios are still being completed. Until that work is finished and tested, treat `.flowdesk` as an in-development format rather than a fully released project workflow. Existing standalone `.fdflow` diagram files remain supported.

## V1 release goals

V1 is intended to provide:

1. Four usable, polished Studios: Flowchart, Mind Map, Notes, and Pseudocode.
2. Consistent Standard and Advanced modes with functional tools.
3. Reliable local persistence and a complete native `.flowdesk` project workflow.
4. Clear document handling, export options, and safe recovery behavior.
5. Tested settings, project compatibility, and error handling.
6. A dependable Windows desktop launch and packaging experience.
7. Documentation that accurately reflects implemented behavior.

V1 does not aim to include cloud synchronization, real-time collaboration, user accounts, AI features, team management, or pseudocode execution.

## Run locally

**Requirements:** Python 3.10+ and Windows. Windows is the primary target; other desktop platforms may work but are not currently the main release target.

```powershell
py -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
python -m pip install -r requirements.txt
python main.py
```

## Technology

| Component | Technology |
|---|---|
| Language | Python |
| Desktop GUI | PySide6 |
| Local database | SQLite |
| Settings | JSON |
| Standalone diagram format | JSON / `.fdflow` |
| Native project container | ZIP + JSON / `.flowdesk` |
| Primary platform | Windows x64 |

## Design principles

- **Local-first:** core work stays on the device.
- **Offline-friendly:** network access is not required for the core workspace.
- **Modular:** each Studio has a focused responsibility.
- **User-controlled:** no silent external data imports or unwanted installations.
- **Reliable:** project data and settings should be validated and saved safely.
- **Honest documentation:** features are described as implemented only when they are actually available.

---

**Flowdesk**  
Think. Plan. Build.
