"""Filesystem-backed evidence content adapter for local/reference deployments.

This adapter is not a production object-storage decision. Production use still
requires an approved storage service, encryption, malware scanning, retention,
access controls, backup and operational monitoring.
"""
from __future__ import annotations

import os
import tempfile
from pathlib import Path, PurePosixPath

from .errors import DuplicateRecordError, InvalidRecordError, RecordNotFoundError


class FileSystemEvidenceContentStore:
    """Persist evidence bytes beneath a dedicated root without accepting paths."""

    def __init__(self, root: str | Path) -> None:
        self.root = Path(root).expanduser().resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def _target(self, storage_key: str) -> Path:
        if not isinstance(storage_key, str) or not storage_key or "\x00" in storage_key or "\\" in storage_key:
            raise InvalidRecordError("Evidence storage key must be a non-empty relative POSIX path")
        key = PurePosixPath(storage_key)
        if key.is_absolute() or any(part in {"", ".", ".."} for part in key.parts):
            raise InvalidRecordError("Evidence storage key must not escape the configured root")
        target = self.root.joinpath(*key.parts)
        resolved_parent = target.parent.resolve()
        try:
            resolved_parent.relative_to(self.root)
        except ValueError as error:
            raise InvalidRecordError("Evidence storage key resolves outside the configured root") from error
        return resolved_parent / target.name

    def put(self, storage_key: str, content: bytes) -> None:
        if not isinstance(content, bytes) or not content:
            raise InvalidRecordError("Evidence content must be non-empty bytes")
        target = self._target(storage_key)
        target.parent.mkdir(parents=True, exist_ok=True)
        # Revalidate after directory creation to guard against unexpected links.
        target = self._target(storage_key)
        temporary_path = None
        try:
            with tempfile.NamedTemporaryFile(mode="wb", dir=target.parent, prefix=".evidence-", delete=False) as stream:
                temporary_path = Path(stream.name)
                os.chmod(temporary_path, 0o600)
                stream.write(content)
                stream.flush()
                os.fsync(stream.fileno())
            # Hard-link publication is atomic and fails rather than overwriting an existing key.
            os.link(temporary_path, target)
            temporary_path.unlink()
            temporary_path = None
            directory_fd = os.open(target.parent, os.O_RDONLY)
            try:
                os.fsync(directory_fd)
            finally:
                os.close(directory_fd)
        except FileExistsError as error:
            raise DuplicateRecordError("Evidence storage key already exists") from error
        finally:
            if temporary_path is not None:
                temporary_path.unlink(missing_ok=True)

    def get(self, storage_key: str) -> bytes:
        target = self._target(storage_key)
        try:
            resolved = target.resolve(strict=True)
            resolved.relative_to(self.root)
        except FileNotFoundError as error:
            raise RecordNotFoundError("Evidence content not found in configured store") from error
        except ValueError as error:
            raise InvalidRecordError("Evidence storage key resolves outside the configured root") from error
        if not resolved.is_file():
            raise RecordNotFoundError("Evidence content not found in configured store")
        return resolved.read_bytes()

    def delete(self, storage_key: str) -> None:
        target = self._target(storage_key)
        try:
            resolved = target.resolve(strict=True)
            resolved.relative_to(self.root)
        except FileNotFoundError:
            return
        except ValueError as error:
            raise InvalidRecordError("Evidence storage key resolves outside the configured root") from error
        if resolved.is_file():
            resolved.unlink()
