"""Unit tests for the explainable MVP risk detection rules."""
import unittest

import pandas as pd

from mvp.agents.risk_detection_agent import detect_incident_risks


class RiskDetectionAgentTests(unittest.TestCase):
    def test_priority_one_is_critical(self):
        frame = pd.DataFrame({
            "Incident ID": ["INC-CRIT"],
            "Priority": ["1"],
            "Impact": ["3"],
            "Urgency": ["3"],
        })
        result = detect_incident_risks(frame)
        self.assertEqual(result["risk_distribution"]["CRITICAL"], 1)
        self.assertEqual(result["top_risk_incidents"][0]["incident_id"], "INC-CRIT")

    def test_priority_two_is_high(self):
        frame = pd.DataFrame({
            "Incident ID": ["INC-HIGH"],
            "Priority": ["2"],
            "Impact": ["3"],
            "Urgency": ["3"],
        })
        result = detect_incident_risks(frame)
        self.assertEqual(result["risk_distribution"]["HIGH"], 1)

    def test_no_indicators_is_low(self):
        frame = pd.DataFrame({
            "Incident ID": ["INC-LOW"],
            "Priority": ["4"],
            "Impact": ["4"],
            "Urgency": ["4"],
        })
        result = detect_incident_risks(frame)
        self.assertEqual(result["risk_distribution"]["LOW"], 1)

    def test_reopened_incident_is_at_least_medium(self):
        frame = pd.DataFrame({
            "Incident ID": ["INC-REOPEN"],
            "Priority": ["4"],
            "Impact": ["4"],
            "Urgency": ["4"],
            "Reopen Time": ["2014-01-02 10:00:00"],
        })
        result = detect_incident_risks(frame)
        self.assertEqual(result["risk_distribution"]["MEDIUM"], 1)
        self.assertIn(
            "Reopen Time is populated",
            result["top_risk_incidents"][0]["evidence"],
        )

    def test_priority_two_remains_high_with_missing_optional_fields(self):
        frame = pd.DataFrame({
            "Incident ID": ["INC-MISSING"],
            "Priority": ["2"],
            "Impact": [""],
            "Urgency": [""],
        })
        result = detect_incident_risks(frame)
        self.assertEqual(result["risk_distribution"]["HIGH"], 1)


if __name__ == "__main__":
    unittest.main()
