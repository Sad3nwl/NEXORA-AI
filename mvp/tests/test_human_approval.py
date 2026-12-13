"""Tests for human approval and audit logging."""
import json
import tempfile
import unittest
from pathlib import Path

from mvp.human_approval.approval import record_human_decision
from mvp.audit.audit_logger import write_audit_event


class HumanApprovalTests(unittest.TestCase):
    def setUp(self):
        self.recommendation = {
            "incident_id": "INC-100",
            "risk_level": "HIGH",
            "recommended_action": "Prioritize technical review",
            "requires_human_approval": True,
        }

    def test_approve_is_recorded_without_execution(self):
        result = record_human_decision(self.recommendation, "approve", "reviewer1")
        self.assertEqual(result["approval_status"], "APPROVED")
        self.assertEqual(result["execution_status"], "NOT_EXECUTED")

    def test_reject_is_recorded(self):
        result = record_human_decision(self.recommendation, "reject")
        self.assertEqual(result["approval_status"], "REJECTED")

    def test_invalid_decision_is_rejected(self):
        with self.assertRaises(ValueError):
            record_human_decision(self.recommendation, "maybe")

    def test_audit_event_is_appended_as_jsonl(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "audit.jsonl"
            record = write_audit_event(
                record_human_decision(self.recommendation, "approve"), path
            )
            stored = json.loads(path.read_text(encoding="utf-8").strip())
            self.assertEqual(stored["incident_id"], "INC-100")
            self.assertEqual(stored["approval_status"], "APPROVED")
            self.assertIn("timestamp_utc", record)


if __name__ == "__main__":
    unittest.main()
