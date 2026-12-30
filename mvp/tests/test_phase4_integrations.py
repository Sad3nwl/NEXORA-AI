"""Tests for the optional Ollama explanation layer and LangGraph wrapper."""
import unittest
from unittest.mock import patch

from mvp.agents.llm_explanation_agent import explain_recommendations
from mvp.agents.langgraph_orchestrator import run_langgraph_workflow


class LLMExplanationTests(unittest.TestCase):
    def setUp(self):
        self.recommendations = [{
            "incident_id": "IM0001",
            "risk_level": "HIGH",
            "recommended_action": "Prioritize technical review",
            "rationale": "Review the incident evidence.",
            "evidence": ["Priority code 2"],
        }]

    def test_unavailable_ollama_uses_deterministic_fallback(self):
        with patch(
            "mvp.agents.llm_explanation_agent._call_ollama",
            side_effect=ConnectionError("Ollama is not running"),
        ):
            result = explain_recommendations(self.recommendations)
        self.assertEqual(result["status"], "ERROR_FALLBACK")
        self.assertEqual(result["model"], "qwen2.5:3b")
        self.assertIn(
            "Review the incident evidence",
            result["explanations"][0]["explanation"],
        )

    def test_successful_ollama_response_is_used(self):
        mock_client = lambda _: {
            "items": [{
                "incident_id": "IM0001",
                "explanation": "The recorded priority indicates elevated risk.",
                "evidence_summary": "Priority code 2",
                "next_step": "Human review",
            }]
        }
        result = explain_recommendations(self.recommendations, client=mock_client)
        self.assertEqual(result["status"], "SUCCESS")
        self.assertEqual(result["provider"], "ollama")
        self.assertEqual(
            result["explanations"][0]["explanation"],
            "The recorded priority indicates elevated risk.",
        )

    @patch.dict("os.environ", {"OLLAMA_API_KEY": "test-cloud-key", "OLLAMA_MODEL": "gemma4:31b"}, clear=True)
    @patch("mvp.agents.llm_explanation_agent._call_ollama")
    def test_cloud_api_key_selects_ollama_cloud(self, call_ollama):
        call_ollama.return_value = {
            "items": [{
                "incident_id": "IM0001",
                "explanation": "Cloud explanation",
                "evidence_summary": "Priority code 2",
                "next_step": "Human review",
            }]
        }

        result = explain_recommendations(self.recommendations)

        self.assertEqual(result["status"], "SUCCESS")
        self.assertEqual(result["provider"], "ollama_cloud")
        self.assertEqual(result["model"], "gemma4:31b")
        self.assertEqual(call_ollama.call_args.kwargs["base_url"], "https://ollama.com")
        self.assertEqual(call_ollama.call_args.kwargs["api_key"], "test-cloud-key")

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
            "model": "qwen2.5:3b",
            "explanations": [{
                "incident_id": "IM0001",
                "explanation": "Evidence-based explanation",
                "evidence_summary": "Priority 1",
                "next_step": "Human review",
            }],
        }

        result = run_langgraph_workflow()

        self.assertEqual(result["llm_integration"]["status"], "SUCCESS")
        self.assertEqual(result["llm_integration"]["model"], "qwen2.5:3b")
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
