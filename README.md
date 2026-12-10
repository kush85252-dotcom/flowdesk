# Flowdesk

**Think. Plan. Build.**

Flowdesk is a local-first Windows desktop workspace for visual thinking, planning, note-taking, and research. It brings four focused Studios together in one PySide6 application: Flowchart, Idea Vault, Notes, and Research.


## badges 
[![CodeQL Security Analysis](https://github.com/kush85252-dotcom/flowdesk/actions/workflows/codeql.yml/badge.svg)](https://github.com/kush85252-dotcom/flowdesk/actions/workflows/codeql.yml)
[![Ask DeepWiki](https://img.shields.io/badge/Ask%20DeepWiki-Open-blue)](https://deepwiki.com/kush85252-dotcom/flowdesk)
## project status
**Current version: 1.2 · In development**

Flowdesk 1.2 includes four Studios, shared settings, Standard and Advanced modes, and the initial native project-format implementation. The current development focus is improving the connected workspace experience, reliability, and release readiness.

The application has been launched successfully, and a full standalone Flowchart diagram has been opened successfully from a `.fdflow` file. The native `.flowdesk` archive implementation is covered by automated tests, but its complete end-to-end workflow inside the application still needs to be verified.

The goal is a dependable offline-first workspace. This README distinguishes implemented functionality from release goals and work that is still being verified.
## screenshots
<img width="1920" height="1044" alt="Capture2" src="https://github.com/user-attachments/assets/6666bf17-8616-4615-8acd-a3de63a165b9" />
<img width="1909" height="1051" alt="Capture" src="https://github.com/user-attachments/assets/d5262c15-908e-409b-a03b-1c4ce8bcc1b7" />
<img width="1920" height="1048" alt="flowdesk-screenshot2" src="https://github.com/user-attachments/assets/25358b8b-a86b-4cee-bc28-d43afdadd058" />
<img width="1919" height="1043" alt="flowdesk-screenshot1" src="https://github.com/user-attachments/assets/667a04c0-857e-4f95-b80c-26a25add290e" />
<img width="1920" height="1045" alt="Capture3" src="https://github.com/user-attachments/assets/54118fbc-9ba0-4016-8d8b-21ab60a5a4cf" />

## Plugin Manager and built-in utilities

Flowdesk includes a **Plugins** page under Settings.

- Discover and install plugin folders through their `plugin.json` manifests.
- View installed plugin names, descriptions, versions, and IDs.
- Refresh the installed plugin list or open the per-user plugins directory.
- Use three first-party local utilities: **Workspace Backup**, **Workspace Inspector**, and **Data Exporter**.

The built-in utilities are trusted features shipped with Flowdesk. They are separate from third-party plugins and provide local workspace backup, inspection, and JSON export.

**Third-party plugin limitation:** the current manager validates, installs, and displays plugin metadata only. It does not import or execute third-party Python code, register commands, or extend Studio behavior. Executable plugins require a future documented API and security model.

See the [Plugin Development Guide](docs/PLUGIN_DEVELOPMENT.md) for the manifest format, installation instructions, built-in utility development, and current runtime limitations.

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

### Idea Vault

Capture, organize, and develop ideas in a dedicated workspace. Idea Vault opens on Overview and keeps its navigation sidebar available while you work.

- Browse the Overview, All Ideas, Collections, Mind Maps, and Archive sections.
- View and edit ideas in a split layout, with the idea library alongside the editor.
- Search ideas and manage their titles, descriptions, tags, status, and collection assignment.
- Create and organize collections.
- Archive ideas and restore them later, or permanently delete archived items.
- Continue using the existing mind-mapping tools under **Idea Vault → Mind Maps**.
- Keep idea and collection records in the local SQLite resource store.

The Mind Maps section preserves the existing mapping workflow:

- Create root ideas, child branches, and sibling branches.
- Add cross-links between selected nodes.
- Edit node details and colors.
- Collapse and expand branches.
- Switch between horizontal and vertical tree layouts.
- Search nodes and rearrange the map.
- Undo and redo changes.
- Save documents locally and export maps as PNG images.

**Advanced Mode** continues to expose additional mind-map actions such as expand-all, selected-branch collapse, rearrangement, and fit-canvas.

### Notes Studio

Write and format notes in the built-in editor.

- Create and save notes locally.
- Format text with bold, italic, underline, headings, and bullet lists.
- Use the editing toolbar for common formatting actions.

**Advanced Mode** adds live word and character counts, find-in-note, and Markdown export.

### Research Studio

Collect and organize useful sources in a local reference library.

- Browse websites inside Flowdesk using the embedded Qt WebEngine browser.
- Use multiple browser tabs, an address bar, back/forward navigation, reload, and Google as the default home page.
- Switch to **Browser Focus** to hide surrounding workspace panels and give the embedded browser substantially more room; exit focus mode to restore the full Research Studio layout.
- Open saved sources inside Research Studio by selecting them from the library.
- Save the current browser page into the source library with its page title and address.
- Keep your own notes alongside each source.
- Search saved sources by title, URL, or notes.
- Keep source records in the local SQLite database. Browser cookies, cache, and site storage use an ephemeral profile and are not retained between Flowdesk sessions.
- Choose where downloaded files are saved through the normal Save dialog.

Richer source capture, deterministic local summaries, and deeper connections between Research, Idea Vault, Notes, and Flowchart remain planned work.

## Standard and Advanced modes

Flowdesk has a global mode switch shared by all four Studios.

- **Standard Mode** keeps the workspace focused on everyday editing.
- **Advanced Mode** reveals additional tools in Studios that provide an advanced tool panel.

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
│   └── research.json
├── assets/
└── extensions/
```

The archive implementation in `flowdesk/project_format/` includes ZIP reading and writing, manifest validation, SHA-256 integrity checks, archive path and size checks, and temporary-file replacement during saves.

**Integration status:** the archive implementation has automated test coverage for archive round-tripping, embedded assets, integrity checks, and rejection of invalid archives. The complete user-facing `.flowdesk` workflow, including reliable data integration across all four Studios, still requires end-to-end application testing before V1.

**Compatibility:** older `.flowdesk` projects containing `workspace/pseudocode.json` remain readable. New projects use `workspace/research.json`.

**Important distinction:** `.fdflow` is the standalone Flowchart diagram format. `.flowdesk` is the whole-workspace project container. They are separate formats and are not interchangeable.

## V1 release goals

The first stable release aims to deliver:

1. Four coherent, usable Studios: Flowchart, Idea Vault, Notes, and Research.
2. Consistent Standard and Advanced modes with working tools.
3. A complete and dependable native `.flowdesk` project workflow.
4. Clear document handling, export options, and safe error handling.
5. Verified settings persistence and project-data integrity.
6. A dependable Windows launch and packaging experience.
7. Documentation that matches the shipped application.

V1 is focused on a local desktop workflow. Cloud synchronization, real-time collaboration, user accounts, AI features, and team management are outside its current scope.

## Roadmap

This roadmap describes Flowdesk's planned direction. It is a planning document, not a promise of fixed release dates. Priorities and sequencing may change as features are researched, implemented, and tested.

The guiding priority is to build a dependable, connected local workspace before expanding into optional ecosystems or services. Roadmap items are plans unless they are separately identified as implemented elsewhere in this README or the changelog.

### Phase 1: Core workspace and Idea Vault

**Implemented in the current development line**

- Added Overview as the default landing page for the workspace and Idea Vault.
- Replaced Pseudocode Studio navigation with Research Studio.
- Added the in-app browser and local source library to Research Studio.
- Replaced the standalone Mind Map Studio navigation entry with **Idea Vault**.
- Added Idea Vault sections for Overview, All Ideas, Collections, Mind Maps, and Archive.
- Added a split-view idea editor, search, tags, status, collection assignment, and archive management.
- Preserved the existing mind-mapping experience under Idea Vault → Mind Maps.

**Next direction:** connect research, ideas, notes, and diagrams more naturally while keeping each Studio focused and the core workflow local-first.

### Phase 2: Flowchart Studio refinement

**Core editing experience**

Continue improving Flowchart Studio as a capable visual editor.

- Expand the Shape Library with organized categories, search, useful previews, favorites, and recently used shapes.
- Keep a compact set of common shapes available by default, with an expanded library for discovering more.
- Support direct drag-and-drop from both library views, with a clear cursor-following preview and drop indication.
- Refine the main editing toolbar and keep common editing actions easy to reach.
- Improve selection, movement, alignment, connectors, canvas navigation, and editing feedback.
- Continue strengthening undo/redo, keyboard support, and diagram validation.
- Keep the editor responsive and consistent as diagrams become more complex.

New editing capabilities should be researched, implemented in manageable steps, and tested before being considered complete.

### Phase 3: Native .flowdesk project workflow

**Dedicated format and integration milestone**

Develop the native Flowdesk File Format (FFX) as a dependable container for complete workspace projects.

- Complete the user-facing project creation, opening, saving, and reopening workflow.
- Integrate project data with the intended Studios and connected-workflow model.
- Verify that documents, source references, metadata, and supported assets survive round-trips.
- Test invalid, damaged, incomplete, and incompatible project files.
- Strengthen validation, integrity checks, and recovery behavior.
- Document the format and define how future versions will preserve compatibility with existing projects.

The native .flowdesk project container is distinct from standalone Flowchart diagram files (.fdflow). Changes to either format must preserve that distinction.

### Phase 4: V1 stability and release readiness

**Before the first stable release**

- Verify the core workflows across Overview, Research, Idea Vault, Notes, and Flowchart.
- Test cross-Studio navigation and data hand-offs, not just each Studio in isolation.
- Fix release-blocking bugs and improve error handling.
- Verify settings persistence, project-data integrity, and safe file handling.
- Keep automated tests and GitHub Actions CI passing.
- Complete regression testing across common user workflows.
- Validate Windows launch, packaging, and installation behavior.
- Review documentation, screenshots, and the changelog against the actual shipped application.

V1 should prioritize a coherent, reliable desktop experience over a large feature count.

### Phase 5: Maintenance and product quality

**After the first stable release**

- Address bugs and usability issues reported through real-world use.
- Improve consistency and accessibility across the workspace.
- Review performance, reliability, and Windows compatibility as dependencies evolve.
- Improve diagnostics, documentation, and recovery guidance.
- Preserve project and document compatibility as formats and Studios develop.

### Phase 6: Plugin architecture and developer ecosystem

**Initial plugin management is implemented; executable extensions remain future work.**

The current Plugins settings page can discover and install third-party plugin metadata from validated `plugin.json` manifests. It also includes three first-party local utilities: Workspace Backup, Workspace Inspector, and Data Exporter.

Current third-party plugins are metadata-only. Flowdesk does not load or execute their code, register commands, or extend Studio behavior.

Next steps:

- Define a documented Python plugin API, lifecycle, and compatibility policy.
- Design versioning, dependency handling, validation, and clear installation information.
- Evaluate isolation and security before allowing third-party code to run. Python plugins would otherwise run with the permissions of the Flowdesk process; a permission list alone is not a security sandbox.
- Expand plugin management carefully, including update, disable, and removal workflows.
- Consider independent plugin repositories and an optional community catalog.
- Provide developer templates, API references, and troubleshooting documentation.

See the [Plugin Development Guide](docs/PLUGIN_DEVELOPMENT.md) for the currently supported manifest format and development boundaries.

### Priorities and scope

Flowdesk will prioritize, in order:

1. A connected and understandable core workspace.
2. Reliable Studio experiences and cross-Studio workflows.
3. A safe, dependable native project format.
4. V1 testing, packaging, and documentation.
5. Maintenance and carefully evaluated extensibility.

The core application is intended to remain local-first and usable offline. Research summaries are planned as deterministic, local functionality, not as a dependency on AI services or cloud processing. Cloud synchronization, real-time collaboration, user accounts, and team management are not part of the current product direction.

No dates are committed to future phases.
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
| Embedded browser | Qt WebEngine (PySide6-WebEngine) |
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
