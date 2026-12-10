"""Discover installed Flowdesk plugins from user data storage.

Discovery reads metadata only. It never imports or executes plugin code.
"""
from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

from PySide6.QtCore import QStandardPaths


_PLUGIN_ID_PATTERN = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9._-]*\Z")


class PluginManager:
    """Find plugin folders and return validated manifest metadata."""

    def __init__(self, plugins_dir: Path | str | None = None):
        if plugins_dir is None:
            app_data = QStandardPaths.writableLocation(
                QStandardPaths.StandardLocation.AppDataLocation
            )
            data_dir = Path(app_data) if app_data else Path.home() / ".flowdesk"
            plugins_dir = data_dir / "plugins"

        self.plugins_dir = Path(plugins_dir)

    def discover_plugins(self):
        """Yield metadata for each valid plugin manifest."""

        try:
            self.plugins_dir.mkdir(parents=True, exist_ok=True)
            plugin_dirs = sorted(
                self.plugins_dir.iterdir(),
                key=lambda path: path.name.casefold(),
            )
        except OSError:
            return

        seen_ids = set()

        for plugin_dir in plugin_dirs:
            if not plugin_dir.is_dir() or plugin_dir.is_symlink():
                continue

            manifest_path = plugin_dir / "plugin.json"
            if not manifest_path.is_file():
                continue

            try:
                with manifest_path.open("r", encoding="utf-8") as manifest_file:
                    manifest = json.load(manifest_file)
            except (OSError, UnicodeError, json.JSONDecodeError):
                continue

            if not isinstance(manifest, dict):
                continue

            plugin_id = manifest.get("id")
            name = manifest.get("name")
            version = manifest.get("version")
            description = manifest.get("description")

            if not all(
                isinstance(value, str) and value.strip()
                for value in (plugin_id, name, version, description)
            ):
                continue

            if not _PLUGIN_ID_PATTERN.fullmatch(plugin_id):
                continue

            if plugin_id in seen_ids:
                continue

            seen_ids.add(plugin_id)
            yield {
                "id": plugin_id,
                "name": name.strip(),
                "version": version.strip(),
                "description": description.strip(),
                "path": plugin_dir,
            }

    def get_plugins(self):
        """Return a fresh list of discovered plugin metadata."""
        return list(self.discover_plugins())


    def get_builtin_plugins(self):
        """Return metadata for capabilities bundled with Flowdesk.

        These entries are informational until the plugin runtime API is added.
        """
        return [
            {
                "id": "flowdesk.flowchart-studio",
                "name": "Flowchart Studio",
                "version": "1.1.0",
                "description": "Built-in workspace for creating and editing flowcharts.",
                "builtin": True,
            },
            {
                "id": "flowdesk.idea-vault",
                "name": "Idea Vault",
                "version": "1.1.0",
                "description": "Built-in workspace for organizing ideas and their relationships.",
                "builtin": True,
            },
            {
                "id": "flowdesk.notes-studio",
                "name": "Notes Studio",
                "version": "1.1.0",
                "description": "Built-in workspace for writing and organizing notes.",
                "builtin": True,
            },
            {
                "id": "flowdesk.research-studio",
                "name": "Research Studio",
                "version": "1.1.0",
                "description": "Built-in workspace for browsing and collecting research sources.",
                "builtin": True,
            },
        ]

    def install_plugin_folder(self, source):
        """Copy a valid plugin folder into the user's plugins directory."""
        selected_path = Path(source).expanduser()
        if selected_path.is_symlink():
            raise ValueError("Symbolic-link plugin folders are not supported.")
        source_path = selected_path.resolve()
        if not source_path.is_dir():
            raise ValueError("Select a plugin folder.")

        manifest_path = source_path / "plugin.json"
        try:
            with manifest_path.open("r", encoding="utf-8") as manifest_file:
                manifest = json.load(manifest_file)
        except FileNotFoundError as error:
            raise ValueError("The selected folder does not contain plugin.json.") from error
        except (OSError, UnicodeError, json.JSONDecodeError) as error:
            raise ValueError("The plugin.json manifest could not be read.") from error

        if not isinstance(manifest, dict):
            raise ValueError("The plugin.json manifest must contain a JSON object.")

        plugin_id, name, version, description = (
            manifest.get("id"), manifest.get("name"),
            manifest.get("version"), manifest.get("description")
        )
        if not all(
            isinstance(value, str) and value.strip()
            for value in (plugin_id, name, version, description)
        ) or not _PLUGIN_ID_PATTERN.fullmatch(plugin_id):
            raise ValueError(
                "The manifest needs a valid id, name, version, and description."
            )

        if any(plugin["id"] == plugin_id for plugin in self.get_plugins()):
            raise ValueError(f"A plugin with ID '{plugin_id}' is already installed.")

        self.plugins_dir.mkdir(parents=True, exist_ok=True)
        destination = self.plugins_dir / source_path.name
        if destination.exists():
            destination = self.plugins_dir / plugin_id
        if destination.exists():
            raise ValueError("A folder for this plugin already exists.")

        try:
            shutil.copytree(source_path, destination)
        except OSError:
            if destination.exists():
                shutil.rmtree(destination, ignore_errors=True)
            raise
        return destination

    def get_plugin_count(self):
        return sum(1 for _ in self.discover_plugins())
