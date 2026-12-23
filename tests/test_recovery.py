"""Tests for shared V2 recovery snapshot persistence."""
import tempfile
import unittest
from pathlib import Path

from flowdesk.database import Database
from flowdesk.recovery import RecoveryManager


class RecoveryManagerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.database = Database(Path(self.temp.name) / "flowdesk.sqlite3")
        self.database.initialize()
        self.recovery = RecoveryManager(self.database, max_snapshots_per_resource=2)

    def tearDown(self):
        self.temp.cleanup()

    def test_capture_and_list_snapshots(self):
        first = self.recovery.capture("note-1", "note", "Draft", "Version 1")
        second = self.recovery.capture("note-1", "note", "Draft", "Version 2")
        snapshots = self.recovery.recent()
        self.assertEqual([row["id"] for row in snapshots], [second, first])
        self.assertEqual(snapshots[0]["content"], "Version 2")

    def test_snapshot_retention_is_per_resource(self):
        self.recovery.capture("note-1", "note", "Draft", "1")
        self.recovery.capture("note-1", "note", "Draft", "2")
        self.recovery.capture("note-1", "note", "Draft", "3")
        other = self.recovery.capture("idea-1", "idea", "Idea", "A separate resource")
        snapshots = self.recovery.recent()
        self.assertEqual(len(snapshots), 3)
        self.assertEqual(snapshots[0]["id"], other)
        self.assertEqual(
            [row["content"] for row in snapshots if row["resource_id"] == "note-1"],
            ["3", "2"],
        )

    def test_restore_upserts_resource_and_keeps_stable_id(self):
        with self.database.connect() as connection:
            connection.execute(
                "INSERT INTO resources(id, resource_type, title, content) VALUES (?, ?, ?, ?)",
                ("note-1", "note", "Original", "Saved content"),
            )
        snapshot_id = self.recovery.capture(
            "note-1", "note", "Recovered title", "Recovered content"
        )
        restored = self.recovery.restore(snapshot_id)
        self.assertEqual(restored["id"], "note-1")
        self.assertEqual(restored["content"], "Recovered content")
        with self.database.connect() as connection:
            row = connection.execute(
                "SELECT title, content FROM resources WHERE id = ?", ("note-1",)
            ).fetchone()
        self.assertEqual(row["title"], "Recovered title")
        self.assertEqual(row["content"], "Recovered content")
        self.assertIsNotNone(self.database.get_recovery_snapshot(snapshot_id)["restored_at"])

    def test_restore_missing_snapshot_returns_none(self):
        self.assertIsNone(self.recovery.restore(999))

    def test_invalid_snapshot_inputs_are_rejected(self):
        with self.assertRaises(ValueError):
            self.recovery.capture("", "note", "Draft", "content")
        with self.assertRaises(TypeError):
            self.recovery.capture("note-1", "note", "Draft", None)


if __name__ == "__main__":
    unittest.main()
