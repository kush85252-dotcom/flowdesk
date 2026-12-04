"""Tests for SQLite connection lifecycle and transaction behavior."""
import tempfile
import unittest
from pathlib import Path

from flowdesk.database import Database


class DatabaseTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.database = Database(Path(self.temp.name) / "flowdesk.sqlite3")
        self.database.initialize()

    def tearDown(self):
        self.temp.cleanup()

    def test_context_manager_commits_and_closes(self):
        with self.database.connect() as connection:
            connection.execute(
                "INSERT INTO resources(id, resource_type, title, content) VALUES(?, ?, ?, ?)",
                ("one", "note", "Saved note", "content"),
            )
        with self.database.connect() as connection:
            row = connection.execute(
                "SELECT title FROM resources WHERE id = ?", ("one",)
            ).fetchone()
        self.assertEqual(row["title"], "Saved note")

    def test_context_manager_rolls_back_failed_transaction(self):
        with self.assertRaises(Exception):
            with self.database.connect() as connection:
                connection.execute(
                    "INSERT INTO resources(id, resource_type, title, content) VALUES(?, ?, ?, ?)",
                    ("one", "note", "First", "content"),
                )
                connection.execute(
                    "INSERT INTO resources(id, resource_type, title, content) VALUES(?, ?, ?, ?)",
                    ("one", "note", "Duplicate", "content"),
                )
        with self.database.connect() as connection:
            count = connection.execute(
                "SELECT COUNT(*) AS total FROM resources WHERE id = ?", ("one",)
            ).fetchone()["total"]
        self.assertEqual(count, 0)

    def test_foreign_keys_are_enabled_for_each_connection(self):
        with self.database.connect() as connection:
            enabled = connection.execute("PRAGMA foreign_keys").fetchone()[0]
        self.assertEqual(enabled, 1)


if __name__ == "__main__":
    unittest.main()
