import sqlite3
import time
import unittest

from group_foundation.trusted_identity import SQLiteWorkloadCredentialReplayStore


class WorkloadCredentialReplayExpiryTests(unittest.TestCase):
    def test_expired_markers_are_removed_before_consuming_new_credential(self):
        db = sqlite3.connect(":memory:")
        try:
            replay = SQLiteWorkloadCredentialReplayStore(db)
            db.execute(
                "INSERT INTO workload_credential_replays "
                "(issuer,subject,credential_id,expires_at) VALUES (?,?,?,?)",
                ("https://workload.example", "subject-1", "expired-jti", 1),
            )
            db.commit()

            self.assertTrue(
                replay.consume(
                    "https://workload.example",
                    "subject-1",
                    "fresh-jti",
                    int(time.time()) + 60,
                )
            )
            self.assertEqual(
                db.execute(
                    "SELECT COUNT(*) FROM workload_credential_replays "
                    "WHERE issuer=? AND subject=? AND credential_id=?",
                    ("https://workload.example", "subject-1", "expired-jti"),
                ).fetchone()[0],
                0,
            )
            self.assertEqual(
                db.execute(
                    "SELECT COUNT(*) FROM workload_credential_replays "
                    "WHERE issuer=? AND subject=? AND credential_id=?",
                    ("https://workload.example", "subject-1", "fresh-jti"),
                ).fetchone()[0],
                1,
            )
        finally:
            db.close()


    def test_expired_marker_cleanup_failure_rolls_back_and_allows_retry(self):
        db = sqlite3.connect(":memory:")
        try:
            replay = SQLiteWorkloadCredentialReplayStore(db)
            db.execute(
                "INSERT INTO workload_credential_replays "
                "(issuer,subject,credential_id,expires_at) VALUES (?,?,?,?)",
                ("https://workload.example", "subject-1", "expired-jti", 1),
            )
            db.execute(
                """
                CREATE TRIGGER fail_expired_marker_cleanup
                BEFORE DELETE ON workload_credential_replays
                BEGIN
                    SELECT RAISE(ABORT, 'injected cleanup failure');
                END
                """
            )
            db.commit()

            with self.assertRaisesRegex(sqlite3.IntegrityError, "injected cleanup failure"):
                replay.consume(
                    "https://workload.example", "subject-1", "retryable-jti",
                    int(time.time()) + 60,
                )

            self.assertFalse(db.in_transaction)
            self.assertEqual(
                1,
                db.execute(
                    "SELECT COUNT(*) FROM workload_credential_replays "
                    "WHERE credential_id='expired-jti'"
                ).fetchone()[0],
            )
            self.assertEqual(
                0,
                db.execute(
                    "SELECT COUNT(*) FROM workload_credential_replays "
                    "WHERE credential_id='retryable-jti'"
                ).fetchone()[0],
            )

            db.execute("DROP TRIGGER fail_expired_marker_cleanup")
            self.assertTrue(
                replay.consume(
                    "https://workload.example", "subject-1", "retryable-jti",
                    int(time.time()) + 60,
                )
            )
            self.assertFalse(db.in_transaction)
            self.assertEqual(
                0,
                db.execute(
                    "SELECT COUNT(*) FROM workload_credential_replays "
                    "WHERE credential_id='expired-jti'"
                ).fetchone()[0],
            )
            self.assertEqual(
                1,
                db.execute(
                    "SELECT COUNT(*) FROM workload_credential_replays "
                    "WHERE credential_id='retryable-jti'"
                ).fetchone()[0],
            )
        finally:
            db.close()


    def test_commit_failure_rolls_back_replay_marker_and_allows_retry(self):
        class FailOnceCommitConnection(sqlite3.Connection):
            fail_next_commit = True

            def commit(self):
                if self.fail_next_commit:
                    self.fail_next_commit = False
                    raise sqlite3.OperationalError("injected commit failure")
                return super().commit()

        db = sqlite3.connect(":memory:", factory=FailOnceCommitConnection)
        try:
            replay = SQLiteWorkloadCredentialReplayStore(db)

            with self.assertRaisesRegex(sqlite3.OperationalError, "injected commit failure"):
                replay.consume(
                    "https://workload.example", "subject-1", "retryable-jti",
                    int(time.time()) + 60,
                )

            self.assertFalse(db.in_transaction)
            self.assertEqual(
                db.execute(
                    "SELECT COUNT(*) FROM workload_credential_replays "
                    "WHERE issuer=? AND subject=? AND credential_id=?",
                    ("https://workload.example", "subject-1", "retryable-jti"),
                ).fetchone()[0],
                0,
            )

            self.assertTrue(
                replay.consume(
                    "https://workload.example", "subject-1", "retryable-jti",
                    int(time.time()) + 60,
                )
            )
            self.assertFalse(db.in_transaction)
            self.assertEqual(
                db.execute(
                    "SELECT COUNT(*) FROM workload_credential_replays "
                    "WHERE issuer=? AND subject=? AND credential_id=?",
                    ("https://workload.example", "subject-1", "retryable-jti"),
                ).fetchone()[0],
                1,
            )
        finally:
            db.close()


if __name__ == "__main__":
    unittest.main()
