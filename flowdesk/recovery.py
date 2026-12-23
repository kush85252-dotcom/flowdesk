"""Recovery snapshot orchestration shared by all Flowdesk Studios."""
from __future__ import annotations


class RecoveryManager:
    """Capture, browse, and restore local recovery snapshots.

    Studio widgets provide a stable resource ID and a serialized editor payload.
    This service deliberately does not know how a note, idea, source, or diagram
    is rendered, so recovery remains consistent across the application.
    """

    def __init__(self, database, max_snapshots_per_resource=20):
        if type(max_snapshots_per_resource) is not int or not 1 <= max_snapshots_per_resource <= 200:
            raise ValueError("max_snapshots_per_resource must be between 1 and 200.")
        self.database = database
        self.max_snapshots_per_resource = max_snapshots_per_resource

    def capture(self, resource_id, resource_type, title, content):
        """Persist the current editor state as a recoverable snapshot."""
        return self.database.save_recovery_snapshot(
            resource_id,
            resource_type,
            title,
            content,
            max_snapshots=self.max_snapshots_per_resource,
        )

    def recent(self, limit=100):
        """Return recent snapshots, newest first."""
        return self.database.list_recovery_snapshots(limit=limit)

    def restore(self, snapshot_id):
        """Restore a snapshot into the canonical resources table.

        The resource ID is preserved, so existing cross-Studio links continue
        to point to the restored item. The original snapshot remains available
        and is marked with its restoration timestamp.
        """
        snapshot = self.database.get_recovery_snapshot(snapshot_id)
        if snapshot is None:
            return None

        with self.database.connect() as connection:
            connection.execute(
                """INSERT INTO resources
                   (id, resource_type, title, content, created_at, updated_at)
                   VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
                   ON CONFLICT(id) DO UPDATE SET
                       resource_type = excluded.resource_type,
                       title = excluded.title,
                       content = excluded.content,
                       updated_at = CURRENT_TIMESTAMP""",
                (
                    snapshot["resource_id"],
                    snapshot["resource_type"],
                    snapshot["title"],
                    snapshot["content"],
                ),
            )
            connection.execute(
                """UPDATE recovery_snapshots
                   SET restored_at = CURRENT_TIMESTAMP WHERE id = ?""",
                (snapshot_id,),
            )

        return {
            "id": snapshot["resource_id"],
            "resource_type": snapshot["resource_type"],
            "title": snapshot["title"],
            "content": snapshot["content"],
        }
