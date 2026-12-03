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
            "pseudocode": {"text": "BEGIN\nEND"},
        }

    def tearDown(self):
        self.temp.cleanup()

    def test_round_trip_and_asset(self):
        ProjectArchive.write(self.path, self.documents, name="Round trip", assets={"assets/images/example.bin": b"asset"})
        loaded = ProjectArchive.read(self.path)
        self.assertEqual(loaded["manifest"]["project"]["name"], "Round trip")
        self.assertEqual(json.loads(loaded["entries"]["workspace/flowchart.json"]), self.documents["flowchart"])
        self.assertEqual(loaded["entries"]["assets/images/example.bin"], b"asset")

    def test_rejects_non_project_zip(self):
        with zipfile.ZipFile(self.path, "w") as archive:
            archive.writestr("hello.txt", "not a project")
        with self.assertRaises(ProjectFormatError):
            ProjectArchive.read(self.path)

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
