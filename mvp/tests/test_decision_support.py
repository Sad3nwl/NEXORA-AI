"""Unit tests for the decision support recommendations."""
import unittest

from mvp.agents.decision_support_agent import generate_decision_support


class DecisionSupportAgentTests(unittest.TestCase):
    def test_critical_recommends_escalation_and_requires_approval(self):
        report = {"top_risk_incidents": [{
            "incident_id": "INC-1",
            "risk_level": "CRITICAL",
            "evidence": ["Priority is 1"],
        }]}
        result = generate_decision_support(report)
        recommendation = result["recommendations"][0]
        self.assertEqual(recommendation["recommended_action"], "Escalate for immediate human review")
        self.assertTrue(recommendation["requires_human_approval"])
        self.assertEqual(recommendation["execution_status"], "NOT_EXECUTED")

    def test_reopened_incident_recommends_resolution_review(self):
        report = {"top_risk_incidents": [{
            "incident_id": "INC-2",
            "risk_level": "MEDIUM",
            "evidence": ["Reopen Time is populated"],
        }]}
        result = generate_decision_support(report)
        self.assertEqual(
            result["recommendations"][0]["recommended_action"],
            "Review the previous resolution",
        )

    def test_invalid_report_fails_clearly(self):
        with self.assertRaises(ValueError):
            generate_decision_support({})


if __name__ == "__main__":
    unittest.main()
