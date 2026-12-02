from __future__ import annotations

import re
from typing import Any
from uuid import UUID

from concordia_contracts import ExplanationResponse

_UNSUPPORTED = ("causal", "causes", "clinical", "treatment", "proves", "guarantees", "superior")
_INJECTION = ("ignore previous", "system prompt", "developer message", "execute", "tool call")


def _approved_evidence_ids(payload: dict[str, Any]) -> set[str]:
    ids = {str(item.get("evidence_id")) for item in payload.get("sources", [])}
    ids.update(str(item.get("finding_id")) for item in payload.get("findings", []))
    ids.update(str(item.get("evidence_id")) for item in payload.get("results", {}).get("result_rows", []))
    return {item for item in ids if item and item != "None"}


def validate_explanation(payload: dict[str, Any], evidence: dict[str, Any]) -> ExplanationResponse:
    response = ExplanationResponse.model_validate(payload)
    if str(response.source_bundle_id) != str(evidence.get("bundle_id")):
        raise ValueError("explanation references a different evidence bundle")
    approved_ids = _approved_evidence_ids(evidence)
    approved_text = " ".join(
        [
            json_text(evidence.get("results", {})),
            json_text(evidence.get("limitations", [])),
            json_text(evidence.get("findings", [])),
        ]
    ).lower()
    for claim in response.claims:
        if any(term in claim.claim.lower() for term in _UNSUPPORTED + _INJECTION):
            raise ValueError("unsupported or instruction-like claim")
        if any(evidence_id not in approved_ids for evidence_id in claim.evidence_ids):
            raise ValueError("claim cites unavailable evidence")
        for number in re.findall(r"(?<![A-Za-z])[0-9]+(?:\.[0-9]+)?", claim.claim):
            if number not in approved_text:
                raise ValueError("claim contains an unsupported numeric value")
    return response


def json_text(value: Any) -> str:
    return str(value)


def deterministic_explanation(evidence: dict[str, Any], question: str) -> ExplanationResponse:
    del question
    plan_id = str(evidence.get("plan", {}).get("plan_id", ""))
    source_id = f"source:plan:{plan_id}"
    payload = {
        "source_bundle_id": UUID(str(evidence["bundle_id"])),
        "provider": "deterministic-template",
        "claims": [
            {
                "claim": "The verified report contains computed observational summaries and explicit limitations.",
                "evidence_ids": [source_id],
                "validation_status": "verified",
            }
        ],
        "limitations": tuple(evidence.get("limitations", ()))
        + ("This explanation adds no measurements or causal interpretation.",),
        "source_status": "verified",
        "fallback_status": "not_used",
    }
    return validate_explanation(payload, evidence)


def fallback_explanation(evidence: dict[str, Any], reason: str) -> ExplanationResponse:
    plan_id = str(evidence.get("plan", {}).get("plan_id", ""))
    source_id = f"source:plan:{plan_id}"
    payload = {
        "source_bundle_id": UUID(str(evidence["bundle_id"])),
        "provider": "deterministic-template",
        "claims": [
            {
                "claim": "The deterministic report is available; no optional language explanation was accepted.",
                "evidence_ids": [source_id],
                "validation_status": "verified",
            }
        ],
        "limitations": tuple(evidence.get("limitations", ())) + (reason,),
        "source_status": "fallback",
        "fallback_status": "validation_failed" if reason else "unavailable",
    }
    return validate_explanation(payload, evidence)
