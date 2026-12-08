import hashlib
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from flowdesk.project_format import ProjectArchive, ProjectFormatError


class ProjectArchiveTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "sample.flowdesk"
        self.documents = {
            "flowchart": {"format": "flowdesk-flowchart", "version": 2, "nodes": [], "connectors": []},
            "mindmap": {"format": "flowdesk-mindmap", "version": 1, "nodes": [], "relations": []},
            "notes": {"html": "<p>Hello</p>"},
            "research": {"sources": []},
        }

    def tearDown(self):
        self.temp.cleanup()

    def test_round_trip_and_asset(self):
        ProjectArchive.write(self.path, self.documents, name="Round trip", assets={"assets/images/example.bin": b"asset"})
        loaded = ProjectArchive.read(self.path)
        self.assertEqual(loaded["manifest"]["project"]["name"], "Round trip")
        self.assertEqual(json.loads(loaded["entries"]["workspace/flowchart.json"]), self.documents["flowchart"])
        self.assertEqual(loaded["entries"]["assets/images/example.bin"], b"asset")


    def test_reads_legacy_pseudocode_workspace_projects(self):
        manifest = ProjectArchive.new_project("Older Flowdesk project")
        manifest["documents"] = {
            "flowchart": "workspace/flowchart.json",
            "mindmap": "workspace/mindmap.json",
            "notes": "workspace/notes.json",
            "pseudocode": "workspace/pseudocode.json",
        }
        payloads = {
            "workspace/flowchart.json": b'{"nodes": []}',
            "workspace/mindmap.json": b'{"nodes": []}',
            "workspace/notes.json": b'{"html": ""}',
            "workspace/pseudocode.json": b'{"text": "BEGIN\\nEND"}',
        }
        manifest["checksums"] = {
            path: hashlib.sha256(data).hexdigest()
            for path, data in payloads.items()
        }
        with zipfile.ZipFile(self.path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("manifest.json", json.dumps(manifest).encode("utf-8"))
            for path, data in payloads.items():
                archive.writestr(path, data)
        loaded = ProjectArchive.read(self.path)
        self.assertIn("workspace/pseudocode.json", loaded["entries"])

    def test_rejects_non_project_zip(self):
        with zipfile.ZipFile(self.path, "w") as archive:
            archive.writestr("hello.txt", "not a project")
        with self.assertRaises(ProjectFormatError):
            ProjectArchive.read(self.path)


    def _rewrite_archive(self, transform):
        with zipfile.ZipFile(self.path, "r") as source:
            entries = {info.filename: source.read(info.filename) for info in source.infolist()}
        transform(entries)
        with zipfile.ZipFile(self.path, "w", compression=zipfile.ZIP_DEFLATED) as target:
            for name, data in entries.items():
                target.writestr(name, data)

    def test_rejects_invalid_semantic_version(self):
        ProjectArchive.write(self.path, self.documents)
        def mutate(entries):
            manifest = json.loads(entries["manifest.json"])
            manifest["format"]["version"] = "1.not-a-version"
            entries["manifest.json"] = json.dumps(manifest).encode("utf-8")
        self._rewrite_archive(mutate)
        with self.assertRaises(ProjectFormatError):
            ProjectArchive.read(self.path)

    def test_rejects_invalid_project_uuid(self):
        ProjectArchive.write(self.path, self.documents)
        def mutate(entries):
            manifest = json.loads(entries["manifest.json"])
            manifest["project"]["id"] = "not-a-uuid"
            entries["manifest.json"] = json.dumps(manifest).encode("utf-8")
        self._rewrite_archive(mutate)
        with self.assertRaises(ProjectFormatError):
            ProjectArchive.read(self.path)

    def test_rejects_unindexed_archive_entries(self):
        ProjectArchive.write(self.path, self.documents)
        self._rewrite_archive(lambda entries: entries.update({"unexpected.bin": b"unindexed"}))
        with self.assertRaises(ProjectFormatError):
            ProjectArchive.read(self.path)

    def test_rejects_malformed_checksum(self):
        ProjectArchive.write(self.path, self.documents)
        def mutate(entries):
            manifest = json.loads(entries["manifest.json"])
            manifest["checksums"]["workspace/notes.json"] = "z" * 64
            entries["manifest.json"] = json.dumps(manifest).encode("utf-8")
        self._rewrite_archive(mutate)
        with self.assertRaises(ProjectFormatError):
            ProjectArchive.read(self.path)

    def test_rejects_non_json_document_values_on_write(self):
        invalid_documents = dict(self.documents)
        invalid_documents["notes"] = {"not_json": object()}
        with self.assertRaises(ProjectFormatError):
            ProjectArchive.write(self.path, invalid_documents)

    def test_rejects_path_traversal(self):
        with zipfile.ZipFile(self.path, "w") as archive:
            archive.writestr("../escape.txt", "bad")
        with self.assertRaises(ProjectFormatError):
            ProjectArchive.read(self.path)

    def test_rejects_checksum_tampering(self):
        ProjectArchive.write(self.path, self.documents)
        # Rewrite a payload without updating the manifest checksum.
        with zipfile.ZipFile(self.path, "r") as source:
            entries = {info.filename: source.read(info.filename) for info in source.infolist()}
        entries["workspace/notes.json"] = b'{"html":"tampered"}'
        with zipfile.ZipFile(self.path, "w") as target:
            for name, data in entries.items():
                target.writestr(name, data)
        with self.assertRaises(ProjectFormatError):
            ProjectArchive.read(self.path)


if __name__ == "__main__":
    unittest.main()
