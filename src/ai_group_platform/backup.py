"""Fail-closed SQLite reference backup and restore utilities."""
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import os
from pathlib import Path
import sqlite3
import stat
import tempfile

class BackupError(RuntimeError):
    pass

@dataclass(frozen=True, slots=True)
class BackupManifest:
    sha256: str
    size_bytes: int
    created_at: datetime
    integrity_result: str

class SQLiteBackupManager:
    """Local reference backup adapter; encryption and remote retention are not provided."""
    @staticmethod
    def _digest(path: Path) -> str:
        digest=hashlib.sha256()
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024*1024), b""): digest.update(chunk)
        return digest.hexdigest()
    @staticmethod
    def _integrity(connection: sqlite3.Connection) -> str:
        rows=connection.execute("PRAGMA integrity_check").fetchall()
        result=";".join(str(row[0]) for row in rows)
        if result!="ok": raise BackupError("SQLite integrity check failed")
        return result
    @staticmethod
    def _publish_no_overwrite(temp_path: Path, destination: Path) -> None:
        try:
            os.link(temp_path,destination)
        except FileExistsError as exc:
            raise BackupError("destination already exists") from exc
        except OSError as exc:
            raise BackupError("atomic no-overwrite publication is unavailable") from exc
        finally:
            try: temp_path.unlink(missing_ok=True)
            except OSError: pass
    @staticmethod
    def _temporary_path(destination: Path) -> Path:
        if not destination.parent.is_dir(): raise BackupError("destination parent directory must exist")
        if os.path.lexists(destination): raise BackupError("destination already exists")
        fd,name=tempfile.mkstemp(prefix="."+destination.name+".",suffix=".tmp",dir=destination.parent)
        os.close(fd)
        return Path(name)
    @staticmethod
    def _manifest(path: Path, integrity: str) -> BackupManifest:
        stat=path.stat()
        return BackupManifest(SQLiteBackupManager._digest(path),stat.st_size,datetime.now(timezone.utc),integrity)
    def create_backup(self, source: sqlite3.Connection, destination: str|Path) -> BackupManifest:
        destination=Path(destination)
        if source.in_transaction: raise BackupError("source connection has an active transaction")
        temp=self._temporary_path(destination)
        target=None
        try:
            target=sqlite3.connect(temp)
            source.backup(target)
            integrity=self._integrity(target)
            target.close(); target=None
            os.chmod(temp,0o600)
            with temp.open("rb") as stream: os.fsync(stream.fileno())
            manifest=self._manifest(temp,integrity)
            self._publish_no_overwrite(temp,destination)
            return manifest
        except Exception:
            if target is not None: target.close()
            temp.unlink(missing_ok=True)
            raise
    def verify_backup(self, backup_path: str|Path, *, expected_sha256: str|None=None) -> BackupManifest:
        path=Path(backup_path)
        if not path.is_file() or path.is_symlink(): raise BackupError("backup file is unavailable or unsafe")
        digest=self._digest(path)
        if expected_sha256 is not None and digest.lower()!=expected_sha256.lower(): raise BackupError("backup checksum mismatch")
        source=None
        try:
            source=sqlite3.connect(path.as_uri()+"?mode=ro",uri=True)
            integrity=self._integrity(source)
        except sqlite3.DatabaseError as exc:
            raise BackupError("backup is not a readable SQLite database") from exc
        finally:
            if source is not None: source.close()
        return BackupManifest(digest,path.stat().st_size,datetime.now(timezone.utc),integrity)
    def _create_verified_snapshot(
        self, source_path: Path, snapshot_path: Path, *, expected_sha256: str,
    ) -> BackupManifest:
        """Copy once, then verify and restore only from those exact staged bytes."""
        flags = os.O_RDONLY | getattr(os, "O_BINARY", 0)
        if hasattr(os, "O_NOFOLLOW"):
            flags |= os.O_NOFOLLOW
        try:
            source_fd = os.open(source_path, flags)
        except OSError as exc:
            raise BackupError("backup file is unavailable or unsafe") from exc

        try:
            opened_stat = os.fstat(source_fd)
            try:
                path_stat = source_path.lstat()
            except OSError as exc:
                raise BackupError("backup file is unavailable or unsafe") from exc
            if (
                not stat.S_ISREG(opened_stat.st_mode)
                or not stat.S_ISREG(path_stat.st_mode)
                or (opened_stat.st_dev, opened_stat.st_ino)
                != (path_stat.st_dev, path_stat.st_ino)
            ):
                raise BackupError("backup file changed or is not a regular file")

            digest = hashlib.sha256()
            size_bytes = 0
            with os.fdopen(source_fd, "rb") as source_stream:
                source_fd = -1
                with snapshot_path.open("wb") as snapshot_stream:
                    for chunk in iter(lambda: source_stream.read(1024 * 1024), b""):
                        digest.update(chunk)
                        size_bytes += len(chunk)
                        snapshot_stream.write(chunk)
                    snapshot_stream.flush()
                    os.fsync(snapshot_stream.fileno())
            os.chmod(snapshot_path, 0o600)

            actual_sha256 = digest.hexdigest()
            if actual_sha256.lower() != expected_sha256.lower():
                raise BackupError("backup checksum mismatch")

            verified_source = None
            try:
                verified_source = sqlite3.connect(
                    snapshot_path.as_uri() + "?mode=ro", uri=True
                )
                integrity = self._integrity(verified_source)
            except sqlite3.DatabaseError as exc:
                raise BackupError("backup is not a readable SQLite database") from exc
            finally:
                if verified_source is not None:
                    verified_source.close()

            return BackupManifest(
                actual_sha256, size_bytes, datetime.now(timezone.utc), integrity
            )
        except OSError as exc:
            raise BackupError("backup could not be snapshotted safely") from exc
        finally:
            if source_fd >= 0:
                os.close(source_fd)

    def restore_backup(self, backup_path: str|Path, destination: str|Path, *, expected_sha256: str) -> BackupManifest:
        source_path=Path(backup_path); destination=Path(destination)
        temp=self._temporary_path(destination)
        snapshot_path=None
        source=target=None
        try:
            snapshot_fd, snapshot_name = tempfile.mkstemp(
                prefix="."+destination.name+".verified-source.",
                suffix=".tmp",
                dir=destination.parent,
            )
            os.close(snapshot_fd)
            snapshot_path=Path(snapshot_name)
            self._create_verified_snapshot(
                source_path, snapshot_path, expected_sha256=expected_sha256
            )
            source=sqlite3.connect(snapshot_path.as_uri()+"?mode=ro",uri=True)
            target=sqlite3.connect(temp)
            source.backup(target)
            integrity=self._integrity(target)
            target.close(); target=None; source.close(); source=None
            os.chmod(temp,0o600)
            with temp.open("rb") as stream: os.fsync(stream.fileno())
            manifest=self._manifest(temp,integrity)
            self._publish_no_overwrite(temp,destination)
            return manifest
        except Exception:
            if target is not None: target.close()
            if source is not None: source.close()
            temp.unlink(missing_ok=True)
            raise
        finally:
            if snapshot_path is not None:
                snapshot_path.unlink(missing_ok=True)
