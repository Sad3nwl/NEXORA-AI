"""Tests for the optional LLM explanation fallback and LangGraph wrapper."""
import unittest
from unittest.mock import patch

from mvp.agents.llm_explanation_agent import explain_recommendations
from mvp.agents.langgraph_orchestrator import run_langgraph_workflow


class LLMExplanationTests(unittest.TestCase):
    def test_missing_api_key_uses_deterministic_fallback(self):
        recommendations = [{
            "incident_id": "IM0001",
            "risk_level": "HIGH",
            "recommended_action": "Prioritize technical review",
            "rationale": "Review the incident evidence.",
            "evidence": ["Priority code 2"],
        }]
        with patch.dict("os.environ", {}, clear=True):
            result = explain_recommendations(recommendations)
        self.assertEqual(result["status"], "DISABLED_NO_API_KEY")
        self.assertIn("Review the incident evidence", result["explanations"][0]["explanation"])

    def test_empty_recommendations_skip_api(self):
        result = explain_recommendations([])
        self.assertEqual(result["status"], "SKIPPED_EMPTY")
        self.assertEqual(result["explanations"], [])


class LangGraphOrchestratorTests(unittest.TestCase):
    @patch("mvp.agents.langgraph_orchestrator.explain_recommendations")
    @patch("mvp.agents.langgraph_orchestrator.run_mvp_workflow")
    def test_graph_runs_analysis_then_llm_explanation(self, run_pipeline, explain):
        workflow = {
            "workflow_status": "COMPLETED",
            "completed_stages": ["test_stage"],
            "decision_report": {
                "recommendations": [{
                    "incident_id": "IM0001",
                    "rationale": "Rule rationale",
                    "evidence": ["Priority 1"],
                    "recommended_action": "Escalate for immediate human review",
                }]
            },
        }
        run_pipeline.return_value = workflow
        explain.return_value = {
            "status": "SUCCESS",
            "model": "test-model",
            "explanations": [{
                "incident_id": "IM0001",
                "explanation": "Evidence-based explanation",
                "evidence_summary": "Priority 1",
                "next_step": "Human review",
            }],
        }

        result = run_langgraph_workflow()

        self.assertEqual(result["llm_integration"]["status"], "SUCCESS")
        self.assertEqual(
            result["decision_report"]["recommendations"][0]["ai_explanation"],
            "Evidence-based explanation",
        )
        self.assertEqual(
            result["completed_graph_nodes"],
            ["run_existing_mvp_pipeline", "evidence_grounded_llm_explanations"],
        )


if __name__ == "__main__":
    unittest.main()
