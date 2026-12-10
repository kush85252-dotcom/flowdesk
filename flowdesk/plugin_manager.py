"""Discover installed Flowdesk plugins from user data storage.

Discovery reads metadata only. It never imports or executes plugin code.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from PySide6.QtCore import QStandardPaths


_PLUGIN_ID_PATTERN = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9._-]*\\Z")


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

    def get_plugin_count(self):
        return sum(1 for _ in self.discover_plugins())
