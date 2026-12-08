# Flowdesk

**Think. Plan. Build.**

Flowdesk is a local-first Windows desktop workspace for visual thinking, planning, note-taking, and algorithm design. It brings four focused Studios together in one PySide6 application.


## badges 
[![Ask DeepWiki](https://deepwiki.com/badge.svg)](https://deepwiki.com/kush85252-dotcom/flowdesk)
[![CodeQL Security Analysis](https://github.com/kush85252-dotcom/flowdesk/actions/workflows/codeql.yml/badge.svg)](https://github.com/kush85252-dotcom/flowdesk/actions/workflows/codeql.yml)
## project status
**In development · Target version: 1.0.0 · Pre-release**

Flowdesk is being prepared for its first stable V1 release. The application currently includes four Studios, shared settings, Standard and Advanced modes, and an in-development native project format.

The application has been launched successfully, and a full standalone Flowchart diagram has been opened successfully from a `.fdflow` file. The native `.flowdesk` archive implementation is covered by automated tests, but its complete end-to-end workflow inside the application still needs to be verified.

The goal is a dependable offline-first workspace. This README distinguishes implemented functionality from release goals and work that is still being verified.
## screenshots
<img width="1920" height="1044" alt="Capture2" src="https://github.com/user-attachments/assets/6666bf17-8616-4615-8acd-a3de63a165b9" />
<img width="1909" height="1051" alt="Capture" src="https://github.com/user-attachments/assets/d5262c15-908e-409b-a03b-1c4ce8bcc1b7" />
<img width="1920" height="1048" alt="flowdesk-screenshot2" src="https://github.com/user-attachments/assets/25358b8b-a86b-4cee-bc28-d43afdadd058" />
<img width="1919" height="1043" alt="flowdesk-screenshot1" src="https://github.com/user-attachments/assets/667a04c0-857e-4f95-b80c-26a25add290e" />
<img width="1920" height="1045" alt="Capture3" src="https://github.com/user-attachments/assets/54118fbc-9ba0-4016-8d8b-21ab60a5a4cf" />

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

## Roadmap

This roadmap describes the current direction of Flowdesk. It is a planning guide, not a promise of fixed release dates. Priorities may change based on testing, feedback, and technical findings.

### Phase 1: V1 stability and release readiness

**Current priority**

- Complete and verify the native `.flowdesk` workflow across all four Studios.
- Test project creation, saving, reopening, and preservation of workspace data.
- Fix release-blocking bugs and improve error handling.
- Check that settings, Standard Mode, Advanced Mode, and Studio tools behave consistently.
- Keep automated tests and GitHub Actions CI passing.
- Review Windows packaging, installation, and launch behavior.
- Keep the README, changelog, and user-facing documentation accurate.

### Phase 2: Maintenance and product quality

**After the first stable release**

- Fix bugs reported through real-world use.
- Improve usability and consistency across the four Studios.
- Review performance, reliability, and compatibility as dependencies evolve.
- Improve documentation, diagnostics, and recovery guidance where needed.
- Preserve compatibility with existing `.flowdesk` projects when evolving the file format.

### Phase 3: Plugin architecture research

**Longer-term planning**

- Research a safe and maintainable Python-based extension architecture.
- Define a documented plugin API, lifecycle, and compatibility policy.
- Design a plugin manifest, dependency handling, versioning, and validation.
- Evaluate isolation and security before allowing third-party code to run.
- Prepare developer documentation and small example plugins.

### Phase 4: Plugin Manager and developer ecosystem

**Future direction, after the architecture is validated**

- Build a Plugin Manager for discovering, installing, enabling, disabling, updating, and removing plugins.
- Support independent plugin repositories, rather than requiring every plugin to come from one hosting service.
- Establish an official community catalog with contribution guidelines and review checks.
- Provide developer tools, templates, API references, and troubleshooting documentation.
- Make plugin compatibility and security information visible before installation.

Python plugins can execute code with the permissions of the Flowdesk process. A permission list by itself is not a security sandbox, so the plugin system must be designed with this risk in mind.

### Scope and priorities

Flowdesk will prioritize a dependable, local-first core before expanding into a plugin ecosystem. New features should support the product's design principles, be tested, and have documentation before being treated as complete. No dates are committed to future phases.

---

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
