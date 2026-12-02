# Changelog

All notable Flowdesk changes are documented here.

This project is currently in early development. Entries under **Unreleased** describe work in progress and do not represent a stable public release.

## [Unreleased]

### Flowchart Studio

#### Added
- Added a searchable shape palette with common flowchart symbols.
- Added floating directional connection handles that appear when hovering over or selecting a shape.
- Added drag-to-connect interactions: drag a directional handle from a source shape onto a target shape.
- Added visual highlighting for the connection target while dragging.
- Added connectors that attach to shape outlines instead of shape centers.
- Added automatic connector path updates when connected shapes move or resize.
- Added straight, elbow, and curved connector styles.
- Added connector labels.
- Added shape resizing and fill-color selection in the format inspector.
- Added diagram save/open support using the JSON-based `.fdflow` format and JSON files.
- Added PNG diagram export.
- Added undo and redo using diagram snapshots.
- Added canvas zoom, fit-to-diagram, grid toggle, shape search, duplicate, and delete actions.

#### Improved
- Refined the Flowchart Studio workspace with a shape palette, central canvas, toolbar, and format inspector.
- Improved the canvas guidance to explain the hover-and-drag connection workflow.
- Persisted the selected source connection direction in saved diagrams.
- Kept the click-based Connect mode available as an alternative to drag-to-connect.

### Documentation
- Updated the README to describe the current Flowchart Studio features and project status.
- Added this changelog.

### Not yet implemented
- Fixed connection-point editing.
- Draggable connector waypoints and manual rerouting.
- Completion of Notes Studio, Research Center, Pseudocode Studio, and Code & Text Editor.
- Full V1 testing, packaging, and release preparation.
