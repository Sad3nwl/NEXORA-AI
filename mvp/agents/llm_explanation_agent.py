"""Optional OpenAI-powered, evidence-grounded explanation layer.

The LLM may explain existing deterministic recommendations. It cannot change
risk levels, choose executable actions, approve decisions, or execute actions.
"""
from __future__ import annotations

import json
import os
from typing import Any

from dotenv import load_dotenv


def _fallback_explanations(recommendations: list[dict[str, Any]]) -> list[dict[str, str]]:
    return [
        {
            "incident_id": str(item.get("incident_id", "")),
            "explanation": str(item.get("rationale", "No explanation available.")),
            "evidence_summary": "; ".join(str(x) for x in item.get("evidence", []))
            or "No configured evidence details.",
            "next_step": str(item.get("recommended_action", "Human review required.")),
        }
        for item in recommendations
    ]


def explain_recommendations(
    recommendations: list[dict[str, Any]],
    *,
    client: Any | None = None,
    model: str | None = None,
) -> dict[str, Any]:
    """Use OpenAI Responses API when configured; otherwise safely fall back."""
    if not recommendations:
        return {"status": "SKIPPED_EMPTY", "model": None, "explanations": []}

    load_dotenv()
    api_key = os.getenv("OPENAI_API_KEY")
    model_name = model or os.getenv("OPENAI_MODEL", "gpt-4.1-mini")

    if client is None and not api_key:
        return {
            "status": "DISABLED_NO_API_KEY",
            "model": None,
            "explanations": _fallback_explanations(recommendations),
        }

    try:
        if client is None:
            from openai import OpenAI
            client = OpenAI(api_key=api_key)

        evidence_payload = [
            {
                "incident_id": str(item.get("incident_id", "")),
                "risk_level": str(item.get("risk_level", "UNKNOWN")),
                "existing_action": str(item.get("recommended_action", "")),
                "rule_based_rationale": str(item.get("rationale", "")),
                "observed_evidence": [str(x) for x in item.get("evidence", [])],
            }
            for item in recommendations
        ]
        schema = {
            "type": "object",
            "properties": {
                "items": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "incident_id": {"type": "string"},
                            "explanation": {"type": "string"},
                            "evidence_summary": {"type": "string"},
                            "next_step": {"type": "string"},
                        },
                        "required": [
                            "incident_id", "explanation",
                            "evidence_summary", "next_step",
                        ],
                        "additionalProperties": False,
                    },
                }
            },
            "required": ["items"],
            "additionalProperties": False,
        }
        response = client.responses.create(
            model=model_name,
            instructions=(
                "You are an IT operations analyst. Explain only the supplied "
                "incident evidence and existing rule-based recommendation. "
                "Do not invent facts, infer an SLA breach, change risk levels, "
                "or propose a different operational action. If evidence is "
                "insufficient, say so. A human operator must decide."
            ),
            input=json.dumps(evidence_payload, ensure_ascii=False),
            text={
                "format": {
                    "type": "json_schema",
                    "name": "incident_explanations",
                    "strict": True,
                    "schema": schema,
                }
            },
            max_output_tokens=1800,
        )
        parsed = json.loads(response.output_text)
        returned = parsed.get("items", [])
        allowed_ids = {str(x.get("incident_id", "")) for x in recommendations}
        if not isinstance(returned, list):
            raise ValueError("LLM response items must be a list.")

        by_id: dict[str, dict[str, str]] = {}
        for item in returned:
            incident_id = str(item.get("incident_id", ""))
            if incident_id not in allowed_ids or incident_id in by_id:
                continue
            by_id[incident_id] = {
                "incident_id": incident_id,
                "explanation": str(item["explanation"])[:1200],
                "evidence_summary": str(item["evidence_summary"])[:800],
                "next_step": str(item["next_step"])[:500],
            }

        # Preserve deterministic explanations if the model omits any incident.
        fallbacks = {x["incident_id"]: x for x in _fallback_explanations(recommendations)}
        explanations = [
            by_id.get(str(item.get("incident_id", "")), fallbacks[str(item.get("incident_id", ""))])
            for item in recommendations
        ]
        return {
            "status": "SUCCESS",
            "model": model_name,
            "explanations": explanations,
        }
    except Exception as exc:
        return {
            "status": "ERROR_FALLBACK",
            "model": model_name,
            "error": f"{type(exc).__name__}: {exc}",
            "explanations": _fallback_explanations(recommendations),
        }
