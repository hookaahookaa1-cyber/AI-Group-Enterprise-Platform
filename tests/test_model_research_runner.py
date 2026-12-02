import sqlite3
import unittest
from datetime import datetime, timezone

from ai_group_platform.model_research_fetcher import OfficialModelSourceFetcher
from ai_group_platform.model_research_runner import run_model_research_once


class ModelResearchRunnerTests(unittest.TestCase):
    def test_one_shot_runner_rejects_caller_transaction_before_runtime_composition(self):
        connection = sqlite3.connect(":memory:")
        connection.execute(
            "CREATE TABLE constructor_guard_sentinel (value TEXT PRIMARY KEY)"
        )
        connection.commit()
        connection.execute("BEGIN")
        connection.execute(
            "INSERT INTO constructor_guard_sentinel (value) VALUES (?)", ("preserve-me",)
        )
        try:
            with self.assertRaisesRegex(RuntimeError, "idle connection"):
                run_model_research_once(
                    connection,
                    actor_id="system:test-runner",
                    business_id="AI-GROUP",
                )
            self.assertTrue(connection.in_transaction)
            self.assertEqual(
                ("preserve-me",),
                connection.execute(
                    "SELECT value FROM constructor_guard_sentinel"
                ).fetchone(),
            )
            connection.rollback()
            self.assertIsNone(connection.execute(
                "SELECT value FROM constructor_guard_sentinel"
            ).fetchone())
        finally:
            connection.close()

    def test_one_shot_runner_registers_without_network_then_executes_due_sources(self):
        now = datetime(2026, 11, 27, 12, tzinfo=timezone.utc)
        connection = sqlite3.connect(":memory:")
        requests = []

        def transport(url, headers, timeout):
            requests.append(url)
            return 200, {"Content-Type": "text/html", "ETag": '"runner-v1"'}, b"official docs"

        fetcher = OfficialModelSourceFetcher(
            allowed_hosts={
                "aistudio.google.com", "developers.openai.com",
                "platform.openai.com", "platform.claude.com",
            },
            transport=transport,
            clock=lambda: now,
        )
        try:
            configured = run_model_research_once(
                connection,
                actor_id="system:test-runner",
                business_id="AI-GROUP",
                now=now,
                execute=False,
                fetcher=fetcher,
            )
            self.assertEqual(configured.sources_registered, 6)
            self.assertEqual(configured.schedules_registered, 6)
            self.assertFalse(configured.executed)
            self.assertEqual(requests, [])

            executed = run_model_research_once(
                connection,
                actor_id="system:test-runner",
                business_id="AI-GROUP",
                now=now,
                execute=True,
                fetcher=fetcher,
            )
            self.assertTrue(executed.executed)
            self.assertEqual(executed.events_published, 6)
            self.assertEqual(executed.events_claimed, 6)
            self.assertEqual(executed.events_acknowledged, 6)
            self.assertEqual(executed.events_retried, 0)
            self.assertEqual(len(requests), 6)
        finally:
            connection.close()


if __name__ == "__main__":
    unittest.main()
