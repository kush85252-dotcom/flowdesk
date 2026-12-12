"""Tests for Flowdesk plugin discovery and manifest validation."""
import json
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace
from pathlib import Path

from flowdesk.plugin_manager import PluginManager


class PluginManagerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.plugins_dir = Path(self.temp.name) / "plugins"
        self.manager = PluginManager(self.plugins_dir)

    def tearDown(self):
        self.temp.cleanup()

    def add_plugin(self, folder_name, manifest):
        plugin_dir = self.plugins_dir / folder_name
        plugin_dir.mkdir(parents=True, exist_ok=True)
        (plugin_dir / "plugin.json").write_text(
            json.dumps(manifest), encoding="utf-8"
        )
        return plugin_dir

    def test_discovers_plugin_metadata(self):
        plugin_dir = self.add_plugin(
            "sample",
            {
                "id": "sample-plugin",
                "name": "Sample Plugin",
                "version": "1.2.0",
                "description": "Adds a sample capability.",
            },
        )

        plugins = self.manager.get_plugins()

        self.assertEqual(len(plugins), 1)
        self.assertEqual(plugins[0]["name"], "Sample Plugin")
        self.assertEqual(
            plugins[0]["description"], "Adds a sample capability."
        )
        self.assertEqual(plugins[0]["path"], plugin_dir)

    def test_ignores_folders_without_manifest(self):
        (self.plugins_dir / "not-a-plugin").mkdir(parents=True)

        self.assertEqual(self.manager.get_plugins(), [])

    def test_ignores_invalid_json_and_incomplete_manifests(self):
        malformed = self.plugins_dir / "malformed"
        malformed.mkdir(parents=True)
        (malformed / "plugin.json").write_text("{", encoding="utf-8")

        self.add_plugin(
            "incomplete",
            {"id": "incomplete", "name": "Incomplete", "version": "1.0"},
        )

        self.assertEqual(self.manager.get_plugins(), [])

    def test_ignores_duplicate_plugin_ids(self):
        manifest = {
            "id": "duplicate-id",
            "name": "Plugin",
            "version": "1.0.0",
            "description": "A plugin.",
        }
        self.add_plugin("first", manifest)
        self.add_plugin("second", manifest)

        plugins = self.manager.get_plugins()

        self.assertEqual(len(plugins), 1)
        self.assertEqual(plugins[0]["path"].name, "first")


    def test_installs_valid_plugin_folder(self):
        source = Path(self.temp.name) / "external-plugin"
        source.mkdir()
        (source / "plugin.json").write_text(
            json.dumps({
                "id": "external.sample",
                "name": "External Sample",
                "version": "1.0.0",
                "description": "A test plugin.",
            }),
            encoding="utf-8",
        )
        destination = self.manager.install_plugin_folder(source)
        self.assertTrue((destination / "plugin.json").is_file())
        self.assertEqual(self.manager.get_plugins()[0]["id"], "external.sample")

    def test_rejects_plugin_folder_without_manifest(self):
        source = Path(self.temp.name) / "not-a-plugin"
        source.mkdir()
        with self.assertRaises(ValueError):
            self.manager.install_plugin_folder(source)


    def test_workspace_inspector_counts_saved_records(self):
        from flowdesk.builtin_plugins import BuiltinPluginService
        from flowdesk.database import Database

        database = Database(Path(self.temp.name) / "workspace.sqlite3")
        database.initialize()
        with database.connect() as connection:
            connection.execute(
                "INSERT INTO resources(id, resource_type, title, content) VALUES(?, ?, ?, ?)",
                ("note-1", "note", "A note", "Body"),
            )
        settings = SimpleNamespace(path=Path(self.temp.name) / "settings.json")
        report = BuiltinPluginService(database, settings).inspect_workspace()
        self.assertEqual(report["resource_counts"], {"note": 1})
        self.assertEqual(report["link_count"], 0)

    def test_workspace_export_contains_records(self):
        from flowdesk.builtin_plugins import BuiltinPluginService
        from flowdesk.database import Database

        database = Database(Path(self.temp.name) / "workspace.sqlite3")
        database.initialize()
        with database.connect() as connection:
            connection.execute(
                "INSERT INTO resources(id, resource_type, title, content) VALUES(?, ?, ?, ?)",
                ("note-1", "note", "A note", "Body"),
            )
        settings = SimpleNamespace(path=Path(self.temp.name) / "settings.json")
        output = Path(self.temp.name) / "export.json"
        BuiltinPluginService(database, settings).export_json(output)
        payload = json.loads(output.read_text(encoding="utf-8"))
        self.assertEqual(payload["resources"][0]["title"], "A note")

    def test_creates_missing_plugins_directory(self):
        self.assertFalse(self.plugins_dir.exists())

        self.assertEqual(self.manager.get_plugins(), [])
        self.assertTrue(self.plugins_dir.is_dir())


    def test_rejects_nested_symbolic_link(self):
        source = Path(self.temp.name) / "linked-plugin"
        source.mkdir()
        (source / "plugin.json").write_text(
            json.dumps({
                "id": "linked.plugin", "name": "Linked", "version": "1",
                "description": "A plugin with a link."
            }), encoding="utf-8"
        )
        outside = Path(self.temp.name) / "outside.txt"
        outside.write_text("not plugin content", encoding="utf-8")
        try:
            (source / "linked.txt").symlink_to(outside)
        except (OSError, NotImplementedError):
            self.skipTest("Symbolic links are unavailable on this system.")
        with self.assertRaises(ValueError):
            self.manager.install_plugin_folder(source)
        self.assertFalse((self.plugins_dir / "linked.plugin").exists())

    def test_rejects_oversized_plugin_file(self):
        source = Path(self.temp.name) / "large-plugin"
        source.mkdir()
        (source / "plugin.json").write_text(
            json.dumps({
                "id": "large.plugin", "name": "Large", "version": "1",
                "description": "An oversized plugin."
            }), encoding="utf-8"
        )
        (source / "payload.bin").write_bytes(b"x" * 11)
        with patch("flowdesk.plugin_manager._MAX_PLUGIN_BYTES", 10):
            with self.assertRaises(ValueError):
                self.manager.install_plugin_folder(source)

    def test_rejects_oversized_manifest(self):
        from flowdesk.plugin_manager import _MAX_MANIFEST_BYTES

        source = Path(self.temp.name) / "large-manifest"
        source.mkdir()
        (source / "plugin.json").write_text(
            " " * (_MAX_MANIFEST_BYTES + 1), encoding="utf-8"
        )
        with self.assertRaises(ValueError):
            self.manager.install_plugin_folder(source)


if __name__ == "__main__":
    unittest.main()
