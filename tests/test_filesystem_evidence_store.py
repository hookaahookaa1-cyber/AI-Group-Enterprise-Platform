import tempfile
import unittest
from pathlib import Path

from group_foundation.errors import DuplicateRecordError, InvalidRecordError, RecordNotFoundError
from group_foundation.filesystem_evidence_store import FileSystemEvidenceContentStore


def _mkdir_private_parts(root, parts):
    current = Path(root)
    for part in parts:
        current = current / part
        current.mkdir(mode=0o700, exist_ok=True)


class FileSystemEvidenceContentStoreTests(unittest.TestCase):
    def test_scoped_filesystem_objects_are_partitioned_and_listed_with_checksums(self):
        import hashlib
        with tempfile.TemporaryDirectory() as directory:
            store = FileSystemEvidenceContentStore(directory)
            receipt = store.put_scoped("business:B-1", "evidence/quote", b"scoped bytes")
            self.assertEqual(hashlib.sha256(b"scoped bytes").hexdigest(), receipt.sha256)
            self.assertEqual(b"scoped bytes", store.get_scoped("business:B-1", "evidence/quote"))
            with self.assertRaises(RecordNotFoundError):
                store.get_scoped("business:B-2", "evidence/quote")
            listed = store.list_scoped("business:B-1", prefix="evidence/")
            self.assertEqual(["evidence/quote"], [item.storage_key for item in listed])
            self.assertEqual(receipt.sha256, listed[0].sha256)
            self.assertFalse(store.capabilities.encryption_at_rest)
            self.assertFalse(store.capabilities.retention_enforced)
            self.assertFalse(store.capabilities.signed_download_urls)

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
            for key in ("../outside", "/tmp/outside", "evidence/../../outside", r"evidence\\outside", ".", "./", "evidence/"):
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
            mode = Path(directory, *store._parts("evidence/private")).stat().st_mode & 0o777
            self.assertEqual(0o600, mode)

    def test_put_rejects_parent_symlink_escaping_store(self):
        import os
        if os.name != "posix":
            self.skipTest("Symlink semantics are platform-specific")
        with tempfile.TemporaryDirectory() as directory, tempfile.TemporaryDirectory() as outside:
            store = FileSystemEvidenceContentStore(directory)
            parts = store._parts("evidence/outside-item")
            _mkdir_private_parts(directory, parts[:-2])
            evidence_dir = Path(directory, *parts[:-1])
            evidence_dir.symlink_to(outside, target_is_directory=True)
            with self.assertRaises(InvalidRecordError):
                store.put("evidence/outside-item", b"must not escape")
            self.assertFalse(Path(outside, "outside-item").exists())

    def test_get_and_delete_reject_parent_symlink_escaping_store(self):
        import os
        if os.name != "posix":
            self.skipTest("Symlink semantics are platform-specific")
        with tempfile.TemporaryDirectory() as directory, tempfile.TemporaryDirectory() as outside:
            store = FileSystemEvidenceContentStore(directory)
            Path(outside, "item").write_bytes(b"outside")
            parts = store._parts("evidence/item")
            _mkdir_private_parts(directory, parts[:-2])
            evidence_dir = Path(directory, *parts[:-1])
            evidence_dir.symlink_to(outside, target_is_directory=True)
            with self.assertRaises(InvalidRecordError):
                store.get("evidence/item")
            with self.assertRaises(InvalidRecordError):
                store.delete("evidence/item")
            self.assertEqual(b"outside", Path(outside, "item").read_bytes())

    def test_get_and_delete_reject_final_symlink_escaping_store(self):
        import os
        if os.name != "posix":
            self.skipTest("Symlink semantics are platform-specific")
        with tempfile.TemporaryDirectory() as directory, tempfile.TemporaryDirectory() as outside:
            store = FileSystemEvidenceContentStore(directory)
            outside_file = Path(outside, "secret")
            outside_file.write_bytes(b"outside")
            parts = store._parts("evidence/linked")
            _mkdir_private_parts(directory, parts[:-1])
            evidence_dir = Path(directory, *parts[:-1])
            (evidence_dir / "linked").symlink_to(outside_file)
            with self.assertRaises(InvalidRecordError):
                store.get("evidence/linked")
            with self.assertRaises(InvalidRecordError):
                store.delete("evidence/linked")
            self.assertEqual(b"outside", outside_file.read_bytes())

    def test_put_does_not_replace_or_follow_existing_final_symlink(self):
        import os
        if os.name != "posix":
            self.skipTest("Symlink semantics are platform-specific")
        with tempfile.TemporaryDirectory() as directory, tempfile.TemporaryDirectory() as outside:
            store = FileSystemEvidenceContentStore(directory)
            outside_file = Path(outside, "secret")
            outside_file.write_bytes(b"outside")
            parts = store._parts("evidence/linked")
            _mkdir_private_parts(directory, parts[:-1])
            evidence_dir = Path(directory, *parts[:-1])
            (evidence_dir / "linked").symlink_to(outside_file)
            with self.assertRaises(DuplicateRecordError):
                store.put("evidence/linked", b"replacement")
            self.assertEqual(b"outside", outside_file.read_bytes())


    def test_descriptor_relative_write_is_not_redirected_by_parent_symlink_swap(self):
        import os
        if os.name != "posix":
            self.skipTest("Descriptor-relative POSIX operations are required")
        with tempfile.TemporaryDirectory() as directory, tempfile.TemporaryDirectory() as outside:
            class SwappingStore(FileSystemEvidenceContentStore):
                def _open_parent(self, parts, *, create):
                    parent_fd, filename = super()._open_parent(parts, create=create)
                    if create and len(parts) >= 4 and parts[-2] == "evidence":
                        evidence_dir = Path(directory, *parts[:-1])
                        pinned_dir = evidence_dir.with_name("evidence-pinned")
                        if not pinned_dir.exists():
                            os.rename(evidence_dir, pinned_dir)
                            evidence_dir.symlink_to(outside, target_is_directory=True)
                    return parent_fd, filename

            store = SwappingStore(directory)
            store.put("evidence/item", b"anchored")
            # The operation remains anchored to the already-open directory,
            # not the replacement symlink that now occupies its former name.
            self.assertFalse(Path(outside, "item").exists())
            physical_parts = store._parts("evidence/item")
            self.assertEqual(b"anchored", Path(directory, *physical_parts[:-2], "evidence-pinned", "item").read_bytes())

    def test_store_rejects_group_or_world_accessible_root(self):
        import os
        if os.name != "posix":
            self.skipTest("POSIX directory permission semantics are required")
        with tempfile.TemporaryDirectory() as directory:
            os.chmod(directory, 0o750)
            with self.assertRaises(InvalidRecordError):
                FileSystemEvidenceContentStore(directory)

    def test_store_close_releases_root_and_disables_operations(self):
        with tempfile.TemporaryDirectory() as directory:
            store = FileSystemEvidenceContentStore(directory)
            store.close()
            store.close()
            with self.assertRaises(InvalidRecordError):
                store.get("evidence/item")


    def test_nested_parent_symlink_cannot_escape_store(self):
        import os
        if os.name != "posix":
            self.skipTest("POSIX symlink semantics are required")
        with tempfile.TemporaryDirectory() as directory, tempfile.TemporaryDirectory() as outside:
            store = FileSystemEvidenceContentStore(directory)
            Path(outside, "item").write_bytes(b"outside")
            parts = store._parts("evidence/nested/item")
            _mkdir_private_parts(directory, parts[:-2])
            evidence_dir = Path(directory, *parts[:-2])
            (evidence_dir / "nested").symlink_to(outside, target_is_directory=True)
            with self.assertRaises(InvalidRecordError):
                store.get("evidence/nested/item")
            with self.assertRaises(InvalidRecordError):
                store.delete("evidence/nested/item")
            with self.assertRaises(InvalidRecordError):
                store.put("evidence/nested/new-item", b"must not escape")
            self.assertEqual(b"outside", Path(outside, "item").read_bytes())
            self.assertFalse(Path(outside, "new-item").exists())


    def test_concurrent_puts_publish_exactly_one_value_for_same_key(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier
        with tempfile.TemporaryDirectory() as directory:
            store = FileSystemEvidenceContentStore(directory)
            barrier = Barrier(2)

            def publish(value):
                barrier.wait()
                try:
                    store.put("evidence/concurrent", value)
                    return "stored"
                except DuplicateRecordError:
                    return "duplicate"

            with ThreadPoolExecutor(max_workers=2) as pool:
                outcomes = list(pool.map(publish, (b"first", b"second")))
            self.assertCountEqual(["stored", "duplicate"], outcomes)
            self.assertIn(store.get("evidence/concurrent"), (b"first", b"second"))


    def test_store_rejects_untrusted_writable_root_parent(self):
        import os
        if os.name != "posix":
            self.skipTest("POSIX directory permission semantics are required")
        with tempfile.TemporaryDirectory() as directory:
            os.chmod(directory, 0o777)
            with self.assertRaises(InvalidRecordError):
                FileSystemEvidenceContentStore(Path(directory, "evidence-root"))


if __name__ == "__main__":
    unittest.main()
