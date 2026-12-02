"""SQLite persistence foundation for Flowdesk."""
import sqlite3
from pathlib import Path
from PySide6.QtCore import QStandardPaths

class Database:
    def __init__(self, database_path=None):
        if database_path is None:
            data_dir = Path(QStandardPaths.writableLocation(
                QStandardPaths.StandardLocation.AppLocalDataLocation))
            data_dir.mkdir(parents=True, exist_ok=True)
            database_path = data_dir / "flowdesk.sqlite3"
        self.path = Path(database_path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def connect(self):
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    def initialize(self):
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
                    PRIMARY KEY (source_id, target_id, relationship)
                );
                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                );
            """)
