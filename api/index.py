"""Vercel serverless endpoint for Groq-powered Pulse guidance."""

from datetime import date
from types import SimpleNamespace

from flask import Flask, request

from backend.app.services.guidance import find_guidance
from backend.app.services.attachment_context import extract_payload_attachment_context


app = Flask(__name__)


def _guidance_item(payload):
    desired_date = payload.get("desiredDate")
    return SimpleNamespace(
        title=str(payload.get("title", "")).strip(),
        description=str(payload.get("description", "")).strip(),
        requester_sector=str(payload.get("requesterSector", "")).strip(),
        target_sector=str(payload.get("targetSector", "")).strip(),
        category=str(payload.get("category", "other")).strip(),
        desired_date=date.fromisoformat(desired_date) if desired_date else None,
        impact=str(payload.get("impact", "normal")).strip(),
        affected_people=str(payload.get("affectedPeople", "self")).strip(),
        urgency=str(payload.get("urgency", "wait")).strip(),
        priority=str(payload.get("priority", "low")).strip(),
        critical_incident=bool(payload.get("criticalIncident", False)),
    )


@app.post("/")
@app.post("/api/guidance")
def contextual_guidance():
    payload = request.get_json(silent=True) or {}
    if not str(payload.get("title", "")).strip() or not str(
        payload.get("description", "")
    ).strip():
        return {"error": "Título e descrição são obrigatórios"}, 400
    try:
        similar_requests = payload.get("similarRequests", [])
        if not isinstance(similar_requests, list):
            similar_requests = []
        attachment_context = extract_payload_attachment_context(payload)
        return find_guidance(
            _guidance_item(payload), similar_requests[:20], attachment_context
        )
    except ValueError:
        return {"error": "Data desejada inválida"}, 400
