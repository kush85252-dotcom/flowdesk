"""Persistent, versioned JSON settings for Flowdesk."""
from __future__ import annotations

import copy
import json
import shutil
from pathlib import Path

from PySide6.QtCore import QObject, QIODevice, QSaveFile, QStandardPaths, Signal


DEFAULTS = {
    "schema_version": 2,
    "mode": "standard",
    "general": {
        "restore_last_session": True,
        "default_studio": "overview",
    },
    "workspace": {
        "last_page": "overview",
        "window_width": 1440,
        "window_height": 900,
        "sidebar_collapsed": False,
    },
    "appearance": {
        "theme": "system",
        "accent": "blue",
        "materials": "system",
        "motion": "system",
        "density": "comfortable",
    },
}

VALID_PAGES = {
    "overview", "flowchart", "mindmap", "notes", "pseudocode", "settings"
}
VALID_APPEARANCE = {
    "theme": {"system", "dark", "light"},
    "accent": {"blue", "system"},
    "materials": {"system", "enabled", "disabled"},
    "motion": {"system", "reduced"},
    "density": {"comfortable", "compact"},
}


class SettingsManager(QObject):
    """Loads, migrates, validates and atomically saves local preferences."""

    settings_changed = Signal(str, object)

    def __init__(self, parent=None, config_dir: str | Path | None = None):
        super().__init__(parent)
        config_root = QStandardPaths.writableLocation(
            QStandardPaths.StandardLocation.AppConfigLocation
        )
        self.directory = (
            Path(config_dir) if config_dir is not None
            else Path(config_root) if config_root else Path.home() / ".flowdesk"
        )
        self.path = self.directory / "settings.json"
        self._data = copy.deepcopy(DEFAULTS)
        self.load()

    def load(self):
        self.directory.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            self.save()
            return
        try:
            raw = json.loads(
                self.path.read_text(encoding="utf-8"),
                parse_constant=lambda value: (_ for _ in ()).throw(
                    ValueError(f"Invalid JSON numeric constant: {value}")
                ),
            )
            if not isinstance(raw, dict):
                raise ValueError("Settings root must be a JSON object.")
            self._data = self._migrate_and_validate(raw)
            self.save()
        except (OSError, UnicodeError, json.JSONDecodeError, ValueError, OverflowError):
            self._preserve_corrupt_file()
            self._data = copy.deepcopy(DEFAULTS)
            self.save()

    def _preserve_corrupt_file(self):
        if not self.path.exists():
            return
        backup = self.path.with_name("settings.corrupt.json")
        counter = 1
        while backup.exists():
            backup = self.path.with_name(f"settings.corrupt.{counter}.json")
            counter += 1
        try:
            shutil.copy2(self.path, backup)
        except OSError:
            pass

    def _migrate_and_validate(self, raw):
        version = raw.get("schema_version", 1)
        if type(version) is not int or version not in (1, 2):
            raise ValueError(f"Unsupported settings schema version: {version}")

        # Start with new defaults, then preserve all recognized values from v1.
        merged = copy.deepcopy(DEFAULTS)

        def merge(target, incoming):
            for key, default in target.items():
                if key not in incoming:
                    continue
                value = incoming[key]
                if isinstance(default, dict):
                    if isinstance(value, dict):
                        merge(default, value)
                elif type(value) is type(default):
                    target[key] = value

        merge(merged, raw)
        merged["schema_version"] = 2

        if merged["mode"] not in ("standard", "advanced"):
            merged["mode"] = "standard"
        if merged["general"]["default_studio"] not in VALID_PAGES:
            merged["general"]["default_studio"] = "overview"
        if merged["workspace"]["last_page"] not in VALID_PAGES:
            merged["workspace"]["last_page"] = "overview"

        width = merged["workspace"]["window_width"]
        height = merged["workspace"]["window_height"]
        merged["workspace"]["window_width"] = max(760, min(2400, width))
        merged["workspace"]["window_height"] = max(560, min(1800, height))

        for key, allowed in VALID_APPEARANCE.items():
            if merged["appearance"][key] not in allowed:
                merged["appearance"][key] = DEFAULTS["appearance"][key]

        return merged

    def get(self, key, default=None):
        value = self._data
        for part in key.split("."):
            if not isinstance(value, dict) or part not in value:
                return default
            value = value[part]
        return value

    def set(self, key, value):
        parts = key.split(".")
        target = self._data
        for part in parts[:-1]:
            target = target.setdefault(part, {})
        if target.get(parts[-1]) == value:
            return
        target[parts[-1]] = value
        if not self.save():
            return
        self.settings_changed.emit(key, value)

    def reset(self):
        self._data = copy.deepcopy(DEFAULTS)
        self.save()
        self.settings_changed.emit("*", None)

    def save(self):
        self.directory.mkdir(parents=True, exist_ok=True)
        payload = json.dumps(self._data, indent=2, ensure_ascii=False).encode("utf-8")
        file = QSaveFile(str(self.path))
        if not file.open(QIODevice.OpenModeFlag.WriteOnly):
            return False
        if file.write(payload) != len(payload):
            file.cancelWriting()
            return False
        return bool(file.commit())
