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


if __name__ == "__main__":
    unittest.main()
