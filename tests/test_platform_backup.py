import os, sqlite3, tempfile, unittest
from unittest import mock
from pathlib import Path
from ai_group_platform.backup import BackupError, SQLiteBackupManager

class SQLiteBackupTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); self.root=Path(self.temp.name); self.source=sqlite3.connect(":memory:"); self.source.execute("CREATE TABLE records(id TEXT PRIMARY KEY,value TEXT NOT NULL)"); self.source.execute("INSERT INTO records VALUES(?,?)",("R1","persisted")); self.source.commit(); self.manager=SQLiteBackupManager()
    def tearDown(self): self.source.close(); self.temp.cleanup()
    def test_backup_verify_and_restore_round_trip(self):
        backup=self.root/"snapshot.sqlite"; manifest=self.manager.create_backup(self.source,backup); verified=self.manager.verify_backup(backup,expected_sha256=manifest.sha256); self.assertEqual(verified.integrity_result,"ok"); restored=self.root/"restored.sqlite"; restored_manifest=self.manager.restore_backup(backup,restored,expected_sha256=manifest.sha256); db=sqlite3.connect(restored); self.assertEqual(db.execute("SELECT value FROM records WHERE id='R1'").fetchone()[0],"persisted"); db.close(); self.assertEqual(restored_manifest.integrity_result,"ok")
    def test_checksum_mismatch_fails_closed(self):
        backup=self.root/"snapshot.sqlite"; self.manager.create_backup(self.source,backup)
        with self.assertRaises(BackupError): self.manager.verify_backup(backup,expected_sha256="0"*64)
    def test_backup_and_restore_never_overwrite_existing_files(self):
        backup=self.root/"snapshot.sqlite"; self.manager.create_backup(self.source,backup)
        with self.assertRaises(BackupError): self.manager.create_backup(self.source,backup)
        target=self.root/"restored.sqlite"; target.write_text("keep")
        with self.assertRaises(BackupError): self.manager.restore_backup(backup,target,expected_sha256=self.manager.verify_backup(backup).sha256)
        self.assertEqual(target.read_text(),"keep")
    def test_source_active_transaction_is_rejected(self):
        self.source.execute("INSERT INTO records VALUES(?,?)",("R2","uncommitted"))
        with self.assertRaises(BackupError): self.manager.create_backup(self.source,self.root/"snapshot.sqlite")
        self.source.rollback()
    def test_corrupt_backup_is_rejected(self):
        backup=self.root/"bad.sqlite"; backup.write_bytes(b"not a database")
        with self.assertRaises(BackupError): self.manager.verify_backup(backup)


    def test_restore_checksum_mismatch_fails_closed_and_cleans_staging_files(self):
        backup=self.root/"snapshot.sqlite"
        self.manager.create_backup(self.source,backup)
        destination=self.root/"restored.sqlite"
        with self.assertRaises(BackupError):
            self.manager.restore_backup(backup,destination,expected_sha256="0"*64)
        self.assertFalse(destination.exists())
        self.assertEqual(list(self.root.glob(".restored.sqlite.verified-source.*.tmp")),[])
        self.assertEqual(list(self.root.glob(".restored.sqlite.*.tmp")),[])

    def test_restore_uses_the_exact_backup_bytes_that_were_verified(self):
        backup=self.root/"snapshot.sqlite"
        manifest=self.manager.create_backup(self.source,backup)
        replacement=self.root/"replacement.sqlite"
        replacement_db=sqlite3.connect(replacement)
        replacement_db.execute("CREATE TABLE records(id TEXT PRIMARY KEY,value TEXT NOT NULL)")
        replacement_db.execute("INSERT INTO records VALUES(?,?)",("R1","replacement"))
        replacement_db.commit()
        replacement_db.close()

        class ReplacingBackupManager(SQLiteBackupManager):
            def _create_verified_snapshot(inner_self, source_path, snapshot_path, *, expected_sha256):
                verified=super()._create_verified_snapshot(
                    source_path,snapshot_path,expected_sha256=expected_sha256
                )
                os.replace(replacement,source_path)
                return verified

        restored=self.root/"restored.sqlite"
        manager=ReplacingBackupManager()
        manager.restore_backup(backup,restored,expected_sha256=manifest.sha256)
        db=sqlite3.connect(restored)
        try:
            value=db.execute("SELECT value FROM records WHERE id='R1'").fetchone()[0]
        finally:
            db.close()
        self.assertEqual(value,"persisted")
        replaced_db=sqlite3.connect(backup)
        try:
            replaced_value=replaced_db.execute("SELECT value FROM records WHERE id='R1'").fetchone()[0]
        finally:
            replaced_db.close()
        self.assertEqual(replaced_value,"replacement")


    def test_backup_integrity_failure_cleans_temporary_file(self):
        destination=self.root/"snapshot.sqlite"
        with unittest.mock.patch.object(
            self.manager,"_integrity",side_effect=BackupError("injected integrity failure")
        ):
            with self.assertRaises(BackupError):
                self.manager.create_backup(self.source,destination)
        self.assertFalse(destination.exists())
        self.assertEqual(list(self.root.glob(".snapshot.sqlite.*.tmp")),[])

    def test_restore_integrity_failure_cleans_temporary_files(self):
        backup=self.root/"snapshot.sqlite"
        manifest=self.manager.create_backup(self.source,backup)
        destination=self.root/"restored.sqlite"
        with unittest.mock.patch.object(
            self.manager,"_integrity",side_effect=["ok",BackupError("injected restore integrity failure")]
        ):
            with self.assertRaises(BackupError):
                self.manager.restore_backup(backup,destination,expected_sha256=manifest.sha256)
        self.assertFalse(destination.exists())
        self.assertEqual(list(self.root.glob(".restored.sqlite.*.tmp")),[])
        self.assertEqual(list(self.root.glob(".restored.sqlite.verified-source.*.tmp")),[])

if __name__=="__main__": unittest.main()
