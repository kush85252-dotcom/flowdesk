"""Safe reader and atomic writer for native .flowdesk project containers.

The format is a ZIP archive with a JSON manifest and independently stored
Studio documents. Entries are read in memory; this module never extracts
untrusted archive paths to the filesystem.
"""
from __future__ import annotations

import hashlib
import json
import os
import tempfile
import uuid
import zipfile
import re
import zlib
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Any, Mapping


FORMAT_ID = "com.ternelstudios.flowdesk"
FORMAT_VERSION = "1.0.0"
MANIFEST_PATH = "manifest.json"
DOCUMENT_PATHS = {
    "flowchart": "workspace/flowchart.json",
    "mindmap": "workspace/mindmap.json",
    "notes": "workspace/notes.json",
    "research": "workspace/research.json",
}
LEGACY_DOCUMENT_PATHS = {
    "flowchart": "workspace/flowchart.json",
    "mindmap": "workspace/mindmap.json",
    "notes": "workspace/notes.json",
    "pseudocode": "workspace/pseudocode.json",
}
SUPPORTED_COMPRESSION = {zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED}


class ProjectFormatError(ValueError):
    """Raised when a .flowdesk project is invalid or unsupported."""


class ProjectLimits:
    """Conservative limits applied before archive contents are read."""

    MAX_ARCHIVE_BYTES = 512 * 1024 * 1024
    MAX_ENTRIES = 10_000
    MAX_ENTRY_BYTES = 128 * 1024 * 1024
    MAX_TOTAL_UNCOMPRESSED_BYTES = 512 * 1024 * 1024
    MAX_MANIFEST_BYTES = 2 *  1024 * 1024


