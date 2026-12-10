"""Built-in local utilities exposed through the Plugins settings page."""
from __future__ import annotations

import json
import shutil
import sqlite3
from datetime import datetime
from pathlib import Path


class BuiltinPluginService:
    """Run trusted, first-party workspace utilities without loading plugin code."""

    def __init__(self, database, settings):
        self.database = database
        self.settings = settings

    def create_backup(self, destination):
        """Create a consistent SQLite backup plus a copy of settings.json."""
        destination = Path(destination).expanduser()
        destination.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        backup_dir = destination / f"flowdesk-backup-{stamp}"
        backup_dir.mkdir()

        database_backup = backup_dir / "flowdesk.sqlite3"
        source = sqlite3.connect(str(self.database.path))
        target = sqlite3.connect(str(database_backup))
        try:
            source.backup(target)
        finally:
            target.close()
            source.close()

        created = [database_backup]
        settings_path = getattr(self.settings, "path", None)
        if settings_path and Path(settings_path).is_file():
            settings_backup = backup_dir / "settings.json"
            shutil.copy2(settings_path, settings_backup)
            created.append(settings_backup)
        return created

    def inspect_workspace(self):
        """Return resource counts grouped by their stored resource type."""
        with self.database.connect() as connection:
            rows = connection.execute(
                "SELECT resource_type, COUNT(*) AS total "
                "FROM resources GROUP BY resource_type ORDER BY resource_type"
            ).fetchall()
            link_count = connection.execute(
                "SELECT COUNT(*) AS total FROM resource_links"
            ).fetchone()["total"]
        return {
            "resource_counts": {row["resource_type"]: row["total"] for row in rows},
            "link_count": link_count,
        }

    def export_json(self, destination):
        """Export workspace resources and relationships without modifying the DB."""
        destination = Path(destination).expanduser()
        with self.database.connect() as connection:
            resources = [
                dict(row) for row in connection.execute(
                    "SELECT id, resource_type, title, content, created_at, updated_at "
                    "FROM resources ORDER BY created_at, id"
                ).fetchall()
            ]
            links = [
                dict(row) for row in connection.execute(
                    "SELECT source_id, target_id, relationship, created_at "
                    "FROM resource_links ORDER BY source_id, target_id, relationship"
                ).fetchall()
            ]
        payload = {
            "format": "flowdesk-workspace-export",
            "version": 1,
            "resources": resources,
            "links": links,
        }
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        return destination
