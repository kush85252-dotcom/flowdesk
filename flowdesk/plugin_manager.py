"""Discover and install Flowdesk plugin metadata safely.

Plugin code is never imported or executed by this manager.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import stat
import tempfile
from pathlib import Path

from PySide6.QtCore import QStandardPaths


_PLUGIN_ID_PATTERN = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9._-]*\\Z")
_MAX_MANIFEST_BYTES = 64 * 1024
_MAX_PLUGIN_FILES = 2_000
_MAX_PLUGIN_BYTES = 100 * 1024 * 1024
_MAX_NAME_LENGTH = 128
_MAX_VERSION_LENGTH = 64
_MAX_DESCRIPTION_LENGTH = 2_000


def _read_manifest(manifest_path: Path) -> dict:
    """Read a bounded, regular plugin manifest without following symlinks."""
    if manifest_path.is_symlink() or not manifest_path.is_file():
        raise ValueError("The plugin manifest must be a regular file.")
    if manifest_path.stat().st_size > _MAX_MANIFEST_BYTES:
        raise ValueError("The plugin manifest is too large.")
    try:
        with manifest_path.open("r", encoding="utf-8") as manifest_file:
            manifest = json.load(manifest_file)
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise ValueError("The plugin manifest could not be read as valid UTF-8 JSON.") from error
    if not isinstance(manifest, dict):
        raise ValueError("The plugin manifest must contain a JSON object.")
    return manifest


def _validate_manifest(manifest: dict) -> dict[str, str]:
    values = {
        key: manifest.get(key)
        for key in ("id", "name", "version", "description")
    }
    if not all(isinstance(value, str) and value.strip() for value in values.values()):
        raise ValueError("The manifest needs a valid id, name, version, and description.")
    if not _PLUGIN_ID_PATTERN.fullmatch(values["id"]):
        raise ValueError("The plugin ID contains unsupported characters.")
    limits = {
        "name": _MAX_NAME_LENGTH,
        "version": _MAX_VERSION_LENGTH,
        "description": _MAX_DESCRIPTION_LENGTH,
    }
    for key, maximum in limits.items():
        if len(values[key].strip()) > maximum:
            raise ValueError(f"The plugin {key} is too long.")
    return {key: value.strip() for key, value in values.items()}


def _validate_plugin_tree(source_path: Path) -> None:
    """Reject links and special files, and bound the tree before copying it."""
    file_count = 0
    total_bytes = 0
    for root, directories, filenames in os.walk(source_path, followlinks=False):
        root_path = Path(root)
        for name in directories:
            item = root_path / name
            if item.is_symlink():
                raise ValueError("Plugin folders cannot contain symbolic links.")
            if not item.is_dir():
                raise ValueError("Plugin folders may contain directories and regular files only.")
        for name in filenames:
            item = root_path / name
            if item.is_symlink():
                raise ValueError("Plugin files cannot be symbolic links.")
            try:
                mode = item.stat(follow_symlinks=False).st_mode
            except OSError as error:
                raise ValueError("A plugin file could not be inspected.") from error
            if not stat.S_ISREG(mode):
                raise ValueError("Plugin folders may contain regular files only.")
            file_count += 1
            total_bytes += item.stat(follow_symlinks=False).st_size
            if file_count > _MAX_PLUGIN_FILES:
                raise ValueError("The plugin contains too many files.")
            if total_bytes > _MAX_PLUGIN_BYTES:
                raise ValueError("The plugin exceeds the installation size limit.")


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
            if plugin_dir.is_symlink() or not plugin_dir.is_dir():
                continue
            try:
                manifest = _validate_manifest(_read_manifest(plugin_dir / "plugin.json"))
            except (OSError, ValueError):
                continue
            plugin_id = manifest["id"]
            if plugin_id in seen_ids:
                continue
            seen_ids.add(plugin_id)
            yield {**manifest, "path": plugin_dir}

    def get_plugins(self):
        """Return a fresh list of discovered plugin metadata."""
        return list(self.discover_plugins())

    def install_plugin_folder(self, source):
        """Validate and atomically copy a plugin folder into user storage."""
        selected_path = Path(source).expanduser()
        if selected_path.is_symlink():
            raise ValueError("Symbolic-link plugin folders are not supported.")
        try:
            source_path = selected_path.resolve(strict=True)
        except OSError as error:
            raise ValueError("The selected plugin folder could not be accessed.") from error
        if not source_path.is_dir():
            raise ValueError("Select a plugin folder.")

        manifest = _validate_manifest(_read_manifest(source_path / "plugin.json"))
        _validate_plugin_tree(source_path)

        if any(plugin["id"] == manifest["id"] for plugin in self.get_plugins()):
            raise ValueError(f"A plugin with ID '{manifest['id']}' is already installed.")

        self.plugins_dir.mkdir(parents=True, exist_ok=True)
        if self.plugins_dir.is_symlink():
            raise ValueError("The plugins directory cannot be a symbolic link.")
        destination = self.plugins_dir / manifest["id"]
        if destination.exists() or destination.is_symlink():
            raise ValueError("A folder for this plugin already exists.")

        staging_path = Path(tempfile.mkdtemp(prefix=".plugin-install-", dir=self.plugins_dir))
        staged_plugin = staging_path / manifest["id"]
        try:
            # The source tree was checked for links and special files. Do not
            # follow links if the tree changes between validation and copying.
            shutil.copytree(source_path, staged_plugin, symlinks=True)
            _validate_plugin_tree(staged_plugin)
            staged_manifest = _validate_manifest(_read_manifest(staged_plugin / "plugin.json"))
            if staged_manifest != manifest:
                raise ValueError("The plugin changed while it was being installed.")
            os.replace(staged_plugin, destination)
        except OSError as error:
            raise ValueError("The plugin could not be installed safely.") from error
        finally:
            shutil.rmtree(staging_path, ignore_errors=True)
        return destination

    def get_plugin_count(self):
        return sum(1 for _ in self.discover_plugins())
