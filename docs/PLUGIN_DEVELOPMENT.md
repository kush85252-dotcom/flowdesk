# Flowdesk Plugin Development Guide

This guide documents the plugin-related features available in Flowdesk 1.2, explains how to prepare and install a plugin manifest, describes the first-party built-in utilities, and sets out the current development boundaries.

It is important to distinguish two different things in the current implementation:

- **Installable third-party plugins** are discovered and installed as folders containing a validated `plugin.json` manifest. Their metadata is displayed in Settings. Their Python code is **not executed**.
- **Built-in utilities** are trusted features shipped as part of Flowdesk itself. They are implemented in the application and exposed through **Settings → Plugins**.

These are not interchangeable systems. A third-party plugin cannot currently add a button, register a command, modify a Studio, or call an internal Flowdesk service.

> [!IMPORTANT]
> Flowdesk 1.2 does not yet provide an executable third-party plugin API. Do not assume that adding `main.py`, an `entrypoint`, hooks, or a class to a plugin folder will make it run. The current manager reads metadata only. Executable extensions will require a separately designed API, compatibility policy, and security model.

## Table of contents

- [1. Current capabilities](#1-current-capabilities)
- [2. Plugin system terminology](#2-plugin-system-terminology)
- [3. Third-party plugin folder structure](#3-third-party-plugin-folder-structure)
- [4. The plugin.json manifest](#4-the-pluginjson-manifest)
- [5. Plugin ID rules](#5-plugin-id-rules)
- [6. Install a plugin](#6-install-a-plugin)
- [7. Where plugins are stored](#7-where-plugins-are-stored)
- [8. Discovery and validation behavior](#8-discovery-and-validation-behavior)
- [9. Manage installed plugins](#9-manage-installed-plugins)
- [10. Built-in utilities](#10-built-in-utilities)
- [11. Add a built-in utility as a contributor](#11-add-a-built-in-utility-as-a-contributor)
- [12. Testing plugin-related changes](#12-testing-plugin-related-changes)
- [13. Troubleshooting](#13-troubleshooting)
- [14. Security and trust](#14-security-and-trust)
- [15. Future executable plugin architecture](#15-future-executable-plugin-architecture)
- [16. Quick reference](#16-quick-reference)

---

## 1. Current capabilities

The Plugins page is available from **Settings → Plugins**.

| Capability | Available in Flowdesk 1.2? | Details |
|---|---:|---|
| Discover plugin folders | Yes | Scans the user's plugins directory for valid manifests. |
| Validate plugin metadata | Yes | Checks the required fields and plugin ID syntax. |
| Install a plugin folder | Yes | Copies a selected folder into the user's plugins directory. |
| Display installed plugin information | Yes | Shows name, description, version, and ID. |
| Refresh the plugin list | Yes | Runs discovery again. |
| Open the plugins directory | Yes | Opens the per-user directory in the operating system's file manager. |
| Run built-in utilities | Yes | Provides backup, inspection, and JSON export actions. |
| Execute third-party Python code | **No** | The manager never imports or executes plugin code. |
| Register third-party commands or UI | **No** | There is no public command, menu, or Studio extension API yet. |
| Enable, disable, update, or uninstall third-party plugins in the UI | **No** | These lifecycle controls are not part of the current manager. |
| Download plugins from an online catalog | **No** | Installation currently starts with a folder selected by the user. |

The plugin manager is intentionally small at this stage. Its current purpose is to establish a validated metadata and installation foundation without silently executing downloaded code.

## 2. Plugin system terminology

### Third-party plugin

A folder prepared by an external developer or by a Flowdesk user. In the current release, Flowdesk recognizes the folder only when it contains a valid root-level `plugin.json` file.

A plugin folder may contain additional files, but Flowdesk does not load those files as executable extensions.

### Manifest

The `plugin.json` file is the metadata document that identifies a plugin. It provides the plugin ID, display name, version label, and description.

### Plugin ID

A stable identifier used to distinguish one plugin from another. It is not the same thing as the folder name or display name.

### Built-in utility

A first-party action implemented directly in Flowdesk. Built-in utilities are displayed separately from the installed third-party plugin list.

### Plugin directory

The per-user application-data directory in which installed third-party plugin folders are stored.

## 3. Third-party plugin folder structure

The smallest valid plugin folder is:

```text
hello-world/
└── plugin.json
```

The folder name is not used as the plugin's identity. The `id` inside `plugin.json` is the identity used for duplicate detection.

For example, this is also a valid folder layout:

```text
my-tools/
├── plugin.json
├── README.md
├── LICENSE
└── assets/
    └── icon.png
```

The extra files are not interpreted by Flowdesk 1.2. They can be useful for documenting or distributing your work, but they do not create runtime functionality.

Do not add executable files under the assumption that Flowdesk will run them:

```text
example-plugin/
├── plugin.json
└── main.py       # Not loaded or executed by Flowdesk 1.2
```

A future plugin API may define a specific package layout. Until that API is published, avoid treating an unofficial folder convention as a supported extension interface.

## 4. The plugin.json manifest

Create a UTF-8 text file named exactly `plugin.json` in the top level of your plugin folder.

### Minimal valid manifest

```json
{
  "id": "example.hello-world",
  "name": "Hello World",
  "version": "1.0.0",
  "description": "A sample Flowdesk plugin manifest."
}
```

### Required fields

| Field | Type | Required | Purpose |
|---|---|---:|---|
| `id` | String | Yes | Unique plugin identifier used for duplicate detection. |
| `name` | String | Yes | Human-readable name shown in Settings. |
| `version` | String | Yes | Version label displayed by the manager. |
| `description` | String | Yes | Short explanation displayed beneath the name. |

All four fields must contain non-empty strings. Values are trimmed when metadata is returned for display.

The current implementation does not parse or enforce semantic versioning. A value such as `1.0.0` is a useful convention, but the manager treats the version as a non-empty string rather than comparing version components.

### Manifest requirements

- The file must be named `plugin.json`.
- It must be directly inside the plugin folder.
- It must be readable as UTF-8.
- It must contain valid JSON.
- The top-level JSON value must be an object, not an array or a string.
- The four required fields must be present and non-empty strings.
- The `id` must match the allowed ID pattern described below.
- The ID must not already belong to another discovered plugin.

### Optional fields

You may include additional JSON properties for your own documentation or distribution workflow, but Flowdesk 1.2 ignores them. They are not a supported API.

For example, adding an `author`, `homepage`, `license`, `entrypoint`, or `permissions` property does not cause Flowdesk to display or enforce that property.

Do not rely on optional fields until a future manifest specification explicitly documents them.

## 5. Plugin ID rules

The current plugin manager validates IDs using this pattern:

```text
[a-zA-Z0-9][a-zA-Z0-9._-]*
```

In practical terms:

- The first character must be an ASCII letter or number.
- Later characters may be ASCII letters, numbers, dots, underscores, or hyphens.
- Spaces are not allowed.
- The ID cannot be empty.
- The current duplicate check is case-sensitive.

Examples:

| ID | Valid? | Reason |
|---|---:|---|
| `example.hello-world` | Yes | Uses permitted characters. |
| `my_plugin_2` | Yes | Underscores and numbers are permitted. |
| `Flowdesk.Utility` | Yes | Uppercase letters are permitted. |
| `2d-tools` | Yes | An ID may start with a number. |
| `my plugin` | No | Contains a space. |
| `.hidden-plugin` | No | Starts with a dot. |
| `-sample` | No | Starts with a hyphen. |
| `sample/plugin` | No | Contains a slash. |

Choose an ID that is stable and specific. Avoid changing it just because the display name changes. The ID is the value the current manager uses to detect duplicates.

## 6. Install a plugin

Flowdesk 1.2 installs a plugin by copying a folder selected by the user. It does not download a plugin from a URL or a central marketplace.

### Install through Settings

1. Prepare a folder containing a valid root-level `plugin.json`.
2. Start Flowdesk.
3. Open **Settings**.
4. Select **Plugins** in the Settings categories.
5. Select **Locate Plugin**.
6. Choose the plugin folder itself, not the `plugin.json` file.
7. Flowdesk validates the manifest and copies the folder into the per-user plugins directory.
8. When installation succeeds, the manager displays a confirmation.
9. Check the installed plugin list. Use **Refresh** if the list does not immediately reflect the change.

The selected source folder is copied. The original folder is not moved or deleted.

### Install by copying a folder manually

You can also use **Open Plugins Folder** in Settings.

1. Open **Settings → Plugins**.
2. Select **Open Plugins Folder**.
3. Copy your complete plugin folder into the directory that opens.
4. Make sure `plugin.json` is directly inside that folder.
5. Return to Flowdesk.
6. Select **Refresh**.

Manual copying bypasses the install button's validation step at copy time, but it does not bypass discovery validation. Invalid folders are still ignored when the manager scans the directory.

### What the installer checks

The installer checks that:

- The selected path is a directory.
- The selected directory itself is not a symbolic link.
- A readable root-level `plugin.json` exists.
- The manifest contains a JSON object.
- The four required fields are valid non-empty strings.
- The plugin ID matches the allowed pattern.
- No currently discovered plugin has the same ID.
- The destination folder does not already exist.

The installer then copies the folder. If the copy operation fails, it attempts to remove the incomplete destination folder before reporting the error.

### Destination folder naming

The installer normally uses the selected source folder's name for the destination folder.

If that destination name is already taken, it tries the plugin ID as the destination folder name. If that path is also taken, installation is rejected with a folder-exists error.

The folder name does not replace or override the manifest ID.

## 7. Where plugins are stored

By default, Flowdesk uses Qt's per-user `AppDataLocation` and creates a `plugins` directory inside it.

If Qt does not provide an application-data location, the manager falls back to:

```text
~/.flowdesk/plugins
```

The exact location depends on the operating system and Qt's application identity configuration. Use **Settings → Plugins → Open Plugins Folder** to open the actual directory used by your running installation. This is more reliable than guessing a Windows path.

The manager creates the directory when discovery runs if it does not already exist.

### Installed folder example

```text
plugins/
├── hello-world/
│   └── plugin.json
└── workspace-helper/
    ├── plugin.json
    └── README.md
```

Each immediate child directory is considered as a possible plugin folder. The manager does not recursively search arbitrary nested directories for manifests.

## 8. Discovery and validation behavior

When the plugin list is refreshed, Flowdesk scans the immediate child entries of the plugins directory.

The current discovery process behaves as follows:

1. It creates the plugins directory if necessary.
2. It reads the immediate entries in a stable, case-insensitive folder-name order.
3. It ignores entries that are not directories.
4. It ignores symbolic-link plugin directories.
5. It looks for a file named `plugin.json` directly inside each directory.
6. It attempts to read and parse that file as UTF-8 JSON.
7. It checks that the top-level value is an object.
8. It validates the required metadata fields and plugin ID.
9. It ignores duplicate IDs after the first valid occurrence in the scan order.
10. It returns the valid metadata for display.

### Invalid manifests

A folder is skipped during discovery if its manifest is missing, unreadable, invalid JSON, not a JSON object, incomplete, or contains an invalid ID.

The discovery process is designed to continue scanning other folders when one plugin is invalid. An invalid plugin should not prevent unrelated valid plugin folders from appearing.

### Duplicate IDs

Duplicate detection uses the manifest ID, not the folder name.

If multiple folders contain the same ID, only the first valid occurrence in the sorted scan order is returned. The installer also refuses to install an ID that is already discovered.

For predictable results, give every plugin a unique ID and remove manually copied duplicates.

### Metadata returned by discovery

The manager returns a dictionary containing these values:

| Key | Meaning |
|---|---|
| `id` | Validated plugin ID. |
| `name` | Trimmed display name. |
| `version` | Trimmed version string. |
| `description` | Trimmed description. |
| `path` | Filesystem path to the installed plugin folder. |

This is an internal discovery result, not a public third-party runtime API. External plugin code is not given this object by Flowdesk.

## 9. Manage installed plugins

The current Settings page provides three controls for third-party plugin folders.

### Locate Plugin

Opens a directory picker. Select a plugin folder to validate and copy it into the installed plugins directory.

### Open Plugins Folder

Creates the directory if necessary and opens it in the operating system's file manager.

You can use this to inspect installed folders, read their documentation, or manually remove a folder.

### Refresh

Runs plugin discovery again and updates the installed plugin count and metadata cards.

### Current lifecycle limitations

The Settings page does not currently provide dedicated controls to:

- Enable or disable a plugin.
- Update a plugin in place.
- Uninstall a plugin.
- Resolve plugin dependencies.
- Check plugin compatibility.
- Browse an online catalog.
- Execute plugin code.

To remove a metadata-only plugin, close Flowdesk if the folder is in use, open the plugins directory, and remove that plugin's folder. Reopen or refresh the Plugins page to update the list.

There is no automatic update mechanism. To replace a plugin manually, ensure the old folder is removed and the new folder has a valid, unique ID.

## 10. Built-in utilities

The **BUILT-IN PLUGINS** section in Settings contains three first-party utilities:

1. Workspace Backup
2. Workspace Inspector
3. Data Exporter

These actions are implemented by `BuiltinPluginService` in `flowdesk/builtin_plugins.py`. They are not loaded from plugin folders. The Settings page creates the service and calls its methods directly.

### 10.1 Workspace Backup

**Purpose:** Create a local backup of the Flowdesk SQLite database and, when available, the settings file.

**User workflow:**

1. Open **Settings → Plugins**.
2. Find **Workspace Backup**.
3. Select **Back up**.
4. Choose a destination directory.
5. Flowdesk creates a timestamped backup directory inside the chosen destination.
6. A success dialog lists the files created.

**Backup layout:**

```text
chosen-destination/
└── flowdesk-backup-YYYYMMDD-HHMMSS/
    ├── flowdesk.sqlite3
    └── settings.json
```

The settings file is included only when the settings object exposes a path and that path points to an existing file.

**Implementation details:**

- The database is backed up using SQLite's online backup API.
- The backup is written to a separate SQLite database file.
- The settings file is copied with file metadata preserved when it exists.
- The operation returns the list of files created.

The backup utility does not currently create a full copy of every file on the computer. It backs up the Flowdesk database and the settings file described above. Keep additional copies of any external files that your workflow depends on.

### 10.2 Workspace Inspector

**Purpose:** Display a compact report of the records stored in the workspace database.

**User workflow:**

1. Open **Settings → Plugins**.
2. Find **Workspace Inspector**.
3. Select **Inspect**.
4. Read the report shown in the information dialog.

The current report contains:

- A count of resources grouped by their stored `resource_type`.
- A total count of rows in `resource_links`.

The underlying service method is `inspect_workspace()`. It returns a structure equivalent to:

```python
{
    "resource_counts": {
        "note": 4,
        "idea": 7
    },
    "link_count": 3
}
```

The values above are illustrative only. Actual counts depend on the current workspace database.

If there are no resources, the Settings page displays a message indicating that no saved resources exist yet.

### 10.3 Data Exporter

**Purpose:** Export workspace resources and their relationships to a JSON file.

**User workflow:**

1. Open **Settings → Plugins**.
2. Find **Data Exporter**.
3. Select **Export JSON**.
4. Choose a destination file in the Save dialog.
5. Flowdesk writes the JSON export and displays the resulting path.

The export contains a format identifier, a format version, resource records, and relationship records.

**Export structure:**

```json
{
  "format": "flowdesk-workspace-export",
  "version": 1,
  "resources": [
    {
      "id": "example-resource-id",
      "resource_type": "note",
      "title": "Example note",
      "content": "Example content",
      "created_at": "timestamp",
      "updated_at": "timestamp"
    }
  ],
  "links": [
    {
      "source_id": "example-resource-id",
      "target_id": "another-resource-id",
      "relationship": "related",
      "created_at": "timestamp"
    }
  ]
}
```

The example values are placeholders, not guaranteed database contents.

**Resource fields exported:**

- `id`
- `resource_type`
- `title`
- `content`
- `created_at`
- `updated_at`

**Relationship fields exported:**

- `source_id`
- `target_id`
- `relationship`
- `created_at`

The exporter reads from the database and writes a JSON file. It does not modify or delete the source records.

The current export is a data export, not a complete native Flowdesk project backup. Use Workspace Backup when you need the SQLite database and settings file copied.

## 11. Add a built-in utility as a contributor

Built-in utilities are part of Flowdesk's trusted application code. Adding one is different from creating a third-party plugin folder.

Before implementing a new utility, make sure it provides a distinct action. Do not simply rename an existing Studio and call it a plugin.

### Relevant source files

| File | Responsibility |
|---|---|
| `flowdesk/builtin_plugins.py` | Implements the first-party utility service methods. |
| `flowdesk/settings_page.py` | Builds the Plugins page and connects utility buttons to handlers. |
| `tests/test_plugin_manager.py` | Contains tests for plugin discovery and current built-in utility behavior. |

### Recommended implementation process

1. **Define one clear job.** Describe what the utility does, what data it reads, and whether it writes files or changes the workspace.
2. **Choose the correct layer.** Put reusable data operations in `BuiltinPluginService`. Keep Qt dialogs and button handling in `SettingsPage`.
3. **Keep operations focused.** A service method should perform the operation and return useful data or a resulting path. It should not create its own Settings-page widgets.
4. **Use the existing database interface.** Follow the established `Database` connection pattern instead of opening a second, unrelated database.
5. **Handle cancellation.** If the user closes a file or directory dialog, return without treating cancellation as an error.
6. **Handle failures.** Catch expected filesystem and validation errors in the UI handler and show a useful message. Do not silently report success.
7. **Add a distinct UI card.** Add a clear title, short description, and action button in the Built-in Plugins section of `SettingsPage._add_plugins_page`.
8. **Connect the action.** Add a handler on `SettingsPage` that validates required application services, gathers any destination from the user, calls the service, and reports the result.
9. **Write tests.** Test the service behavior using a temporary directory and a temporary database where possible.
10. **Run checks.** Execute the relevant tests and the project's broader test and compile checks before opening a pull request.
11. **Update documentation.** Explain the utility's purpose, data behavior, limitations, and any files it creates.

### Service design example

The following is a conceptual example of the existing separation of responsibilities. It is not a new third-party plugin API.

```python
class BuiltinPluginService:
    def __init__(self, database, settings):
        self.database = database
        self.settings = settings

    def perform_local_action(self):
        # Read or update workspace data through the existing database API.
        # Return a result that the Settings page can present to the user.
        return {"success": True}
```

The Settings page should own user interaction. For example, it can show a file dialog, call the service method after the user selects a destination, and display a success or error dialog.

### Testing expectations

A good test should verify observable behavior, not just that a method can be called.

For a file-producing utility, consider checking:

- The expected file or directory is created.
- The output can be read back.
- The output contains the expected data.
- Existing workspace data is not unexpectedly changed.
- Cancellation and invalid destinations are handled by the UI layer.
- Failure does not leave misleading partial output.

For a database-reporting utility, consider checking:

- Empty databases.
- Multiple resource types.
- Multiple links.
- Correct totals.
- Database errors.

## 12. Testing plugin-related changes

The repository includes plugin-manager and built-in utility tests in `tests/test_plugin_manager.py`.

From the repository root, run:

```powershell
python -m unittest tests.test_plugin_manager -v
```

Run the full test suite with the project's normal test command. If the project is using unittest discovery, use:

```powershell
python -m unittest discover -s tests -v
```

Run a Python compile check for the affected package:

```powershell
python -m compileall flowdesk
```

Use the same Python environment and dependency setup as the rest of the project.

### Existing test coverage

The current plugin-related tests cover:

- Discovering a valid plugin manifest.
- Ignoring folders without a manifest.
- Ignoring invalid JSON and incomplete manifests.
- Ignoring duplicate plugin IDs after the first discovered occurrence.
- Installing a valid plugin folder.
- Rejecting a selected folder without a manifest.
- Creating the plugins directory when it does not exist.
- Counting workspace records and links.
- Exporting workspace records to JSON.

When changing validation or installation behavior, add tests for the new behavior. In particular, malformed field types, invalid IDs, duplicate installation, symbolic-link paths, and copy failures are useful cases to cover.

## 13. Troubleshooting

### The plugin does not appear in Settings

Check the following:

1. Is the folder directly inside the directory opened by **Open Plugins Folder**?
2. Is the manifest named exactly `plugin.json`?
3. Is `plugin.json` directly inside the plugin folder?
4. Is the file valid UTF-8 JSON?
5. Is the top-level JSON value an object?
6. Are `id`, `name`, `version`, and `description` all non-empty strings?
7. Does the ID follow the allowed character pattern?
8. Is another installed folder already using the same ID?
9. Did you select **Refresh** after copying the folder?

Remember that the manager does not search recursively. A layout such as `plugin-folder/package/plugin.json` will not be discovered.

### The installer says the manifest is missing

Select the folder that directly contains `plugin.json`. Do not select the parent directory containing several plugin folders, and do not select the JSON file itself.

### The installer says the plugin ID is invalid

Check that the ID starts with a letter or number and contains only letters, numbers, dots, underscores, and hyphens. Remove spaces and path separators.

### The installer reports a duplicate ID

Another discovered plugin already uses that exact ID. Choose a different stable ID or remove the existing plugin folder if it is no longer needed.

### The installer reports that a destination folder exists

The manager first tries the selected folder name and then the plugin ID as a fallback. Check the plugins directory for an existing folder with either name. Do not delete a folder until you have confirmed that it is safe to remove.

### The plugin appears, but nothing happens when I expect it to run

That is expected in Flowdesk 1.2. Third-party plugin installation currently registers metadata for display only. Python files, entrypoints, commands, and custom UI are not executed or loaded.

### The built-in utility says the database is unavailable

The Settings page needs a connected workspace database for backup, inspection, and export. Confirm that the application was started normally and that its database initialization completed.

### The backup does not contain settings.json

The settings file is copied only when the settings object exposes an existing file path. The database backup can still be created without that optional file.

### The export file is not a full project

Data Exporter exports the resource and relationship records currently selected by its SQL queries. It does not package the complete database, settings, browser profile, or arbitrary external assets. Use Workspace Backup for the database and settings copy.

## 14. Security and trust

The current metadata-only design reduces the risk of installing a folder that Flowdesk immediately executes. The plugin manager does not import Python modules or invoke plugin entrypoints.

However, this does not mean that every plugin folder is inherently safe.

- A plugin folder may contain files that are unsafe to open or run manually.
- Installing a folder copies its contents into the Flowdesk plugins directory.
- A future executable plugin system would run code with meaningful access to the user's files and application process unless stronger isolation is designed.
- A manifest field claiming that a plugin is safe or requesting limited permissions would not itself enforce those permissions.

Only install folders from sources you trust. Do not manually run unknown scripts just because their folder appears in the Plugins list.

### Requirements before executable plugins can ship

A future runtime should not be enabled until the project has designed and documented:

- A stable public API and supported extension points.
- Plugin API and application version compatibility rules.
- A defined plugin lifecycle and error-handling strategy.
- Dependency and package management behavior.
- Clear installation, update, disable, and removal behavior.
- A realistic threat model and trust model.
- A decision about isolation. A permissions list is not a sandbox.
- A policy for access to workspace data, files, network connections, and application services.
- Tests for malformed packages, failures, and incompatible plugins.

## 15. Future executable plugin architecture

Executable third-party plugins are a possible future direction, not a feature available in Flowdesk 1.2.

Before implementation, the project should decide which extension points are genuinely useful. Possible areas for research include:

- Adding explicitly supported commands.
- Providing controlled actions to selected Studios.
- Registering menu or toolbar actions through a documented interface.
- Defining settings that belong to an individual plugin.
- Declaring plugin compatibility and dependencies.
- Providing a predictable activation and shutdown lifecycle.

These are design topics only. None of these extension points should be assumed to exist today.

A future API should be introduced with versioned documentation and working examples at the same time as the implementation. Until then, third-party plugin authors should distribute valid metadata folders and describe their intended functionality honestly.

## 16. Quick reference

### Third-party plugin checklist

- [ ] Create a separate folder for the plugin.
- [ ] Add a root-level `plugin.json`.
- [ ] Include non-empty string values for `id`, `name`, `version`, and `description`.
- [ ] Use a valid, unique plugin ID.
- [ ] Save the manifest as UTF-8 JSON.
- [ ] Open **Settings → Plugins → Locate Plugin**.
- [ ] Select the plugin folder.
- [ ] Confirm that its metadata appears in the installed list.
- [ ] Remember that third-party code is not executed in Flowdesk 1.2.

### Built-in utility checklist for contributors

- [ ] Put reusable local operations in `BuiltinPluginService`.
- [ ] Keep dialogs and button callbacks in `SettingsPage`.
- [ ] Use the existing database connection API.
- [ ] Handle cancellation and expected errors.
- [ ] Add a distinct built-in utility card and action.
- [ ] Add automated tests.
- [ ] Run the plugin tests and full test suite.
- [ ] Update this guide if user-visible behavior changes.

---

**Documentation status:** This guide describes the plugin manager and built-in utilities implemented in Flowdesk 1.2. If the implementation changes, update this document so that supported behavior, limitations, and examples remain accurate.
