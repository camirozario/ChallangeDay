from pathlib import Path
from datetime import date
from uuid import uuid4

from flask import Blueprint, current_app, jsonify, request
from werkzeug.utils import secure_filename

from .extensions import db
from .models import Attachment, Request, RequestEvent
from .services.guidance import find_guidance
from .services.attachment_context import extract_stored_attachment_context
from .services.categories import is_valid_category, normalize_category


api = Blueprint("api", __name__, url_prefix="/api")

PRIORITY_RULES = {
    "impact": {"normal": 0, "impaired": 1, "blocked": 2},
    "affectedPeople": {"self": 0, "team": 1, "multiple": 2},
    "urgency": {"wait": 0, "week": 1, "today": 3},
}


def score_criterion(criterion, value):
    return PRIORITY_RULES[criterion].get(value, 0)


def classify_priority(score, critical_incident):
    if critical_incident or score >= 5:
        return "high"
    if score >= 3:
        return "medium"
    return "low"


def calculate_priority(payload):
    impact_score = score_criterion("impact", payload.get("impact"))
    affected_score = score_criterion("affectedPeople", payload.get("affectedPeople"))
    urgency_score = score_criterion("urgency", payload.get("urgency"))
    priority_score = impact_score + affected_score + urgency_score
    critical_incident = bool(payload.get("criticalIncident", False))
    return {
        "impact_score": impact_score,
        "affected_score": affected_score,
        "urgency_score": urgency_score,
        "priority_score": priority_score,
        "calculated_priority": classify_priority(priority_score, critical_incident),
        "critical_incident": critical_incident,
    }


def urgency_from_desired_date(desired_date):
    days_remaining = (desired_date - date.today()).days
    if days_remaining <= 0:
        return "today"
    if days_remaining <= 7:
        return "week"
    return "wait"


def refresh_time_sensitive_priority(item):
    if not item.desired_date or item.status == "resolved":
        return False
    urgency = urgency_from_desired_date(item.desired_date)
    priority = calculate_priority(
        {
            "impact": item.impact,
            "affectedPeople": item.affected_people,
            "urgency": urgency,
            "criticalIncident": item.critical_incident,
        }
    )
    changed = item.urgency != urgency or any(
        getattr(item, field) != value for field, value in priority.items()
    )
    item.urgency = urgency
    for field, value in priority.items():
        setattr(item, field, value)
    if not item.priority_reviewed:
        changed = changed or item.priority != priority["calculated_priority"]
        item.priority = priority["calculated_priority"]
    return changed


def add_event(item, message):
    item.events.append(RequestEvent(event=message))


@api.get("/health")
def health():
    return {"status": "ok", "service": "pulse-api"}


@api.get("/requests")
def list_requests():
    items = Request.query.order_by(Request.created_at.desc()).all()
    changed = False
    for item in items:
        changed = refresh_time_sensitive_priority(item) or changed
    if changed:
        db.session.commit()
    return jsonify([item.to_dict() for item in items])


@api.post("/requests")
def create_request():
    payload = request.get_json(silent=True) or {}
    required = (
        "requesterName",
        "requesterSector",
        "targetSector",
        "category",
        "desiredDate",
        "title",
        "description",
        "impact",
        "affectedPeople",
    )
    missing = [field for field in required if not str(payload.get(field, "")).strip()]
    if missing:
        return {"error": "Campos obrigatórios ausentes", "fields": missing}, 400

    target_sector = payload["targetSector"].strip()
    category = normalize_category(target_sector, payload["category"].strip())
    if not is_valid_category(target_sector, category):
        return {
            "error": "Categoria incompatível com o setor responsável",
            "fields": ["category"],
        }, 400

    desired_date = date.fromisoformat(payload["desiredDate"])
    urgency = urgency_from_desired_date(desired_date)
    priority = calculate_priority({**payload, "urgency": urgency})
    item = Request(
        requester_name=payload["requesterName"].strip(),
        requester_sector=payload["requesterSector"].strip(),
        target_sector=target_sector,
        category=category,
        desired_date=desired_date,
        title=payload["title"].strip(),
        description=payload["description"].strip(),
        impact=payload["impact"],
        affected_people=payload["affectedPeople"],
        urgency=urgency,
        priority=priority["calculated_priority"],
        **priority,
    )
    add_event(item, "Solicitação criada")
    db.session.add(item)
    db.session.commit()
    return item.to_dict(), 201


@api.get("/requests/<int:item_id>")
def get_request(item_id):
    item = db.get_or_404(Request, item_id)
    if refresh_time_sensitive_priority(item):
        db.session.commit()
    return item.to_dict()


