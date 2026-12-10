# Building Flowdesk Plugins

This guide explains the plugin support that exists in the current Flowdesk version and how to prepare a plugin folder for discovery.

> **Current limitation:** Flowdesk currently discovers and installs plugin metadata only. It does not import, execute, or call third-party plugin code. A valid plugin folder will appear in **Settings → Plugins**, but it will not add commands or change Studio behavior yet. Do not add an `entrypoint` and expect Flowdesk to run it. A future plugin API will define supported extension points and permissions.

## 1. Create a plugin folder

Create a folder for your plugin. The folder name is for organization; the manifest's `id` is the plugin's unique identifier.

```text
my-flowdesk-plugin/
└── plugin.json
```

The current discovery system requires a `plugin.json` file at the root of the folder.

## 2. Write the manifest

Add this JSON to `plugin.json`:

```json
{
  "id": "example.hello-world",
  "name": "Hello World",
  "version": "1.0.0",
  "description": "A sample Flowdesk plugin manifest."
}
```

Required fields:

| Field | Purpose |
| --- | --- |
| `id` | Unique identifier. Letters, numbers, dots, underscores, and hyphens are allowed. It must start with a letter or number. |
| `name` | Display name shown in Settings. |
| `version` | Version label, such as `1.0.0`. |
| `description` | Short explanation shown in Settings. |

All four values must be non-empty strings. The manifest must be valid UTF-8 JSON containing one JSON object. Plugin IDs are case-sensitive for duplicate detection.

## 3. Validate the folder

Before installing, check that:

- The folder contains `plugin.json` directly inside it.
- The JSON parses correctly.
- All four required fields are present and non-empty.
- The plugin ID uses only the allowed characters.
- No other installed plugin uses the same ID.

Flowdesk skips invalid manifests during discovery. The installer rejects invalid folders and duplicate IDs.

## 4. Install it in Flowdesk

1. Open Flowdesk.
2. Go to **Settings → Plugins**.
3. Select **Locate Plugin**.
4. Choose the folder containing `plugin.json`.
5. Confirm that the plugin appears in the installed plugin list. Use **Refresh** if needed.

You can also open the plugins directory with **Open Plugins Folder** and place a plugin folder there yourself. Flowdesk stores per-user plugins in its application data directory, under `plugins`.

## 5. What happens after installation?

The current plugin manager reads the manifest and displays its metadata:

- Name
- Description
- Version
- Plugin ID

It does not execute Python files, load modules, register menu items, or provide access to the database. A folder containing `main.py` or other code is still metadata-only in this version.

**Security note:** Only install plugin folders from sources you trust. Although the current Flowdesk plugin manager does not execute plugin code, files in a plugin folder may be inspected or opened by you outside Flowdesk.

---

## Developing a first-party built-in utility

The built-in utilities shown in Settings are different from installable third-party plugins. They are trusted features shipped with Flowdesk itself.

To add another first-party utility:

1. Implement its data operation in `flowdesk/builtin_plugins.py` as a method on `BuiltinPluginService`.
2. Keep the operation local and focused. Use the existing `Database` connection API for workspace records.
3. Add a clear action and description to the **Built-in Plugins** section in `SettingsPage._add_plugins_page`.
4. Add a handler in `SettingsPage` that calls the service, handles cancellation, and reports errors or success with a dialog.
5. Add unit tests for the service method in `tests/test_plugin_manager.py` or a dedicated built-in utilities test module.
6. Run the full test suite and compile checks before opening a pull request.

Current first-party examples in `BuiltinPluginService` are:

- `create_backup(destination)`: uses SQLite's backup API and copies the settings file when present.
- `inspect_workspace()`: reports resource counts and link counts.
- `export_json(destination)`: exports workspace resources and relationships as JSON.

Do not label an existing Studio as a plugin. A built-in utility should provide a distinct action or capability.

## Future plugin API

Executable third-party extensions are not supported yet. Before adding runtime loading, Flowdesk needs a documented API, version compatibility rules, permission boundaries, error isolation, and a clear trust model. Until those exist, keep third-party plugin folders metadata-only.
