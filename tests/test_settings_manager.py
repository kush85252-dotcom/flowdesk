"""Security and validation tests for persistent Flowdesk settings."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PySide6.QtCore import QStandardPaths

from flowdesk.settings_manager import SettingsManager


class SettingsManagerSecurityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.config_dir = Path(self.temp.name) / "config"
        self.location_patch = patch.object(
            QStandardPaths, "writableLocation", return_value=str(self.config_dir)
        )
        self.location_patch.start()
        self.manager = SettingsManager()

    def tearDown(self):
        self.location_patch.stop()
        self.temp.cleanup()

    def test_rejects_unknown_settings_keys(self):
        with self.assertRaises(ValueError):
            self.manager.set("general.injected", True)
        self.assertIsNone(self.manager.get("general.injected"))

    def test_rejects_invalid_studio_value(self):
        with self.assertRaises(ValueError):
            self.manager.set("general.default_studio", "unknown")
        self.assertEqual(self.manager.get("general.default_studio"), "overview")

    def test_rejects_wrong_value_type(self):
        with self.assertRaises(ValueError):
            self.manager.set("general.restore_last_session", "yes")
        self.assertIs(self.manager.get("general.restore_last_session"), True)

    def test_rejects_settings_symlink(self):
        target = self.config_dir / "external.json"
        target.write_text('{"mode": "advanced"}', encoding="utf-8")
        self.manager.path.unlink()
        try:
            self.manager.path.symlink_to(target)
        except (OSError, NotImplementedError):
            self.skipTest("Symbolic links are unavailable on this system.")
        self.assertFalse(self.manager.save())
        self.assertEqual(target.read_text(encoding="utf-8"), '{"mode": "advanced"}')


if __name__ == "__main__":
    unittest.main()
