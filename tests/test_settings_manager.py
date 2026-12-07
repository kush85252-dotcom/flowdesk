"""Regression tests for versioned settings and appearance migration."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from flowdesk.settings_manager import SettingsManager


class SettingsMigrationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.patch_location = patch(
            "flowdesk.settings_manager.QStandardPaths.writableLocation",
            return_value=str(self.root),
        )
        self.patch_location.start()
        self.addCleanup(self.patch_location.stop)

    def tearDown(self):
        self.temp.cleanup()

    def test_schema_v1_preferences_are_preserved_and_migrated(self):
        config = self.root / "Flowdesk"
        config.mkdir(parents=True)
        (config / "settings.json").write_text(json.dumps({
            "schema_version": 1,
            "mode": "advanced",
            "general": {
                "restore_last_session": False,
                "default_studio": "notes",
            },
            "workspace": {
                "last_page": "mindmap",
                "window_width": 1280,
                "window_height": 800,
            },
        }), encoding="utf-8")

        settings = SettingsManager()

        self.assertEqual(settings.get("schema_version"), 2)
        self.assertEqual(settings.get("mode"), "advanced")
        self.assertFalse(settings.get("general.restore_last_session"))
        self.assertEqual(settings.get("general.default_studio"), "notes")
        self.assertEqual(settings.get("workspace.last_page"), "mindmap")
        self.assertEqual(settings.get("appearance.theme"), "system")
        saved = json.loads(settings.path.read_text(encoding="utf-8"))
        self.assertEqual(saved["schema_version"], 2)

    def test_invalid_appearance_values_fall_back_to_defaults(self):
        config = self.root / "Flowdesk"
        config.mkdir(parents=True)
        (config / "settings.json").write_text(json.dumps({
            "schema_version": 2,
            "appearance": {"theme": "neon", "density": "tiny"},
        }), encoding="utf-8")

        settings = SettingsManager()

        self.assertEqual(settings.get("appearance.theme"), "system")
        self.assertEqual(settings.get("appearance.density"), "comfortable")

    def test_corrupt_settings_are_preserved_before_defaults_are_written(self):
        config = self.root / "Flowdesk"
        config.mkdir(parents=True)
        path = config / "settings.json"
        path.write_text("{broken", encoding="utf-8")

        settings = SettingsManager()

        self.assertTrue(path.exists())
        self.assertTrue((config / "settings.corrupt.json").exists())
        self.assertEqual(settings.get("schema_version"), 2)


if __name__ == "__main__":
    unittest.main()
