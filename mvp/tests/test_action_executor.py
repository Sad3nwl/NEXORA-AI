"""Tests for approval-gated local action execution."""
import json
import tempfile
import unittest
from pathlib import Path

from mvp.actions.action_executor import execute_approved_action


class ActionExecutorTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.queue_path = Path(self.temp_dir.name) / "escalation_queue.jsonl"
        self.approved = {
            "incident_id": "IM0035403",
            "risk_level": "CRITICAL",
            "recommended_action": "Escalate for immediate human review",
            "reviewer": "test_operator",
            "approval_status": "APPROVED",
        }

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_approved_action_is_written_to_local_queue(self):
        result = execute_approved_action(self.approved, self.queue_path)

        self.assertEqual(result["execution_status"], "QUEUED")
        self.assertEqual(result["action_type"], "ESCALATE_FOR_HUMAN_REVIEW")
        self.assertFalse(result["external_system_modified"])
        self.assertFalse(result["duplicate"])

        with self.queue_path.open("r", encoding="utf-8") as file:
            stored = json.loads(file.readline())
        self.assertEqual(stored["incident_id"], "IM0035403")
        self.assertEqual(stored["approval_status"], "APPROVED")

    def test_rejected_action_is_not_executed(self):
        rejected = {**self.approved, "approval_status": "REJECTED"}
        with self.assertRaises(PermissionError):
            execute_approved_action(rejected, self.queue_path)
        self.assertFalse(self.queue_path.exists())

    def test_missing_approval_is_not_executed(self):
        pending = {**self.approved, "approval_status": "PENDING"}
        with self.assertRaises(PermissionError):
            execute_approved_action(pending, self.queue_path)
        self.assertFalse(self.queue_path.exists())

    def test_unsupported_action_is_rejected(self):
        unsupported = {
            **self.approved,
            "recommended_action": "Close the incident automatically",
        }
        with self.assertRaises(ValueError):
            execute_approved_action(unsupported, self.queue_path)
        self.assertFalse(self.queue_path.exists())

    def test_duplicate_action_is_not_added_twice(self):
        first = execute_approved_action(self.approved, self.queue_path)
        second = execute_approved_action(self.approved, self.queue_path)

        self.assertFalse(first["duplicate"])
        self.assertTrue(second["duplicate"])
        self.assertEqual(first["action_id"], second["action_id"])

        with self.queue_path.open("r", encoding="utf-8") as file:
            rows = [line for line in file if line.strip()]
        self.assertEqual(len(rows), 1)


if __name__ == "__main__":
    unittest.main()