def _utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _json_bytes(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode("utf-8")


def _safe_name(name: str) -> str:
    if not isinstance(name, str) or not name or "\\" in name or "\x00" in name:
        raise ProjectFormatError("Archive contains an invalid entry path.")
    raw_parts = name.split("/")
    path = PurePosixPath(name)
    if path.is_absolute() or any(part in ("", ".", "..") for part in raw_parts):
        raise ProjectFormatError(f"Unsafe archive path: {name!r}")
    if len(path.parts) == 0 or ":" in path.parts[0]:
        raise ProjectFormatError(f"Unsafe archive path: {name!r}")
    return path.as_posix()


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _validate_manifest(manifest: Any) -> dict[str, Any]:
    if not isinstance(manifest, dict):
        raise ProjectFormatError("Project manifest must be a JSON object.")
    fmt = manifest.get("format")
    project = manifest.get("project")
    documents = manifest.get("documents")
    if not isinstance(fmt, dict) or fmt.get("id") != FORMAT_ID:
        raise ProjectFormatError("This is not a Flowdesk project.")
    version = fmt.get("version")
    if not isinstance(version, str) or not re.fullmatch(r"1\.\d{1,4}\.\d{1,4}", version):
        raise ProjectFormatError(f"Unsupported Flowdesk format version: {version!r}")
    if tuple(map(int, version.split("."))) > tuple(map(int, FORMAT_VERSION.split("."))):
        raise ProjectFormatError(f"Project format version {version} is newer than this reader.")
    if not isinstance(project, dict) or not isinstance(project.get("id"), str):
        raise ProjectFormatError("Project identity is missing or invalid.")
    try:
        uuid.UUID(project["id"])
    except (ValueError, AttributeError, TypeError) as error:
        raise ProjectFormatError("Project identity must be a valid UUID.") from error
    if not isinstance(project.get("name"), str) or not project["name"].strip():
        raise ProjectFormatError("Project name is missing or invalid.")
    for timestamp_key in ("created_utc", "modified_utc"):
        timestamp = project.get(timestamp_key)
        if not isinstance(timestamp, str):
            raise ProjectFormatError(f"Project {timestamp_key} timestamp is missing or invalid.")
        try:
            parsed = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
        except ValueError as error:
            raise ProjectFormatError(f"Project {timestamp_key} timestamp is invalid.") from error
        if parsed.tzinfo is None:
            raise ProjectFormatError(f"Project {timestamp_key} timestamp must include a timezone.")
    if not isinstance(documents, dict):
        raise ProjectFormatError("Project document index is missing or contains unknown Studios.")
    if documents == DOCUMENT_PATHS:
        expected_documents = DOCUMENT_PATHS
    elif documents == LEGACY_DOCUMENT_PATHS:
        expected_documents = LEGACY_DOCUMENT_PATHS
    else:
        raise ProjectFormatError("Project document index is missing or contains unknown Studios.")
    minimum_reader = fmt.get("min_reader_version")
    if not isinstance(minimum_reader, str) or not re.fullmatch(r"1\.\d+\.\d+", minimum_reader):
        raise ProjectFormatError("This project requires an unsupported Flowdesk reader version.")
    if tuple(map(int, minimum_reader.split("."))) > tuple(map(int, FORMAT_VERSION.split("."))):
        raise ProjectFormatError("This project requires a newer Flowdesk reader.")
    features = manifest.get("features", {})
    if not isinstance(features, dict):
        raise ProjectFormatError("Project feature declarations are invalid.")
    required_features = features.get("required")
    optional_features = features.get("optional")
    if (not isinstance(required_features, list)
            or any(not isinstance(item, str) or not item for item in required_features)):
        raise ProjectFormatError("Required feature declarations are invalid.")
    if (not isinstance(optional_features, list)
            or any(not isinstance(item, str) or not item for item in optional_features)):
        raise ProjectFormatError("Optional feature declarations are invalid.")
    if required_features:
        raise ProjectFormatError("This project declares required features not supported by this reader.")
    for studio, expected_path in expected_documents.items():
        if documents.get(studio) != expected_path:
            raise ProjectFormatError(f"Invalid document path for {studio}.")
    checksums = manifest.get("checksums", {})
    if not isinstance(checksums, dict):
        raise ProjectFormatError("Manifest checksums must be an object.")
    if MANIFEST_PATH in checksums:
        raise ProjectFormatError("The manifest cannot checksum itself.")
    for name, digest in checksums.items():
        _safe_name(name)
        if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
            raise ProjectFormatError(f"Invalid SHA-256 checksum for {name!r}.")
    return manifest


class ProjectArchive:
    """Create, inspect and read .flowdesk containers.

    Documents are JSON-compatible Python values. Assets are raw bytes keyed
    by safe relative archive paths, normally under assets/.
    """

    @staticmethod
    def new_project(name: str = "Untitled Project") -> dict[str, Any]:
        now = _utc_now()
        return {
            "format": {
                "id": FORMAT_ID,
                "version": FORMAT_VERSION,
                "min_reader_version": FORMAT_VERSION,
            },
            "project": {
                "id": str(uuid.uuid4()),
                "name": name.strip() or "Untitled Project",
                "created_utc": now,
                "modified_utc": now,
            },
            "documents": dict(DOCUMENT_PATHS),
            "features": {"required": [], "optional": []},
            "checksums": {},
        }

    @classmethod
    def write(
        cls,
        destination: str | Path,
        documents: Mapping[str, Any],
        *,
        name: str = "Untitled Project",
        project_id: str | None = None,
        assets: Mapping[str, bytes] | None = None,
        extra_entries: Mapping[str, bytes] | None = None,
        created_utc: str | None = None,
    ) -> dict[str, Any]:
        """Write a complete project through a same-directory temporary file."""
        target = Path(destination)
        target.parent.mkdir(parents=True, exist_ok=True)
        if not isinstance(name, str):
            raise ProjectFormatError("Project name must be text.")
        manifest = cls.new_project(name)
        if project_id:
            try:
                manifest["project"]["id"] = str(uuid.UUID(project_id))
            except (ValueError, AttributeError, TypeError) as error:
                raise ProjectFormatError("Project identity must be a valid UUID.") from error
        if created_utc:
            if not isinstance(created_utc, str) or not created_utc.strip():
                raise ProjectFormatError("Project creation time must be a non-empty timestamp.")
            manifest["project"]["created_utc"] = created_utc
        payloads: dict[str, bytes] = {}
        for studio, path in DOCUMENT_PATHS.items():
            value = documents.get(studio, {})
            try:
                payloads[path] = _json_bytes(value)
            except (TypeError, ValueError) as error:
                raise ProjectFormatError(f"Document {studio!r} is not JSON-compatible: {error}") from error
        for source in (assets or {}, extra_entries or {}):
            for raw_name, content in source.items():
                name_checked = _safe_name(raw_name)
                if name_checked == MANIFEST_PATH or name_checked in payloads:
                    raise ProjectFormatError(f"Reserved project entry: {name_checked}")
                if not isinstance(content, bytes):
                    raise ProjectFormatError(f"Entry {name_checked!r} must contain bytes.")
                if name_checked in payloads:
                    raise ProjectFormatError(f"Duplicate project entry: {name_checked}")
                payloads[name_checked] = content
        manifest["project"]["modified_utc"] = _utc_now()
        manifest["checksums"] = {path: _sha256(data) for path, data in sorted(payloads.items())}

        temp_path: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(
                prefix=f".{target.name}.", suffix=".tmp", dir=target.parent, delete=False
            ) as handle:
                temp_path = Path(handle.name)
            with zipfile.ZipFile(temp_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6, allowZip64=True) as archive:
                archive.writestr(MANIFEST_PATH, _json_bytes(manifest))
                for path, data in sorted(payloads.items()):
                    archive.writestr(path, data, compress_type=zipfile.ZIP_DEFLATED)
            # Re-open and validate the finished temporary archive before replacement.
            cls.read(temp_path)
            os.replace(temp_path, target)
            temp_path = None
        except (OSError, zipfile.BadZipFile, TypeError, ValueError) as error:
            raise ProjectFormatError(f"Could not write project: {error}") from error
        finally:
            if temp_path is not None:
                try:
                    temp_path.unlink(missing_ok=True)
                except OSError:
                    pass
        return manifest

    @classmethod
    def read(cls, source: str | Path) -> dict[str, Any]:
        """Read and validate a project without extracting archive entries."""
        path = Path(source)
        try:
            if path.stat().st_size > ProjectLimits.MAX_ARCHIVE_BYTES:
                raise ProjectFormatError("Project archive exceeds the size limit.")
            with zipfile.ZipFile(path, "r") as archive:
                infos = archive.infolist()
                if len(infos) > ProjectLimits.MAX_ENTRIES:
                    raise ProjectFormatError("Project contains too many archive entries.")
                seen: set[str] = set()
                total = 0
                for info in infos:
                    name = _safe_name(info.filename)
                    if name in seen:
                        raise ProjectFormatError(f"Duplicate archive entry: {name}")
                    seen.add(name)
                    if info.is_dir():
                        continue
                    if info.compress_type not in SUPPORTED_COMPRESSION:
                        raise ProjectFormatError(f"Unsupported compression method for {name}.")
                    if info.flag_bits & 0x1:
                        raise ProjectFormatError(f"Encrypted archive entries are not supported: {name}")
                    if info.file_size > ProjectLimits.MAX_ENTRY_BYTES:
                        raise ProjectFormatError(f"Archive entry is too large: {name}")
                    total += info.file_size
                    if total > ProjectLimits.MAX_TOTAL_UNCOMPRESSED_BYTES:
                        raise ProjectFormatError("Project expands beyond the total size limit.")
                    # Unix symlink entries are not valid project payloads.
                    mode = (info.external_attr >> 16) & 0xFFFF
                    if (mode & 0o170000) == 0o120000:
                        raise ProjectFormatError(f"Symbolic links are not allowed: {name}")
                if MANIFEST_PATH not in seen:
                    raise ProjectFormatError("Project manifest is missing.")
                if any(info.is_dir() for info in infos):
                    raise ProjectFormatError("Directory entries are not allowed in Flowdesk projects.")
                manifest_info = archive.getinfo(MANIFEST_PATH)
                if manifest_info.file_size > ProjectLimits.MAX_MANIFEST_BYTES:
                    raise ProjectFormatError("Project manifest is too large.")
                try:
                    manifest = json.loads(archive.read(MANIFEST_PATH).decode("utf-8"))
                except (UnicodeDecodeError, json.JSONDecodeError) as error:
                    raise ProjectFormatError("Project manifest is not valid UTF-8 JSON.") from error
                _validate_manifest(manifest)
                expected_entries = set(manifest["checksums"]) | {MANIFEST_PATH}
                if seen != expected_entries:
                    unexpected = sorted(seen - expected_entries)
                    missing = sorted(expected_entries - seen)
                    raise ProjectFormatError(
                        f"Archive entry index mismatch (unexpected={unexpected}, missing={missing})."
                    )
                entries: dict[str, bytes] = {}
                for name in seen:
                    if name == MANIFEST_PATH:
                        continue
                    data = archive.read(name)
                    expected = manifest.get("checksums", {}).get(name)
                    if expected is None:
                        raise ProjectFormatError(f"Missing checksum: {name}")
                    if _sha256(data) != expected:
                        raise ProjectFormatError(f"Checksum mismatch: {name}")
                    entries[name] = data
                for studio, entry_path in manifest["documents"].items():
                    if entry_path not in entries:
                        raise ProjectFormatError(f"Required Studio document is missing: {studio}")
                    try:
                        json.loads(entries[entry_path].decode("utf-8"))
                    except (UnicodeDecodeError, json.JSONDecodeError) as error:
                        raise ProjectFormatError(f"Studio document is invalid JSON: {studio}") from error
                return {"manifest": manifest, "entries": entries}
        except ProjectFormatError:
            raise
        except (OSError, zipfile.BadZipFile, KeyError, RuntimeError, EOFError, zlib.error) as error:
            raise ProjectFormatError(f"Could not read project: {error}") from error
