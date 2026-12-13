"""Tests for the unsupervised BPI 2014 anomaly detection baseline."""
import unittest

import pandas as pd

from mvp.agents.anomaly_detection_agent import detect_incident_anomalies


class AnomalyDetectionTests(unittest.TestCase):
    def test_flags_unusual_records_and_returns_explainable_metadata(self):
        rows = []
        for index in range(40):
            rows.append({
                "Incident ID": f"IM{index:07d}",
                "Priority": "4",
                "Impact": "4",
                "Urgency": "4",
                "# Reassignments": "0",
                "Reopen Time": "",
            })
        rows.append({
            "Incident ID": "IM-OUTLIER",
            "Priority": "1",
            "Impact": "1",
            "Urgency": "1",
            "# Reassignments": "25",
            "Reopen Time": "2014-01-01 10:00:00",
        })
        result = detect_incident_anomalies(pd.DataFrame(rows))

        self.assertEqual(result["method"], "Isolation Forest")
        self.assertEqual(result["total_assessed"], 41)
        self.assertGreater(result["anomaly_count"], 0)
        self.assertIn("Priority", result["features_used"])
        self.assertIn("Has Reopen Time", result["features_used"])
        self.assertIn("not probabilities", result["method_note"])

    def test_missing_supported_features_fails_clearly(self):
        frame = pd.DataFrame({"Incident ID": ["A", "B"]})
        with self.assertRaisesRegex(ValueError, "supported incident feature"):
            detect_incident_anomalies(frame)

    def test_too_few_records_fails_clearly(self):
        frame = pd.DataFrame({
            "Incident ID": [f"I{i}" for i in range(9)],
            "Priority": ["4"] * 9,
        })
        with self.assertRaisesRegex(ValueError, "at least 10"):
            detect_incident_anomalies(frame)


if __name__ == "__main__":
    unittest.main()
