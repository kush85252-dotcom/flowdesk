# Pre-V1 Code Audit Report

**Audit branch:** `audit/pre-v1-quality-pass`  
**Base:** `main` at `b83abf152ebc358e0aa9cafe42d478464b165e0a`  
**Scope:** Repository inventory of all 24 tracked files, with detailed static review focused on application entry points, persistence, settings, the four active Studios, native project format, tests, and project documentation. This was not a line-by-line verification of every statement in every file.

## Summary

This pass addresses several reliability and malformed-input issues found during static code review. A second diff review also caught and corrected an indentation error and a duplicate unreachable validation statement in the archive reader before this report was finalized. It does not certify Flowdesk as V1-ready. The complete GUI still needs to be exercised on Windows, and the automated tests must be run in a clean environment before merging.

## Changes in this branch

### Fixed

- **SQLite lifecycle:** `Database.connect()` is now a context manager that commits successful work, rolls back failed work, and always closes the connection.
- **Native project archive validation:** validates bounded semantic version syntax and reader compatibility, project UUID and timestamps, complete Studio document indexes, required/optional feature declarations, checksum syntax, encrypted entries, and exact correspondence between archive entries and the manifest checksum index. Corrupt compressed payload errors are normalized to `ProjectFormatError`.
- **Native project writing:** converts invalid JSON document values into a clear `ProjectFormatError`, validates caller-supplied project IDs and project names, and keeps temporary-file cleanup behavior.
- **Mind Map imports:** validates node IDs, parent references, positions, text, collapsed flags, relationships, layout values, cycles, and graph depth before replacing the visible map. Imported graphs are bounded to 1,000 nodes and 200 hierarchy levels.
- **Flowchart imports:** validates node geometry, IDs, shape types, connector endpoints, connector styles, and port values before replacing the visible canvas. Malformed files no longer clear the existing diagram before validation fails.
- **Flowchart duplicate action:** duplicates all selected shapes as a group and preserves connectors when both endpoints are included in the selection.
- **Settings parsing:** rejects non-standard JSON numeric constants and avoids treating booleans as integer settings values.

### Regression tests added

- Native archive tests for invalid versions, UUIDs, malformed checksums, unindexed entries, and non-JSON writer values.
- Flowchart document validation tests for duplicate IDs, non-finite geometry, invalid endpoints, and unsupported connector styles.
- SQLite tests for commit, rollback, and per-connection foreign-key enforcement.

## Findings that remain open

These are not silently represented as fixed:

1. **No full application test run is recorded.** The review was performed against repository source. A clean Windows run, GUI interaction pass, and full automated test run remain required.
2. **Native project workflow integration is incomplete.** The current README correctly states that user-facing New/Open/Save/Save As and complete data integration across all four Studios are still in development. This audit did not implement that missing workflow.
3. **Notes and Pseudocode document discovery is limited.** Their editors load the latest saved item, but do not currently provide a full document library comparable to Mind Map. Users may have difficulty reopening older saved items.
4. **Some existing editors are not active navigation destinations.** Research Center and Code & Text Editor classes exist in source but are not wired as active Studios. This is not a defect in the four-Studio V1 scope, but should be an explicit product decision.
5. **UI behavior remains manually unverified.** Drag-to-connect, multi-selection, undo/redo, mind-map layout, exports, settings reset, and window/session restoration need real interaction testing.
6. **Release packaging is not covered by this pass.** Windows packaging, clean-machine installation, upgrade behavior, and release artifacts need a separate validation pass.

## Verification status

- Repository inventory: all 24 tracked files identified.\n- Detailed source review: focused review completed for the areas listed above; not an exhaustive line-by-line audit of every file.
- Automated tests added: yes.
- Automated tests executed: **not verified in this audit environment**.
- Windows GUI smoke test: **not run**.
- V1 release approval: **not granted by this audit**.

## Suggested pre-merge checks

Run from the repository root in a clean virtual environment:

```powershell
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python -m compileall -q .
python main.py
```

Then manually verify the four Studios, file open/save/export, settings persistence, and recovery from malformed project files using disposable test copies.

## Recommendation

Treat this pull request as a reliability and validation improvement, not as a V1 release sign-off. Merge only after the automated suite and Windows smoke test have been run and reviewed.
