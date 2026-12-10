"""Tests for Flowdesk plugin discovery and manifest validation."""
import json
import tempfile
import unittest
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


    def test_lists_builtin_plugins(self):
        builtins = self.manager.get_builtin_plugins()
        self.assertGreaterEqual(len(builtins), 3)
        self.assertTrue(all(plugin["builtin"] for plugin in builtins))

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
        class Settings:
            path = Path(self.temp.name) / "settings.json"
        report = BuiltinPluginService(database, Settings()).inspect_workspace()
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
        class Settings:
            path = Path(self.temp.name) / "settings.json"
        output = Path(self.temp.name) / "export.json"
        BuiltinPluginService(database, Settings()).export_json(output)
        payload = json.loads(output.read_text(encoding="utf-8"))
        self.assertEqual(payload["resources"][0]["title"], "A note")

    def test_creates_missing_plugins_directory(self):
        self.assertFalse(self.plugins_dir.exists())

        self.assertEqual(self.manager.get_plugins(), [])
        self.assertTrue(self.plugins_dir.is_dir())


if __name__ == "__main__":
    unittest.main()
