"""Filesystem-backed evidence content adapter for local/reference deployments.

POSIX operations are anchored to directory file descriptors. Every path
component is opened relative to its already-open parent with O_NOFOLLOW, so
untrusted principals without write access to the private service-owned tree
cannot redirect operations through symlink substitution. The service OS user
itself is inside the storage trust boundary.

This adapter is not a production object-storage decision. Production use still
requires an approved storage service, encryption, malware scanning, retention,
access controls, backup and operational monitoring.
"""
from __future__ import annotations

import errno
import os
import secrets
import stat
import threading
from pathlib import Path, PurePosixPath

from .errors import DuplicateRecordError, InvalidRecordError, RecordNotFoundError


class FileSystemEvidenceContentStore:
    """Persist evidence bytes beneath a dedicated root using descriptor-relative I/O."""

    def __init__(self, root: str | Path) -> None:
        root_path = Path(root).expanduser()
        self.root = root_path.resolve()
        for ancestor in (self.root.parent, *self.root.parent.parents):
            try:
                ancestor_mode = ancestor.stat().st_mode
            except FileNotFoundError as error:
                raise InvalidRecordError(
                    "Evidence root ancestors must already exist and be trusted"
                ) from error
            if ancestor_mode & 0o022 and not ancestor_mode & stat.S_ISVTX:
                raise InvalidRecordError(
                    "Evidence root must not be beneath an ancestor writable by untrusted users"
                )
        self.root.mkdir(mode=0o700, exist_ok=True)
        directory_flag = getattr(os, "O_DIRECTORY", 0)
        self._dir_flags = os.O_RDONLY | directory_flag
        self._nofollow = getattr(os, "O_NOFOLLOW", 0)
        if os.name != "posix" or not directory_flag or not self._nofollow or not hasattr(os, "supports_dir_fd"):
            raise InvalidRecordError(
                "Race-resistant evidence storage requires POSIX dir_fd and O_NOFOLLOW support"
            )
        required = (os.open, os.mkdir, os.unlink, os.stat, os.link)
        if any(func not in os.supports_dir_fd for func in required):
            raise InvalidRecordError("Platform lacks required descriptor-relative filesystem operations")
        if os.link not in os.supports_follow_symlinks:
            raise InvalidRecordError("Platform lacks no-follow hard-link publication support")
        self._root_fd = os.open(self.root, self._dir_flags | self._nofollow)
        self._closed = False
        self._lifecycle_lock = threading.Lock()
        try:
            self._validate_private_directory(self._root_fd)
        except Exception:
            os.close(self._root_fd)
            self._closed = True
            raise

    def close(self) -> None:
        """Release the pinned root directory descriptor."""
        with self._lifecycle_lock:
            if not self._closed:
                os.close(self._root_fd)
                self._closed = True

    def __enter__(self) -> "FileSystemEvidenceContentStore":
        with self._lifecycle_lock:
            if self._closed:
                raise InvalidRecordError("Evidence content store is closed")
            return self

    def __exit__(self, exc_type, exc_value, traceback) -> None:
        self.close()

    def _parts(self, storage_key: str) -> tuple[str, ...]:
        if (
            not isinstance(storage_key, str)
            or not storage_key
            or "\x00" in storage_key
            or "\\" in storage_key
        ):
            raise InvalidRecordError("Evidence storage key must be a non-empty relative POSIX path")
        key = PurePosixPath(storage_key)
        if (
            key.is_absolute()
            or not key.parts
            or storage_key.endswith("/")
            or any(part in {"", ".", ".."} for part in key.parts)
        ):
            raise InvalidRecordError("Evidence storage key must not escape the configured root")
        return key.parts

    @staticmethod
    def _validate_private_directory(directory_fd: int) -> None:
        metadata = os.fstat(directory_fd)
        if not stat.S_ISDIR(metadata.st_mode):
            raise InvalidRecordError("Evidence storage path component is not a directory")
        if metadata.st_uid != os.geteuid() or metadata.st_mode & 0o777 != 0o700:
            raise InvalidRecordError(
                "Evidence storage directories must be owned by the service user and private (mode 0700)"
            )

    def _open_parent(self, parts: tuple[str, ...], *, create: bool) -> tuple[int, str]:
        with self._lifecycle_lock:
            if self._closed:
                raise InvalidRecordError("Evidence content store is closed")
            current_fd = os.dup(self._root_fd)
        try:
            for part in parts[:-1]:
                if create:
                    created = False
                    try:
                        os.mkdir(part, 0o700, dir_fd=current_fd)
                        created = True
                    except FileExistsError:
                        pass
                    if created:
                        os.fsync(current_fd)
                try:
                    next_fd = os.open(
                        part,
                        self._dir_flags | self._nofollow,
                        dir_fd=current_fd,
                    )
                except OSError as error:
                    if error.errno in (errno.ELOOP, errno.ENOTDIR):
                        raise InvalidRecordError(
                            "Evidence storage path contains a linked or non-directory component"
                        ) from error
                    raise
                try:
                    self._validate_private_directory(next_fd)
                except Exception:
                    os.close(next_fd)
                    raise
                os.close(current_fd)
                current_fd = next_fd
            return current_fd, parts[-1]
        except Exception:
            os.close(current_fd)
            raise

    @staticmethod
    def _read_all(fd: int) -> bytes:
        chunks: list[bytes] = []
        while True:
            chunk = os.read(fd, 1024 * 1024)
            if not chunk:
                return b"".join(chunks)
            chunks.append(chunk)

    def put(self, storage_key: str, content: bytes) -> None:
        if not isinstance(content, bytes) or not content:
            raise InvalidRecordError("Evidence content must be non-empty bytes")
        parts = self._parts(storage_key)
        parent_fd, filename = self._open_parent(parts, create=True)
        temporary_name = f".evidence-{secrets.token_hex(16)}"
        temporary_fd = None
        try:
            flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | self._nofollow
            temporary_fd = os.open(temporary_name, flags, 0o600, dir_fd=parent_fd)
            view = memoryview(content)
            while view:
                written = os.write(temporary_fd, view)
                if written <= 0:
                    raise OSError("Evidence content write made no forward progress")
                view = view[written:]
            os.fsync(temporary_fd)
            os.close(temporary_fd)
            temporary_fd = None
            try:
                os.link(
                    temporary_name,
                    filename,
                    src_dir_fd=parent_fd,
                    dst_dir_fd=parent_fd,
                    follow_symlinks=False,
                )
            except FileExistsError as error:
                raise DuplicateRecordError("Evidence storage key already exists") from error
            os.unlink(temporary_name, dir_fd=parent_fd)
            os.fsync(parent_fd)
        finally:
            if temporary_fd is not None:
                os.close(temporary_fd)
            try:
                os.unlink(temporary_name, dir_fd=parent_fd)
            except FileNotFoundError:
                pass
            os.close(parent_fd)

    def get(self, storage_key: str) -> bytes:
        parts = self._parts(storage_key)
        try:
            parent_fd, filename = self._open_parent(parts, create=False)
        except FileNotFoundError as error:
            raise RecordNotFoundError("Evidence content not found in configured store") from error
        file_fd = None
        try:
            try:
                file_fd = os.open(filename, os.O_RDONLY | self._nofollow, dir_fd=parent_fd)
            except FileNotFoundError as error:
                raise RecordNotFoundError("Evidence content not found in configured store") from error
            except OSError as error:
                if error.errno == errno.ELOOP:
                    raise InvalidRecordError("Evidence content must not be a symbolic link") from error
                raise
            if not stat.S_ISREG(os.fstat(file_fd).st_mode):
                raise InvalidRecordError("Evidence content must be a regular file")
            return self._read_all(file_fd)
        finally:
            if file_fd is not None:
                os.close(file_fd)
            os.close(parent_fd)

    def delete(self, storage_key: str) -> None:
        parts = self._parts(storage_key)
        try:
            parent_fd, filename = self._open_parent(parts, create=False)
        except FileNotFoundError:
            return
        try:
            try:
                entry = os.stat(filename, dir_fd=parent_fd, follow_symlinks=False)
            except FileNotFoundError:
                return
            if not stat.S_ISREG(entry.st_mode):
                raise InvalidRecordError("Evidence content must be a regular non-symlink file")
            os.unlink(filename, dir_fd=parent_fd)
            os.fsync(parent_fd)
        finally:
            os.close(parent_fd)
