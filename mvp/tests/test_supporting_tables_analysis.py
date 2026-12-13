"""Tests for independent analysis of BPI 2014 Interaction and Change tables."""
import unittest

import pandas as pd

from mvp.agents.data_analysis_agent import analyze_bpi2014_supporting_tables


class SupportingTablesAnalysisTests(unittest.TestCase):
    def setUp(self):
        self.interactions = pd.DataFrame({
            "Interaction ID": ["IN1", "IN2", "IN3"],
            "Status": ["Closed", "Open", "Closed"],
            "Priority": ["3", "2", "3"],
            "Impact": ["2", "3", "2"],
            "Related Incident": ["IM1", "", "IM1"],
        })
        self.changes = pd.DataFrame({
            "Change ID": ["CH1", "CH2"],
            "Risk Assessment": ["Low", "High"],
            "Change Type": ["Normal", "Emergency"],
        })

    def test_summarizes_both_tables_without_joining(self):
        report = analyze_bpi2014_supporting_tables(
            self.interactions, self.changes
        )
        self.assertEqual(report["interaction_count"], 3)
        self.assertEqual(report["interactions_with_related_incident"], 2)
        self.assertEqual(report["unique_related_incident_ids"], 1)
        self.assertEqual(report["change_count"], 2)
        self.assertIn("no cross-table join", report["analysis_note"].lower())

    def test_missing_required_column_raises_clear_error(self):
        broken = self.changes.drop(columns=["Risk Assessment"])
        with self.assertRaisesRegex(ValueError, "Risk Assessment"):
            analyze_bpi2014_supporting_tables(self.interactions, broken)


if __name__ == "__main__":
    unittest.main()
