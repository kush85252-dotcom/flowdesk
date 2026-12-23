"""Tests for V2 shared resources and cross-Studio relationships."""
import tempfile
import unittest
from pathlib import Path

from flowdesk.database import Database


class SharedResourceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.database = Database(Path(self.temp.name) / "flowdesk.sqlite3")
        self.database.initialize()
        self.database.create_resource("note-1", "note", "Workspace notes", "Some text")
        self.database.create_resource("idea-1", "idea", "Connected idea", "An idea")

    def tearDown(self):
        self.temp.cleanup()

    def test_resource_update_preserves_stable_identity(self):
        self.assertTrue(self.database.update_resource("note-1", "Renamed note", "Updated"))
        row = self.database.get_resource("note-1")
        self.assertEqual(row["id"], "note-1")
        self.assertEqual(row["title"], "Renamed note")
        self.assertEqual(row["content"], "Updated")

    def test_links_are_idempotent_and_visible_from_both_resources(self):
        self.database.link_resources("note-1", "idea-1", "informs")
        self.database.link_resources("note-1", "idea-1", "informs")
        note_links = self.database.get_resource_links("note-1")
        idea_links = self.database.get_resource_links("idea-1")
        self.assertEqual(len(note_links), 1)
        self.assertEqual(note_links[0]["id"], "idea-1")
        self.assertEqual(note_links[0]["direction"], "outgoing")
        self.assertEqual(idea_links[0]["id"], "note-1")
        self.assertEqual(idea_links[0]["direction"], "incoming")

    def test_unlink_removes_only_the_requested_relationship(self):
        self.database.link_resources("note-1", "idea-1", "informs")
        self.database.link_resources("note-1", "idea-1", "references")
        self.assertTrue(self.database.unlink_resources("note-1", "idea-1", "informs"))
        self.assertEqual(len(self.database.get_resource_links("note-1")), 1)
        self.assertFalse(self.database.unlink_resources("note-1", "idea-1", "missing"))

    def test_delete_cascades_links_but_not_other_resources(self):
        self.database.link_resources("note-1", "idea-1")
        self.assertTrue(self.database.delete_resource("idea-1"))
        self.assertEqual(self.database.get_resource_links("note-1"), [])
        self.assertIsNone(self.database.get_resource("idea-1"))
        self.assertIsNotNone(self.database.get_resource("note-1"))

    def test_resource_updates_automatically_snapshot_previous_version(self):
        self.database.update_resource("note-1", "Renamed note", "Updated text")
        snapshots = self.database.list_recovery_snapshots()
        self.assertEqual(len(snapshots), 1)
        self.assertEqual(snapshots[0]["resource_id"], "note-1")
        self.assertEqual(snapshots[0]["resource_type"], "note")
        self.assertEqual(snapshots[0]["title"], "Workspace notes")
        self.assertEqual(snapshots[0]["content"], "Some text")

    def test_unchanged_update_does_not_create_recovery_snapshot(self):
        self.database.update_resource("note-1", "Workspace notes", "Some text")
        self.assertEqual(self.database.list_recovery_snapshots(), [])

    def test_editor_style_upsert_also_creates_recovery_snapshot(self):
        with self.database.connect() as connection:
            connection.execute(
                """INSERT INTO resources(id, resource_type, title, content)
                   VALUES (?, ?, ?, ?)
                   ON CONFLICT(id) DO UPDATE SET
                       title=excluded.title, content=excluded.content""",
                ("idea-1", "idea", "Edited idea", "Changed idea"),
            )
        snapshots = self.database.list_recovery_snapshots()
        self.assertEqual(len(snapshots), 1)
        self.assertEqual(snapshots[0]["resource_id"], "idea-1")
        self.assertEqual(snapshots[0]["title"], "Connected idea")

    def test_self_links_are_rejected(self):
        with self.assertRaises(ValueError):
            self.database.link_resources("note-1", "note-1")

    def test_unknown_resource_link_fails_without_partial_write(self):
        with self.assertRaises(Exception):
            self.database.link_resources("note-1", "missing-resource")


if __name__ == "__main__":
    unittest.main()
