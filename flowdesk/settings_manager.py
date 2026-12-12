"""Persistent, versioned JSON settings for Flowdesk."""
from __future__ import annotations

import copy
import json
import shutil
from pathlib import Path

from PySide6.QtCore import QObject, QIODevice, QSaveFile, QStandardPaths, Signal


DEFAULTS = {
    "schema_version": 1,
    "mode": "standard",
    "general": {
        "restore_last_session": True,
        "default_studio": "overview"
    },
    "workspace": {
        "last_page": "overview",
        "window_width": 1440,
        "window_height": 900
    }
}

VALID_PAGES = {
    "overview", "flowchart", "mindmap", "notes", "research", "settings"
}


class SettingsManager(QObject):
    """Loads, validates and atomically saves user preferences as JSON."""

    settings_changed = Signal(str, object)

    def __init__(self, parent=None, config_dir=None):
        super().__init__(parent)
        config_root = config_dir or QStandardPaths.writableLocation(
            QStandardPaths.StandardLocation.AppConfigLocation
        )
        self.directory = Path(config_root) if config_root else Path.home() / ".flowdesk"
        self.path = self.directory / "settings.json"
        self._data = copy.deepcopy(DEFAULTS)
        self.load()

    def load(self):
        try:
            self.directory.mkdir(parents=True, exist_ok=True)
            if self.path.is_symlink():
                raise ValueError("Settings file cannot be a symbolic link.")
            if not self.path.exists():
                self.save()
                return

            if self.path.stat().st_size > 1024 * 1024:
                raise ValueError("Settings file exceeds the size limit.")
            raw = json.loads(
                self.path.read_text(encoding="utf-8"),
                parse_constant=lambda value: (_ for _ in ()).throw(
                    ValueError(f"Invalid JSON numeric constant: {value}")
                ),
            )
            if not isinstance(raw, dict):
                raise ValueError("Settings root must be a JSON object.")
            self._data = self._validated_merge(raw)
        except (OSError, UnicodeError, json.JSONDecodeError, ValueError, OverflowError):
            self._preserve_corrupt_file()
            self._data = copy.deepcopy(DEFAULTS)
            self.save()

    def _preserve_corrupt_file(self):
        if not self.path.exists() or self.path.is_symlink():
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

    def _validated_merge(self, raw):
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
        if merged["schema_version"] != DEFAULTS["schema_version"]:
            merged = copy.deepcopy(DEFAULTS)
        if merged["mode"] not in ("standard", "advanced"):
            merged["mode"] = "standard"
        if merged["general"]["default_studio"] == "pseudocode":
            merged["general"]["default_studio"] = "research"
        if merged["workspace"]["last_page"] == "pseudocode":
            merged["workspace"]["last_page"] = "research"
        if merged["general"]["default_studio"] not in VALID_PAGES:
            merged["general"]["default_studio"] = "overview"
        if merged["workspace"]["last_page"] not in VALID_PAGES:
            merged["workspace"]["last_page"] = "overview"
        width = merged["workspace"]["window_width"]
        height = merged["workspace"]["window_height"]
        merged["workspace"]["window_width"] = max(1080, min(2400, width))
        merged["workspace"]["window_height"] = max(700, min(1800, height))
        return merged

    def get(self, key, default=None):
        if not isinstance(key, str) or not key:
            return default
        value = self._data
        for part in key.split("."):
            if not isinstance(value, dict) or part not in value:
                return default
            value = value[part]
        return value

    def set(self, key, value):
        if not isinstance(key, str) or not key or any(not part for part in key.split(".")):
            raise ValueError("Invalid settings key.")
        parts = key.split(".")
        candidate = copy.deepcopy(self._data)
        target = candidate
        for part in parts[:-1]:
            if not isinstance(target, dict) or part not in target or not isinstance(target[part], dict):
                raise ValueError("Unknown settings key.")
            target = target[part]
        leaf = parts[-1]
        if leaf not in target:
            raise ValueError("Unknown settings key.")
        if target[leaf] == value:
            return True
        target[leaf] = value
        candidate = self._validated_merge(candidate)
        checked = candidate
        for part in parts:
            checked = checked[part]
        if checked != value or type(checked) is not type(value):
            raise ValueError("Invalid value for settings key.")
        previous = self._data
        self._data = candidate
        if not self.save():
            self._data = previous
            return False
        self.settings_changed.emit(key, self.get(key))
        return True

    def reset(self):
        previous = self._data
        self._data = copy.deepcopy(DEFAULTS)
        if not self.save():
            self._data = previous
            return False
        self.settings_changed.emit("*", None)
        return True

    def save(self):
        try:
            self.directory.mkdir(parents=True, exist_ok=True)
            if self.path.is_symlink():
                return False
            payload = json.dumps(
                self._data, indent=2, ensure_ascii=False, allow_nan=False
            ).encode("utf-8")
            file = QSaveFile(str(self.path))
            if not file.open(QIODevice.OpenModeFlag.WriteOnly):
                return False
            if file.write(payload) != len(payload):
                file.cancelWriting()
                return False
            return bool(file.commit())
        except (OSError, TypeError, ValueError, OverflowError):
            return False
