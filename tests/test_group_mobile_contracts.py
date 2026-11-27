"""Mobile and Telegram adapter contract tests."""

import unittest

from group_operating_systems.mobile import (
    CommandSource,
    MobileDashboardSnapshot,
    TelegramIncomingMessage,
    TelegramNormalizationError,
    TelegramUpdateAdapter,
)


class TelegramUpdateAdapterTests(unittest.TestCase):
    def test_normalizes_paired_command_with_stable_idempotency(self):
        message = TelegramIncomingMessage(
            update_id=12345,
            paired_actor_ref="paired-actor:EMP-005",
            text="/task_status BUS-001",
            received_at="2026-11-27T08:00:00Z",
            business_id="BUS-001",
        )
        first = TelegramUpdateAdapter.normalize(message)
        second = TelegramUpdateAdapter.normalize(message)
        self.assertEqual(first.source, CommandSource.TELEGRAM)
        self.assertEqual(first.command_name, "task_status")
        self.assertEqual(first.arguments, ("BUS-001",))
        self.assertEqual(first.idempotency_key, second.idempotency_key)
        self.assertEqual(first.command_id, "tg:12345")
        self.assertEqual(first.paired_actor_ref, "paired-actor:EMP-005")

    def test_unpaired_sender_is_rejected(self):
        message = TelegramIncomingMessage(
            update_id=12346,
            paired_actor_ref=None,
            text="/status",
            received_at="2026-11-27T08:00:00Z",
        )
        with self.assertRaises(TelegramNormalizationError):
            TelegramUpdateAdapter.normalize(message)

    def test_non_command_and_malformed_update_are_rejected(self):
        for text in ("hello", "/bad command !", ""):
            message = TelegramIncomingMessage(
                update_id=12347,
                paired_actor_ref="paired-actor:EMP-005",
                text=text,
                received_at="2026-11-27T08:00:00Z",
            )
            with self.assertRaises(TelegramNormalizationError):
                TelegramUpdateAdapter.normalize(message)

    def test_dashboard_counts_reject_boolean_and_negative_values(self):
        with self.assertRaises(ValueError):
            MobileDashboardSnapshot(
                group_id="GRP-001",
                generated_at="2026-11-27T08:00:00Z",
                open_tasks=True,
                overdue_tasks=0,
                pending_approvals=0,
                active_incidents=0,
            )
        with self.assertRaises(ValueError):
            MobileDashboardSnapshot(
                group_id="GRP-001",
                generated_at="2026-11-27T08:00:00Z",
                open_tasks=0,
                overdue_tasks=-1,
                pending_approvals=0,
                active_incidents=0,
            )


if __name__ == "__main__":
    unittest.main()
