# Flowdesk

**Think. Plan. Build.**

Flowdesk is a modular, local-first Windows desktop workspace designed to bring visual thinking, planning, research, documentation, and development into one connected environment.

Instead of separating workflows across multiple applications, Flowdesk connects them through a shared resource-linking system.

## Vision

Create a unified workspace where ideas can move naturally from planning to visual modeling, research, pseudocode, and implementation.

## Core Features

### Flowchart Studio
- Visual flowchart creation.
- Drag-and-drop node editing.
- Decision and process nodes.
- Flowchart validation.
- Step-by-step simulation.
- SVG and PNG export.

### Notes Studio
- Markdown editing.
- Live HTML preview.
- Notebook organization.
- Internal resource links.
- Automatic saving and recovery.

### Research Center
- Organize research sources and URLs.
- Record findings and observations.
- Connect research to other project resources.
- Optional MCP-assisted research with user approval.

### Pseudocode Studio
- Structured pseudocode editing.
- Numbered lines and indentation.
- Comments and annotations.
- Connections to flowcharts and related resources.

### Code & Text Editor
- Multi-tab document editing.
- Code snippet management.
- Plain-text documentation.
- Future syntax-highlighting support.

### Connected Resource System
- UUID-based resource identification.
- Cross-studio relationships.
- Bidirectional linking.
- Shared project context.

## Architecture

Flowdesk uses a modular four-layer architecture:

1. **Presentation Layer:** PySide6 and Qt-based interface.
2. **Resource Linking Layer:** Shared UUID-based relationship engine.
3. **Core Services Layer:** Application logic, database operations, search, autosave, and recovery.
4. **Persistence Layer:** SQLite and local filesystem storage.

## Technology Stack

| Component | Technology |
|---|---|
| Language | Python |
| Desktop GUI | PySide6 |
| Database | SQLite |
| Search | SQLite FTS5 |
| Data Format | JSON, Markdown, `.fd` |
| MCP Integration | FastMCP |
| Platform | Windows x64 |

## Design Principles

- **Local-first:** Core functionality works without cloud services.
- **Modular:** Each studio has a dedicated responsibility.
- **Connected:** Resources can reference and interact with one another.
- **User-controlled:** No silent external data imports or unwanted installations.
- **AI-optional:** AI integrations are optional, never required for core functionality.
- **Extensible:** Designed with future integrations and community extensions in mind.

## Development Roadmap

Development is planned in stages:

- **Phase 1:** Application foundation, local persistence, core studios, and optional MCP integration.
- **Phase 2:** Advanced editing, simulation, and export capabilities.
- **Phase 3:** Plugin ecosystem, extension APIs, and permission-controlled execution.

## Project Status

Flowdesk is under active development.

Features, architecture, and implementation details may change as development progresses.

---

**Flowdesk**

Think. Plan. Build.
