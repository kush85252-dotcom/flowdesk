# Changelog

All notable changes to Flowdesk are documented here.

Flowdesk is currently in pre-release development. Entries under **Unreleased** describe the current development line and do not represent a stable release.

## [Unreleased]

### Version
- Updated the documented current development version to 1.1.

### Added

#### Workspace and settings
- Added a global Standard/Advanced mode switch shared by all four Studios.
- Added a Settings page with global mode selection, default Studio selection, last-session restoration, workspace preferences, and reset-to-defaults.
- Added a JSON-backed settings manager using the operating system's application configuration directory.
- Added default settings, validation, atomic writes, and preservation of malformed settings files for recovery.
- Added persistence for the last open page and main window dimensions.
- Added a Studio quick-jump field to the top bar.

#### Flowchart Studio
- Added a searchable palette of common flowchart symbols.
- Added directional connection handles and drag-to-connect interactions.
- Added click-based Connect mode as an alternative connection workflow.
- Added connectors that attach to shape outlines and update when connected shapes move or resize.
- Added straight, elbow, and curved connector routing.
- Added connector labels.
- Added shape resizing and fill-color editing in the format inspector.
- Added multi-selection, duplication, deletion, and undo/redo.
- Added canvas zoom, fit-to-diagram, grid controls, and shape search.
- Added standalone diagram save/open support for JSON-based `.fdflow` files and JSON files.
- Added PNG diagram export.

#### Mind Map Studio
- Added editable root, child, and sibling nodes.
- Added cross-links between selected nodes.
- Added node details, color customization, and branch collapse/expand.
- Added horizontal and vertical tree layouts.
- Added node search, rearrangement, and undo/redo.
- Added local SQLite persistence and PNG export.

#### Notes Studio
- Added local note creation and saving.
- Added rich-text formatting for bold, italic, underline, headings, and bullet lists.
- Added live word and character counts, in-note search, and Markdown export in Advanced Mode.

#### Research Studio
- Connected the existing local source library to the main workspace.
- Added source-title, URL, and notes editing with local SQLite persistence.
- Added source search across titles, URLs, and saved notes.
- Added a tabbed in-app browser with address entry, back/forward navigation, reload, and Google as the default home page.
- Added Browser Focus mode to hide surrounding Research Studio panels and maximize the browser workspace, with a toggle to restore the full layout.
- Added saving the current browser page to the local source library.
- Added in-app navigation when opening saved research sources.
- Added download prompts and an ephemeral browser profile that does not retain cookies, cache, or site storage between sessions.
- Added HTTP/HTTPS-only top-level navigation validation.

#### Native project format
- Added the Flowdesk File Format (FFX) archive foundation for the `.flowdesk` extension.
- Added ZIP-based project reading and writing, manifest validation, SHA-256 integrity checks, archive path and size checks, and temporary-file replacement during saves.
- Added the initial workspace document layout for Flowchart, Mind Map, Notes, and Research.

### Improved
- Replaced the previous placeholder workspace navigation with the four core Studios: Flowchart, Mind Map, Notes, and Research.
- Refined Flowchart Studio's layout with a shape palette, central canvas, toolbar, and format inspector.
- Improved Flowchart canvas guidance for the hover-and-drag connection workflow.
- Persisted the selected source connection direction in saved diagrams.
- Connected the supported Studios' Advanced Mode tools to the global settings value.
- Replaced Pseudocode Studio navigation with Research Studio and retained read compatibility for older `.flowdesk` projects.
- Updated the README to reflect the current pre-release status and distinguish the standalone diagram format from the native workspace container.

### Reliability and validation
- Strengthened native project archive validation, including manifest and project metadata checks.
- Added SHA-256 checksum and archive-member consistency validation.
- Added checks for unsafe archive paths, unexpected archive entries, and invalid project data.
- Improved Flowchart and Mind Map document validation before data is applied.
- Improved settings validation and handling of malformed or non-finite JSON values.
- Verified Python compilation with `python -m compileall -q .`.
- Passed 17 automated unit tests covering database behavior, Flowchart document validation, and native project archive validation.
- Manually verified that the application launches and opens a full standalone Flowchart diagram from a `.fdflow` file.

### Format clarification
- `.fdflow` is the standalone Flowchart diagram format.
- `.flowdesk` is the whole-workspace project container (FFX).
- These formats are separate and are not interchangeable.
- The automated project archive tests cover the `.flowdesk` archive implementation. A complete end-to-end `.flowdesk` workflow in the running application still needs verification.

### Remaining V1 work
- Verify complete `.flowdesk` project creation, opening, saving, and data preservation across all four Studios in the running application.
- Test additional project scenarios, including invalid or damaged files and recovery behavior.
- Complete broader Studio workflow and regression testing.
- Finish application polish and validate Windows 10/11 packaging.
- Review documentation against the final shipped behavior before the stable release.
