"""Tests for the dedicated NEXORA AI workflow orchestrator."""
import unittest
from unittest.mock import patch

import pandas as pd

from mvp.agents.orchestrator_agent import (
    OrchestrationError,
    run_mvp_workflow,
)


class OrchestratorTests(unittest.TestCase):
    def setUp(self):
        self.frame = pd.DataFrame({"id": ["one"]})
        self.analysis = {
            "incident_count": 1,
            "high_priority_incidents": 0,
            "high_impact_incidents": 0,
            "high_urgency_incidents": 0,
        }
        self.supporting = {"interaction_count": 1, "change_count": 1}
        self.risks = {"total_assessed": 1, "top_risk_incidents": []}
        self.decisions = {"recommendation_count": 0, "recommendations": []}
        self.anomalies = {"method": "Isolation Forest", "anomaly_count": 0}

    @patch("mvp.agents.orchestrator_agent.generate_decision_support")
    @patch("mvp.agents.orchestrator_agent.detect_incident_anomalies")
    @patch("mvp.agents.orchestrator_agent.detect_incident_risks")
    @patch("mvp.agents.orchestrator_agent.analyze_bpi2014_supporting_tables")
    @patch("mvp.agents.orchestrator_agent.analyze_bpi2014")
    @patch("mvp.agents.orchestrator_agent.validate_incident_activity_link")
    @patch("mvp.agents.orchestrator_agent.load_bpi2014_changes")
    @patch("mvp.agents.orchestrator_agent.load_bpi2014_interactions")
    @patch("mvp.agents.orchestrator_agent.load_bpi2014_activities")
    @patch("mvp.agents.orchestrator_agent.load_bpi2014_incidents")
    def test_runs_all_stages_and_returns_reports(
        self, load_incidents, load_activities, load_interactions, load_changes,
        validate_link, analyze_main, analyze_supporting, detect_risks,
        detect_anomalies, make_decisions,
    ):
        for loader in (
            load_incidents, load_activities, load_interactions, load_changes
        ):
            loader.return_value = self.frame
        validate_link.return_value = {"activity_ids_without_incident_match": 0}
        analyze_main.return_value = self.analysis
        analyze_supporting.return_value = self.supporting
        detect_risks.return_value = self.risks
        detect_anomalies.return_value = self.anomalies
        make_decisions.return_value = self.decisions

        result = run_mvp_workflow()

        self.assertEqual(result["workflow_status"], "COMPLETED")
        self.assertEqual(len(result["completed_stages"]), 10)
        self.assertEqual(result["anomaly_report"], self.anomalies)
        self.assertIs(result["incidents"], self.frame)
        self.assertEqual(result["decision_report"], self.decisions)
        detect_anomalies.assert_called_once_with(self.frame)
        make_decisions.assert_called_once_with(self.risks)

    @patch("mvp.agents.orchestrator_agent.load_bpi2014_incidents")
    def test_reports_the_stage_when_loading_fails(self, load_incidents):
        load_incidents.side_effect = FileNotFoundError("missing CSV")
        with self.assertRaisesRegex(OrchestrationError, "load_incidents"):
            run_mvp_workflow()


if __name__ == "__main__":
    unittest.main()
