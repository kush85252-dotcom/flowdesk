"""SQLite persistence foundation for Flowdesk."""
import sqlite3
from contextlib import contextmanager
from pathlib import Path

from PySide6.QtCore import QStandardPaths


class Database:
    def __init__(self, database_path=None):
        if database_path is None:
            data_dir = Path(QStandardPaths.writableLocation(
                QStandardPaths.StandardLocation.AppLocalDataLocation
            ))
            data_dir.mkdir(parents=True, exist_ok=True)
            database_path = data_dir / "flowdesk.sqlite3"
        self.path = Path(database_path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    @contextmanager
    def connect(self):
        """Yield a configured connection and always close it after the unit of work."""
        connection = sqlite3.connect(self.path)
        try:
            connection.row_factory = sqlite3.Row
            connection.execute("PRAGMA foreign_keys = ON")
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def initialize(self):
        """Create the current schema and additive V2 tables safely on every launch."""
        with self.connect() as connection:
            connection.executescript("""
                CREATE TABLE IF NOT EXISTS resources (
                    id TEXT PRIMARY KEY,
                    resource_type TEXT NOT NULL,
                    title TEXT NOT NULL,
                    content TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS resource_links (
                    source_id TEXT NOT NULL REFERENCES resources(id) ON DELETE CASCADE,
                    target_id TEXT NOT NULL REFERENCES resources(id) ON DELETE CASCADE,
                    relationship TEXT NOT NULL DEFAULT 'related',
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    PRIMARY KEY (source_id, target_id, relationship),
                    CHECK (source_id <> target_id)
                );
                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS recovery_snapshots (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    resource_id TEXT NOT NULL,
                    resource_type TEXT NOT NULL,
                    title TEXT NOT NULL DEFAULT '',
                    content TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    restored_at TEXT
                );
                CREATE INDEX IF NOT EXISTS idx_recovery_resource_created
                    ON recovery_snapshots(resource_id, created_at DESC);
                CREATE INDEX IF NOT EXISTS idx_recovery_created
                    ON recovery_snapshots(created_at DESC);

                -- Capture the previous version whenever any Studio updates a resource.
                -- This works for both Database.update_resource and editor UPSERT writes.
                CREATE TRIGGER IF NOT EXISTS resources_recovery_before_update
                BEFORE UPDATE OF title, content ON resources
                WHEN OLD.title IS NOT NEW.title OR OLD.content IS NOT NEW.content
                BEGIN
                    INSERT INTO recovery_snapshots
                        (resource_id, resource_type, title, content)
                    VALUES
                        (OLD.id, OLD.resource_type, OLD.title, OLD.content);
                    DELETE FROM recovery_snapshots
                    WHERE resource_id = OLD.id
                      AND id NOT IN (
                          SELECT id FROM recovery_snapshots
                          WHERE resource_id = OLD.id
                          ORDER BY created_at DESC, id DESC
                          LIMIT 20
                      );
                END;
            """)

    def save_recovery_snapshot(
        self, resource_id, resource_type, title, content, max_snapshots=20
    ):
        """Store a recovery copy and retain only the newest copies for that resource."""
        if not all(isinstance(value, str) and value for value in (
            resource_id, resource_type
        )):
            raise ValueError("A resource ID and resource type are required.")
        if not isinstance(title, str) or not isinstance(content, str):
            raise TypeError("Snapshot title and content must be strings.")
        if type(max_snapshots) is not int or not 1 <= max_snapshots <= 200:
            raise ValueError("max_snapshots must be an integer between 1 and 200.")
        with self.connect() as connection:
            cursor = connection.execute(
                """INSERT INTO recovery_snapshots
                   (resource_id, resource_type, title, content)
                   VALUES (?, ?, ?, ?)""",
                (resource_id, resource_type, title, content),
            )
            snapshot_id = cursor.lastrowid
            connection.execute(
                """DELETE FROM recovery_snapshots
                   WHERE resource_id = ? AND id NOT IN (
                       SELECT id FROM recovery_snapshots
                       WHERE resource_id = ?
                       ORDER BY created_at DESC, id DESC LIMIT ?
                   )""",
                (resource_id, resource_id, max_snapshots),
            )
            return snapshot_id

    def list_recovery_snapshots(self, limit=100):
        if type(limit) is not int or not 1 <= limit <= 1000:
            raise ValueError("limit must be an integer between 1 and 1000.")
        with self.connect() as connection:
            return connection.execute(
                """SELECT id, resource_id, resource_type, title, content,
                          created_at, restored_at
                   FROM recovery_snapshots
                   ORDER BY created_at DESC, id DESC LIMIT ?""",
                (limit,),
            ).fetchall()

    def get_recovery_snapshot(self, snapshot_id):
        if type(snapshot_id) is not int or snapshot_id < 1:
            raise ValueError("snapshot_id must be a positive integer.")
        with self.connect() as connection:
            return connection.execute(
                """SELECT id, resource_id, resource_type, title, content,
                          created_at, restored_at
                   FROM recovery_snapshots WHERE id = ?""",
                (snapshot_id,),
            ).fetchone()

    def mark_recovery_snapshot_restored(self, snapshot_id):
        if type(snapshot_id) is not int or snapshot_id < 1:
            raise ValueError("snapshot_id must be a positive integer.")
        with self.connect() as connection:
            cursor = connection.execute(
                """UPDATE recovery_snapshots SET restored_at = CURRENT_TIMESTAMP
                   WHERE id = ?""",
                (snapshot_id,),
            )
            return cursor.rowcount == 1

    def delete_recovery_snapshot(self, snapshot_id):
        if type(snapshot_id) is not int or snapshot_id < 1:
            raise ValueError("snapshot_id must be a positive integer.")
        with self.connect() as connection:
            cursor = connection.execute(
                "DELETE FROM recovery_snapshots WHERE id = ?", (snapshot_id,)
            )
            return cursor.rowcount == 1

    def create_resource(self, resource_id, resource_type, title, content=""):
        """Create a resource with a stable ID shared by all Studios."""
        if not all(isinstance(value, str) and value for value in (
            resource_id, resource_type, title
        )):
            raise ValueError("Resource ID, type, and title are required.")
        if not isinstance(content, str):
            raise TypeError("Resource content must be a string.")
        with self.connect() as connection:
            connection.execute(
                """INSERT INTO resources(id, resource_type, title, content)
                   VALUES (?, ?, ?, ?)""",
                (resource_id, resource_type, title, content),
            )
        return resource_id

    def update_resource(self, resource_id, title, content):
        """Update a resource without changing its stable identity or type."""
        if not isinstance(resource_id, str) or not resource_id:
            raise ValueError("A resource ID is required.")
        if not isinstance(title, str) or not isinstance(content, str):
            raise TypeError("Resource title and content must be strings.")
        with self.connect() as connection:
            cursor = connection.execute(
                """UPDATE resources SET title = ?, content = ?,
                       updated_at = CURRENT_TIMESTAMP WHERE id = ?""",
                (title, content, resource_id),
            )
            return cursor.rowcount == 1

    def get_resource(self, resource_id):
        if not isinstance(resource_id, str) or not resource_id:
            raise ValueError("A resource ID is required.")
        with self.connect() as connection:
            return connection.execute(
                """SELECT id, resource_type, title, content, created_at, updated_at
                   FROM resources WHERE id = ?""",
                (resource_id,),
            ).fetchone()

    def link_resources(self, source_id, target_id, relationship="related"):
        """Create a directed relationship; callers may create a reciprocal link."""
        if not all(isinstance(value, str) and value for value in (
            source_id, target_id, relationship
        )):
            raise ValueError("Both resource IDs and a relationship are required.")
        if source_id == target_id:
            raise ValueError("A resource cannot be linked to itself.")
        with self.connect() as connection:
            connection.execute(
                """INSERT INTO resource_links(source_id, target_id, relationship)
                   VALUES (?, ?, ?)
                   ON CONFLICT(source_id, target_id, relationship) DO NOTHING""",
                (source_id, target_id, relationship),
            )
            row = connection.execute(
                """SELECT source_id, target_id, relationship, created_at
                   FROM resource_links
                   WHERE source_id = ? AND target_id = ? AND relationship = ?""",
                (source_id, target_id, relationship),
            ).fetchone()
            return row

    def unlink_resources(self, source_id, target_id, relationship="related"):
        with self.connect() as connection:
            cursor = connection.execute(
                """DELETE FROM resource_links
                   WHERE source_id = ? AND target_id = ? AND relationship = ?""",
                (source_id, target_id, relationship),
            )
            return cursor.rowcount > 0

    def get_resource_links(self, resource_id):
        """Return both outgoing and incoming links with the opposite resource."""
        if not isinstance(resource_id, str) or not resource_id:
            raise ValueError("A resource ID is required.")
        with self.connect() as connection:
            return connection.execute(
                """SELECT r.id, r.resource_type, r.title, r.updated_at,
                          l.relationship, l.created_at,
                          CASE WHEN l.source_id = ? THEN 'outgoing'
                               ELSE 'incoming' END AS direction
                   FROM resource_links AS l
                   JOIN resources AS r
                     ON r.id = CASE WHEN l.source_id = ? THEN l.target_id
                                    ELSE l.source_id END
                   WHERE l.source_id = ? OR l.target_id = ?
                   ORDER BY r.updated_at DESC, r.title COLLATE NOCASE""",
                (resource_id, resource_id, resource_id, resource_id),
            ).fetchall()

    def delete_resource(self, resource_id):
        """Delete a resource; SQLite cascades its links and preserves other items."""
        if not isinstance(resource_id, str) or not resource_id:
            raise ValueError("A resource ID is required.")
        with self.connect() as connection:
            cursor = connection.execute(
                "DELETE FROM resources WHERE id = ?", (resource_id,)
            )
            return cursor.rowcount == 1
