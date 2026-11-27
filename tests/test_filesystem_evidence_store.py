import tempfile
import unittest
from pathlib import Path

from group_foundation.errors import DuplicateRecordError, InvalidRecordError, RecordNotFoundError
from group_foundation.filesystem_evidence_store import FileSystemEvidenceContentStore


class FileSystemEvidenceContentStoreTests(unittest.TestCase):
    def test_content_survives_store_recreation(self):
        with tempfile.TemporaryDirectory() as directory:
            first = FileSystemEvidenceContentStore(directory)
            first.put("evidence/quote-1", b"commercial evidence bytes")
            second = FileSystemEvidenceContentStore(directory)
            self.assertEqual(b"commercial evidence bytes", second.get("evidence/quote-1"))

    def test_put_does_not_overwrite_existing_key(self):
        with tempfile.TemporaryDirectory() as directory:
            store = FileSystemEvidenceContentStore(directory)
            store.put("evidence/item", b"original")
            with self.assertRaises(DuplicateRecordError):
                store.put("evidence/item", b"replacement")
            self.assertEqual(b"original", store.get("evidence/item"))

    def test_rejects_absolute_traversal_and_windows_paths(self):
        with tempfile.TemporaryDirectory() as directory:
            store = FileSystemEvidenceContentStore(directory)
            for key in ("../outside", "/tmp/outside", "evidence/../../outside", r"evidence\\outside"):
                with self.subTest(key=key), self.assertRaises(InvalidRecordError):
                    store.put(key, b"bytes")

    def test_missing_content_is_reported(self):
        with tempfile.TemporaryDirectory() as directory:
            store = FileSystemEvidenceContentStore(directory)
            with self.assertRaises(RecordNotFoundError):
                store.get("evidence/missing")

    def test_delete_is_idempotent_and_removes_content(self):
        with tempfile.TemporaryDirectory() as directory:
            store = FileSystemEvidenceContentStore(directory)
            store.put("evidence/item", b"bytes")
            store.delete("evidence/item")
            store.delete("evidence/item")
            with self.assertRaises(RecordNotFoundError):
                store.get("evidence/item")

    def test_file_permissions_are_owner_only_on_posix(self):
        import os
        if os.name != "posix":
            self.skipTest("POSIX permission semantics are not available")
        with tempfile.TemporaryDirectory() as directory:
            store = FileSystemEvidenceContentStore(directory)
            store.put("evidence/private", b"private")
            mode = Path(directory, "evidence", "private").stat().st_mode & 0o777
            self.assertEqual(0o600, mode)


if __name__ == "__main__":
    unittest.main()