@api.patch("/requests/<int:item_id>")
def update_request(item_id):
    item = db.get_or_404(Request, item_id)
    payload = request.get_json(silent=True) or {}
    target_sector = str(payload.get("targetSector", item.target_sector)).strip()
    category = normalize_category(
        target_sector, str(payload.get("category", item.category)).strip()
    )
    if not is_valid_category(target_sector, category):
        return {
            "error": "Categoria incompatível com o setor responsável",
            "fields": ["category"],
        }, 400
    if "targetSector" in payload:
        payload["targetSector"] = target_sector
    if "category" in payload or "targetSector" in payload:
        payload["category"] = category
    fields = {
        "requesterName": "requester_name",
        "requesterSector": "requester_sector",
        "targetSector": "target_sector",
        "category": "category",
        "title": "title",
        "description": "description",
        "priority": "priority",
        "status": "status",
        "assignee": "assignee",
    }
    for source, target in fields.items():
        if source in payload:
            setattr(item, target, payload[source])
    if "desiredDate" in payload:
        item.desired_date = date.fromisoformat(payload["desiredDate"])
    if "priority" in payload:
        item.priority_reviewed = bool(payload.get("priorityReviewed", True))
    refresh_time_sensitive_priority(item)
    add_event(item, payload.get("historyEvent", "Solicitação atualizada"))
    db.session.commit()
    return item.to_dict()


@api.delete("/requests/<int:item_id>")
def delete_request(item_id):
    item = db.get_or_404(Request, item_id)
    db.session.delete(item)
    db.session.commit()
    return "", 204


@api.post("/requests/<int:item_id>/attachments")
def upload_attachment(item_id):
    item = db.get_or_404(Request, item_id)
    uploaded = request.files.get("file")
    if not uploaded or not uploaded.filename:
        return {"error": "Nenhum arquivo enviado"}, 400

    original_name = secure_filename(uploaded.filename)
    extension = Path(original_name).suffix.lower()
    storage_name = f"{uuid4().hex}{extension}"
    destination = Path(current_app.config["UPLOAD_FOLDER"]) / storage_name
    uploaded.save(destination)

    attachment = Attachment(
        original_name=original_name,
        storage_name=storage_name,
        mime_type=uploaded.mimetype,
        size=destination.stat().st_size,
    )
    item.attachments.append(attachment)
    add_event(item, f"Anexo adicionado: {original_name}")
    db.session.commit()
    return attachment.to_dict(), 201


@api.delete("/requests/<int:item_id>/attachments/<int:attachment_id>")
def delete_attachment(item_id, attachment_id):
    item = db.get_or_404(Request, item_id)
    attachment = db.get_or_404(Attachment, attachment_id)
    if attachment.request_id != item.id:
        return {"error": "Anexo não pertence à solicitação"}, 404

    attachment_name = attachment.original_name
    stored_file = Path(current_app.config["UPLOAD_FOLDER"]) / attachment.storage_name
    db.session.delete(attachment)
    add_event(item, f"Anexo removido: {attachment_name}")
    db.session.commit()
    stored_file.unlink(missing_ok=True)
    return "", 204


@api.post("/requests/<int:item_id>/guidance")
def request_guidance(item_id):
    item = db.get_or_404(Request, item_id)
    resolved_requests = [
        candidate.to_dict()
        for candidate in Request.query.filter(
            Request.id != item.id,
            Request.status == "resolved",
            Request.guidance_body.isnot(None),
        )
        .order_by(Request.updated_at.desc())
        .limit(20)
        .all()
    ]
    attachment_context = extract_stored_attachment_context(
        item, current_app.config["UPLOAD_FOLDER"]
    )
    result = find_guidance(item, resolved_requests, attachment_context)
    if result["found"]:
        item.status = "guidance_found"
        item.guidance_title = result["title"]
        item.guidance_body = result["body"]
        item.guidance_source = result["source"]
        add_event(item, "Orientação encontrada")
    else:
        item.status = "human_review"
        add_event(item, "Encaminhada para atendimento humano")
    db.session.commit()
    return item.to_dict()


@api.post("/requests/<int:item_id>/resolve")
def resolve_request(item_id):
    item = db.get_or_404(Request, item_id)
    item.status = "resolved"
    add_event(item, "Demanda resolvida e encerrada")
    db.session.commit()
    return item.to_dict()


@api.post("/requests/<int:item_id>/escalate")
def escalate_request(item_id):
    item = db.get_or_404(Request, item_id)
    item.status = "human_review"
    add_event(item, "Atendimento humano solicitado")
    db.session.commit()
    return item.to_dict()

