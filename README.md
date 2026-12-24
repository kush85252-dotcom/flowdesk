# Flowdesk

**Think. Plan. Build.**

Flowdesk is a local-first Windows desktop workspace for visual thinking, planning, note-taking, and research. It brings four connected Studios into one PySide6 application: **Flowchart, Idea Vault, Notes, and Research**.

## Project status

**Current development version: 2.0**

Flowdesk 2.0 is a major workspace redesign. It moves beyond four separate tools toward one connected workspace, with shared resources, cross-Studio links, automatic version recovery, and a redesigned desktop experience.

> **Development build:** V2 is actively being developed. Features described here reflect the current implementation; this is not a claim that Flowdesk 2.0 has been released as a stable version.

## What's new in V2

- **Redesigned desktop workspace:** a refreshed application shell, clearer Studio navigation, a global search entry point, and a unified visual system.
- **Distinct Studio identities:** each Studio has its own visual accent while remaining part of the same workspace.
- **Connected resources:** link related items across Flowchart, Idea Vault, Notes, and Research instead of keeping every Studio's content isolated.
- **Automatic recovery:** resource versions are captured automatically across Studio write paths.
- **Recovery Center:** browse available resource versions and restore an earlier version when needed.
- **Safer deletion:** Flowdesk warns before deleting an idea that has links from other Studios.
- **More capable writing:** Notes supports switching between Markdown and rich-text editing.
- **Workspace-style Studios:** Notes is library-first, Idea Vault has a five-lane visual overview, and canvas-based workspaces use focusable panels.

## The four Studios

### Flowchart

Create and edit diagrams in a dedicated visual canvas.

- Work with a searchable palette of common flowchart symbols.
- Add, move, select, resize, duplicate, and delete shapes.
- Connect shapes and keep connectors attached as diagrams change.
- Use straight, elbow, or curved connectors and add labels.
- Zoom, fit the canvas, toggle the grid, and undo or redo edits.
- Save standalone diagrams as JSON-based `.fdflow` files or JSON files, and export diagrams as PNG.
- Use the shared workspace resource system to connect diagrams with related work in other Studios.

### Idea Vault

Capture, organize, and develop ideas in a visual workspace.

- Use the five-lane Overview board to scan and organize ideas.
- Browse and manage the idea library, collections, mind maps, and archive.
- Edit idea titles, descriptions, tags, status, and collection assignments.
- Link ideas to related notes, research sources, and diagrams.
- Preserve the existing mind-mapping workflow, including branches, cross-links, layouts, and undo/redo.
- Receive a warning before deleting an idea that other Studio resources link to.

### Notes

A library-first writing workspace for notes and longer-form content.

- Browse and manage notes alongside the active editor.
- Switch between Markdown and rich-text editing modes.
- Connect notes to related ideas, research sources, and diagrams.
- Keep note content in Flowdesk's local resource store.

### Research

Collect and organize sources in a local research workspace.

- Browse websites using the embedded browser.
- Save pages to the local source library with their title and address.
- Add notes to saved sources and search the library.
- Link research sources to related ideas, notes, and diagrams.
- Keep research records in the local resource store.

## Connected workspace

V2 uses a shared local resource model so content can be connected across Studios. Instead of treating a note, idea, research source, or diagram as an isolated document, Flowdesk can maintain links between related resources.

These links make it easier to move between the source of an idea, the notes developed from it, and the diagrams used to explain it. Deletion warnings help prevent accidental removal of an idea that other resources reference.

## Recovery and version history

Flowdesk automatically creates recovery snapshots across supported resource write paths. The Recovery Center provides a user-facing place to inspect available versions and restore earlier resource content.

Restoring a version is designed to avoid creating unnecessary duplicate snapshots. Recovery is local to the workspace and does not require a cloud account.

## Plugins

Flowdesk includes a Plugins page under Settings.

- Discover and install plugin folders through validated `plugin.json` manifests.
- View installed plugin metadata and open the per-user plugins directory.
- Use first-party local utilities: Workspace Backup, Workspace Inspector, and Data Exporter.

**Third-party plugin limitation:** the current manager handles plugin metadata and installation. It does not execute third-party Python code, register commands, or extend Studio behavior. An executable plugin API requires a separately designed lifecycle and security model.

See the [Plugin Development Guide](docs/PLUGIN_DEVELOPMENT.md).

## Local-first by design

- Core workspace data is stored locally.
- No account or cloud service is required for the core workflow.
- Cross-Studio resource links use the shared local resource system.
- Recovery snapshots stay on the device.
- Cloud synchronization, real-time collaboration, and team management are not part of the current V2 scope.

## File formats

- **`.fdflow`** is the standalone Flowchart diagram format.
- **`.flowdesk`** is the intended whole-workspace project container (FFX).

These formats are separate and are not interchangeable. The ZIP-based `.flowdesk` archive foundation includes manifest validation and integrity checks; complete end-to-end project workflows should be treated as unfinished until verified in the running application.

## Screenshots

<img width="1920" height="1044" alt="Flowdesk screenshot" src="https://github.com/user-attachments/assets/6666bf17-8616-4615-8acd-a3de63a165b9" />
<img width="1909" height="1051" alt="Flowdesk screenshot" src="https://github.com/user-attachments/assets/d5262c15-908e-409b-a03b-1c4ce8bcc1b7" />
<img width="1920" height="1048" alt="Flowdesk screenshot" src="https://github.com/user-attachments/assets/25358b8b-a86b-4cee-bc28-d43afdadd058" />

## Run locally

**Requirements:** Python 3.10 or newer and Windows.

```powershell
py -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
python -m pip install -r requirements.txt
python main.py
```

## Technology

| Area | Technology |
|---|---|
| Language | Python |
| Desktop GUI | PySide6 |
| Embedded browser | Qt WebEngine |
| Local data | SQLite |
| Settings | JSON |
| Standalone diagram | JSON / `.fdflow` |
| Whole-workspace container | ZIP + JSON / `.flowdesk` |
| Primary platform | Windows |

## Design principles

- **Local-first:** core work stays on the user's device.
- **Connected:** related resources can link across Studios.
- **Recoverable:** automatic snapshots support restoring earlier work.
- **Modular:** each Studio has a focused purpose and its own visual identity.
- **Honest:** implemented functionality is distinguished from unfinished work.

---

**Flowdesk**  
*Think. Plan. Build.*
