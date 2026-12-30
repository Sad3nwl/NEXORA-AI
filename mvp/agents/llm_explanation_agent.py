"""Ollama-powered, evidence-grounded explanation layer for NEXORA AI.

The LLM explains existing deterministic recommendations only. It cannot change
risk levels, choose executable actions, approve decisions, or execute actions.

Set OLLAMA_API_KEY to use Ollama Cloud directly (no local Ollama installation
is required). Without the key, the agent retains its local Ollama behavior.
"""
from __future__ import annotations

import json
import os
from typing import Any
from urllib.request import Request, urlopen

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


def _call_ollama(recommendations: list[dict[str, Any]], *, model: str,
                 base_url: str, timeout: int,
                 api_key: str | None = None) -> dict[str, Any]:
    """Call local Ollama or Ollama Cloud and request structured JSON output."""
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
                    "required": ["incident_id", "explanation", "evidence_summary", "next_step"],
                },
            }
        },
        "required": ["items"],
    }
    payload = {
        "model": model,
        "stream": False,
        "format": schema,
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are an IT operations analyst. Explain only the supplied "
                    "incident evidence and existing rule-based recommendation. "
                    "Do not invent facts, infer an SLA breach, change risk levels, "
                    "or propose a different operational action. If evidence is "
                    "insufficient, say so. A human operator must decide. "
                    "Return only JSON matching the supplied schema."
                ),
            },
            {
                "role": "user",
                "content": json.dumps(evidence_payload, ensure_ascii=False),
            },
        ],
        "options": {"temperature": 0.2},
    }
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    request = Request(
        f"{base_url.rstrip('/')}/api/chat",
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    with urlopen(request, timeout=timeout) as response:
        response_data = json.loads(response.read().decode("utf-8"))
    return json.loads(response_data.get("message", {}).get("content", ""))


def explain_recommendations(recommendations: list[dict[str, Any]], *,
                            client: Any | None = None,
                            model: str | None = None) -> dict[str, Any]:
    """Use Ollama Cloud when an API key is configured; otherwise use local Ollama."""
    if not recommendations:
        return {"status": "SKIPPED_EMPTY", "model": None, "explanations": []}

    load_dotenv()
    api_key = os.getenv("OLLAMA_API_KEY", "").strip() or None
    default_model = "gemma4:31b" if api_key else "qwen2.5:3b"
    model_name = model or os.getenv("OLLAMA_MODEL", default_model)
    default_base_url = "https://ollama.com" if api_key else "http://localhost:11434"
    base_url = os.getenv("OLLAMA_BASE_URL", default_base_url)
    timeout = int(os.getenv("OLLAMA_TIMEOUT_SECONDS", "120"))
    provider = "ollama_cloud" if api_key else "ollama"

    try:
        if client is not None:
            parsed = client(recommendations)
        else:
            parsed = _call_ollama(
                recommendations, model=model_name,
                base_url=base_url, timeout=timeout, api_key=api_key,
            )

        returned = parsed.get("items", []) if isinstance(parsed, dict) else []
        allowed_ids = {str(x.get("incident_id", "")) for x in recommendations}
        if not isinstance(returned, list):
            raise ValueError("Ollama response items must be a list.")

        by_id: dict[str, dict[str, str]] = {}
        for item in returned:
            if not isinstance(item, dict):
                continue
            incident_id = str(item.get("incident_id", ""))
            if incident_id not in allowed_ids or incident_id in by_id:
                continue
            by_id[incident_id] = {
                "incident_id": incident_id,
                "explanation": str(item.get("explanation", ""))[:1200],
                "evidence_summary": str(item.get("evidence_summary", ""))[:800],
                "next_step": str(item.get("next_step", ""))[:500],
            }

        fallbacks = {x["incident_id"]: x for x in _fallback_explanations(recommendations)}
        explanations = [
            by_id.get(str(item.get("incident_id", "")),
                      fallbacks[str(item.get("incident_id", ""))])
            for item in recommendations
        ]
        return {
            "status": "SUCCESS",
            "model": model_name,
            "provider": provider,
            "explanations": explanations,
        }
    except Exception as exc:
        return {
            "status": "ERROR_FALLBACK",
            "model": model_name,
            "provider": provider,
            "error": f"{type(exc).__name__}: {exc}",
            "explanations": _fallback_explanations(recommendations),
        }
