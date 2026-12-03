# Changelog

All notable Flowdesk changes are documented here.

This project is currently in early development. Entries under **Unreleased** describe work in progress and do not represent a stable public release.

## [Unreleased]

### Settings foundation
- Added a versioned JSON settings manager using the application-specific configuration directory.
- Added atomic settings writes, defaults, validation, and preservation of malformed settings files for recovery.
- Added a Settings page with global Standard/Advanced mode, startup Studio selection, session restoration, and settings reset.
- Added persistence for the last open page and main window dimensions.
- Added a global mode switch in the application top bar.

### Studios

#### Added
- Added Mind Map Studio with editable root, child, and sibling nodes.
- Added cross-links between two selected mind-map nodes.
- Added node details, color customization, branch collapse/expand, and horizontal/vertical tree layouts.
- Added mind-map search, undo/redo, local SQLite persistence, and PNG export.
- Connected Notes Studio and Pseudocode Studio to the main navigation so their existing editors are accessible.
- Replaced the previous placeholder workspace navigation with the four V1 Studios: Flowchart, Mind Map, Notes, and Pseudocode.
- Added a Studio quick-jump field to the top bar.

#### Notes
- This is an active-development milestone, not a claim that the complete V1 feature set is finished.
- Advanced Notes organization, Pseudocode interpretation/debugging, and additional diagram/mind-map capabilities remain on the V1 roadmap.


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


## Unreleased

### Added
- Added a global Advanced Mode panel to Flowchart, Mind Map, Notes, and Pseudocode Studios.
- Added Flowchart quick actions for duplication, canvas fitting, grid control, and live selection count.
- Added Mind Map navigation, branch expansion/collapse, rearrangement, and fit-canvas actions.
- Added live word/character statistics, in-note search, and Markdown export to Notes Studio.
- Added configurable indentation, whitespace normalization, and offline block-structure checks to Pseudocode Studio.
- Connected every Studio's advanced panel to the global JSON-backed Advanced Mode setting.
